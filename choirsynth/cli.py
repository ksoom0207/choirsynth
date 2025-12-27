"""
Command-line interface for ChoirSynth.

Provides CLI commands for synthesis, analysis, and server management.
"""

import json
import logging
import os
import sys
import tempfile
from pathlib import Path

import click

from choirsynth import __version__
from choirsynth.core.parser import ChoralParser
from choirsynth.core.synthesizer import VoiceSynthesizer
from choirsynth.core.mixer import ChoralMixer


@click.group()
@click.version_option(version=__version__, prog_name='ChoirSynth')
def main():
    """ChoirSynth - AI-powered choral voice synthesis.

    Transform MusicXML/MIDI scores into choir with part-based voice synthesis.
    """
    pass


@main.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option(
    '--output', '-o',
    default='output.wav',
    help='Output WAV file path'
)
@click.option(
    '--method', '-m',
    type=click.Choice(['sine', 'diffsinger', 'openutau']),
    default='sine',
    help='Synthesis method'
)
@click.option(
    '--parts', '-p',
    multiple=True,
    help='Specific parts to synthesize (can be used multiple times)'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Enable verbose output'
)
@click.option(
    '--no-mix',
    is_flag=True,
    help='Export individual parts without mixing'
)
def synthesize(input_file, output, method, parts, verbose, no_mix):
    """Synthesize choral voices from a music score.

    INPUT_FILE: MusicXML (.musicxml, .xml) or MIDI (.mid, .midi) file
    """
    # Set up logging
    if verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.WARNING)

    click.echo(f"ChoirSynth v{__version__}")
    click.echo(f"Processing: {input_file}")
    click.echo()

    try:
        # Parse score
        click.echo("Parsing score...")
        parser = ChoralParser(input_file)
        score_parts = parser.extract_parts()
        tempo = parser.get_tempo()

        # Filter parts if specified
        if parts:
            parts_set = set(parts)
            score_parts = {
                k: v for k, v in score_parts.items()
                if k in parts_set
            }
            if not score_parts:
                click.echo(
                    click.style("Error: No matching parts found", fg='red'),
                    err=True
                )
                click.echo(f"Available parts: {', '.join(parser.get_part_names())}")
                sys.exit(1)

        click.echo(f"Found {len(score_parts)} parts: {', '.join(score_parts.keys())}")
        click.echo(f"Tempo: {tempo} BPM")
        click.echo()

        # Synthesize parts
        synthesizer = VoiceSynthesizer(method=method)
        mixer = ChoralMixer()

        output_dir = Path(output).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        with click.progressbar(
            score_parts.items(),
            label='Synthesizing',
            show_pos=True
        ) as bar:
            for part_name, part_data in bar:
                # Generate output path for individual part
                if no_mix:
                    part_output = output_dir / f"{Path(output).stem}_{part_name.lower()}.wav"
                else:
                    # Use temp file for mixing
                    part_output = output_dir / f"temp_{part_name.lower()}.wav"

                synthesizer.synthesize_part(
                    part_data['notes'],
                    part_data.get('lyrics', []),
                    str(part_output),
                    voice_type=part_name.lower(),
                    tempo=tempo
                )

                if not no_mix:
                    mixer.add_track(part_name, str(part_output))

        click.echo()

        if no_mix:
            click.echo(click.style("Individual parts exported!", fg='green'))
        else:
            # Mix tracks
            click.echo("Mixing tracks...")
            mixer.mix(output)

            # Clean up temp files
            for part_name in score_parts.keys():
                temp_file = output_dir / f"temp_{part_name.lower()}.wav"
                if temp_file.exists():
                    temp_file.unlink()

            click.echo(click.style(f"Complete! Output: {output}", fg='green'))

    except FileNotFoundError as e:
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@main.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option(
    '--format', '-f',
    type=click.Choice(['text', 'json']),
    default='text',
    help='Output format'
)
def analyze(input_file, format):
    """Analyze a music score structure.

    INPUT_FILE: MusicXML (.musicxml, .xml) or MIDI (.mid, .midi) file
    """
    try:
        parser = ChoralParser(input_file)
        parts = parser.extract_parts()
        tempo = parser.get_tempo()
        time_sig = parser.get_time_signature()
        duration = parser.get_total_duration()

        if format == 'json':
            result = {
                'file': str(input_file),
                'tempo': tempo,
                'time_signature': list(time_sig),
                'total_duration_sec': duration,
                'parts': {}
            }

            for part_name, part_data in parts.items():
                notes = part_data['notes']
                pitched_notes = [n for n in notes if n['pitch'] is not None]
                result['parts'][part_name] = {
                    'note_count': len(pitched_notes),
                    'rest_count': len(notes) - len(pitched_notes),
                    'duration_beats': sum(n['duration'] for n in notes),
                    'has_lyrics': bool(part_data.get('lyrics'))
                }

            click.echo(json.dumps(result, indent=2))
        else:
            click.echo()
            click.echo(click.style(f"Score Analysis: {input_file}", fg='cyan', bold=True))
            click.echo("=" * 50)
            click.echo()
            click.echo(f"Tempo:          {tempo} BPM")
            click.echo(f"Time Signature: {time_sig[0]}/{time_sig[1]}")
            click.echo(f"Duration:       {duration:.1f} seconds")
            click.echo()
            click.echo(f"Total Parts: {len(parts)}")
            click.echo("-" * 50)

            for part_name, part_data in parts.items():
                notes = part_data['notes']
                pitched_notes = [n for n in notes if n['pitch'] is not None]
                pitches = [n['pitch'] for n in pitched_notes]

                pitch_range = ""
                if pitches:
                    min_pitch = min(pitches)
                    max_pitch = max(pitches)
                    pitch_range = f"(range: {min_pitch}-{max_pitch})"

                lyrics_status = "with lyrics" if part_data.get('lyrics') else "no lyrics"

                click.echo(
                    f"  {part_name}: "
                    f"{len(pitched_notes)} notes "
                    f"{pitch_range} "
                    f"[{lyrics_status}]"
                )

            click.echo()

    except Exception as e:
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)


