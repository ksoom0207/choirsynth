"""
Tests for the ChoralMixer module.
"""

import pytest
from pathlib import Path

from choirsynth.core.mixer import ChoralMixer
from choirsynth.core.synthesizer import VoiceSynthesizer


class TestChoralMixer:
    """Test cases for ChoralMixer class."""

    @pytest.fixture
    def audio_tracks(self, sample_notes, temp_dir):
        """Create sample audio tracks for testing."""
        synth = VoiceSynthesizer(method='sine')

        tracks = {}
        for voice_type in ['soprano', 'alto']:
            output = temp_dir / f'{voice_type}.wav'
            synth.synthesize_part(
                sample_notes,
                output_path=str(output),
                voice_type=voice_type
            )
            tracks[voice_type] = str(output)

        return tracks

    def test_init(self):
        """Test mixer initialization."""
        mixer = ChoralMixer()
        assert mixer.tracks == {}
        assert mixer.volumes == {}

    def test_add_track(self, audio_tracks):
        """Test adding a track."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])

        assert 'Soprano' in mixer.tracks
        assert mixer.volumes['Soprano'] == 0.0

    def test_add_track_with_volume(self, audio_tracks):
        """Test adding a track with volume adjustment."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'], volume_db=-6.0)

        assert mixer.volumes['Soprano'] == -6.0

    def test_add_nonexistent_track(self):
        """Test adding a nonexistent file."""
        mixer = ChoralMixer()

        with pytest.raises(FileNotFoundError):
            mixer.add_track('Test', 'nonexistent.wav')

    def test_remove_track(self, audio_tracks):
        """Test removing a track."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])
        mixer.remove_track('Soprano')

        assert 'Soprano' not in mixer.tracks

    def test_set_volume(self, audio_tracks):
        """Test setting volume for a track."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])
        mixer.set_volume('Soprano', -3.0)

        assert mixer.volumes['Soprano'] == -3.0

    def test_set_volume_nonexistent(self, audio_tracks):
        """Test setting volume for nonexistent track."""
        mixer = ChoralMixer()

        with pytest.raises(KeyError):
            mixer.set_volume('Nonexistent', -3.0)

    def test_mix_single_track(self, audio_tracks, temp_dir):
        """Test mixing a single track."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])

        output = temp_dir / 'mixed.wav'
        result = mixer.mix(str(output))

        assert Path(result).exists()
        assert Path(result).stat().st_size > 0

    def test_mix_multiple_tracks(self, audio_tracks, temp_dir):
        """Test mixing multiple tracks."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])
        mixer.add_track('Alto', audio_tracks['alto'])

        output = temp_dir / 'mixed.wav'
        result = mixer.mix(str(output))

        assert Path(result).exists()

    def test_mix_no_tracks(self):
        """Test mixing with no tracks."""
        mixer = ChoralMixer()

        with pytest.raises(RuntimeError) as exc_info:
            mixer.mix('output.wav')
        assert 'No tracks to mix' in str(exc_info.value)

    def test_mix_with_normalization(self, audio_tracks, temp_dir):
        """Test mixing with normalization."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])

        output = temp_dir / 'normalized.wav'
        result = mixer.mix(str(output), normalize=True, target_dbfs=-1.0)

        assert Path(result).exists()

    def test_export_individual_parts(self, audio_tracks, temp_dir):
        """Test exporting individual parts."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])
        mixer.add_track('Alto', audio_tracks['alto'])

        output_dir = temp_dir / 'parts'
        exported = mixer.export_individual_parts(str(output_dir))

        assert len(exported) == 2
        assert Path(exported['Soprano']).exists()
        assert Path(exported['Alto']).exists()

    def test_get_mix_info(self, audio_tracks):
        """Test getting mix information."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])

        info = mixer.get_mix_info()

        assert info['total_tracks'] == 1
        assert 'max_duration_ms' in info
        assert 'Soprano' in info['tracks']

    def test_get_mix_info_empty(self):
        """Test getting mix info with no tracks."""
        mixer = ChoralMixer()
        info = mixer.get_mix_info()

        assert info['total_tracks'] == 0
        assert info['max_duration_ms'] == 0

    def test_get_track_names(self, audio_tracks):
        """Test getting track names."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])
        mixer.add_track('Alto', audio_tracks['alto'])

        names = mixer.get_track_names()

        assert len(names) == 2
        assert 'Soprano' in names
        assert 'Alto' in names

    def test_clear(self, audio_tracks):
        """Test clearing all tracks."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])
        mixer.clear()

        assert len(mixer.tracks) == 0

    def test_get_total_duration(self, audio_tracks):
        """Test getting total duration."""
        mixer = ChoralMixer()
        mixer.add_track('Soprano', audio_tracks['soprano'])

        duration = mixer.get_total_duration()

        assert duration > 0
        assert isinstance(duration, float)


class TestChoralMixerIntegration:
    """Integration tests for ChoralMixer."""

    def test_full_workflow(self, sample_musicxml, temp_dir):
        """Test complete synthesis and mixing workflow."""
        from choirsynth.core.parser import ChoralParser
        from choirsynth.core.synthesizer import VoiceSynthesizer

        # Parse
        parser = ChoralParser(str(sample_musicxml))
        parts = parser.extract_parts()
        tempo = parser.get_tempo()

        # Synthesize
        synth = VoiceSynthesizer(method='sine')
        mixer = ChoralMixer()

        for part_name, part_data in parts.items():
            output = temp_dir / f'{part_name.lower()}.wav'
            synth.synthesize_part(
                part_data['notes'],
                output_path=str(output),
                voice_type=part_name.lower(),
                tempo=tempo
            )
            mixer.add_track(part_name, str(output))

        # Mix
        mixed_output = temp_dir / 'final_mix.wav'
        result = mixer.mix(str(mixed_output))

        assert Path(result).exists()
        assert Path(result).stat().st_size > 0