@main.command()
@click.option(
    '--host', '-h',
    default='0.0.0.0',
    help='Host address'
)
@click.option(
    '--port', '-p',
    default=5000,
    help='Port number'
)
@click.option(
    '--debug', '-d',
    is_flag=True,
    help='Enable debug mode'
)
def serve(host, port, debug):
    """Start the Flask web server."""
    click.echo(f"ChoirSynth v{__version__}")
    click.echo(f"Starting server on http://{host}:{port}")
    click.echo()

    try:
        from app import app
        app.run(host=host, port=port, debug=debug)
    except ImportError:
        click.echo(
            click.style("Error: Flask app not found. Run from project root.", fg='red'),
            err=True
        )
        sys.exit(1)


@main.group()
def voicebank():
    """Manage voice banks (Phase 3)."""
    pass


@voicebank.command('list')
def voicebank_list():
    """List available voice banks."""
    click.echo("Voice Bank Management (Phase 3)")
    click.echo("-" * 40)
    click.echo()
    click.echo("Default voice banks:")
    click.echo("  soprano: Sine wave (prototype)")
    click.echo("  alto:    Sine wave (prototype)")
    click.echo("  tenor:   Sine wave (prototype)")
    click.echo("  bass:    Sine wave (prototype)")
    click.echo()
    click.echo(
        click.style(
            "Custom voice banks will be available in Phase 3",
            fg='yellow'
        )
    )


@voicebank.command('register')
@click.argument('name')
@click.option('--model', '-m', required=True, help='Path to model file')
def voicebank_register(name, model):
    """Register a new voice bank (Phase 3)."""
    click.echo(
        click.style(
            "Voice bank registration will be available in Phase 3",
            fg='yellow'
        )
    )
    click.echo(f"Name: {name}")
    click.echo(f"Model: {model}")


@main.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.argument('part_name')
@click.option(
    '--output', '-o',
    required=True,
    help='Output MIDI file path'
)
def export_part(input_file, part_name, output):
    """Export a single part as MIDI file."""
    try:
        parser = ChoralParser(input_file)
        result = parser.to_midi(part_name, output)
        click.echo(click.style(f"Exported: {result}", fg='green'))
    except Exception as e:
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
