"""
Tests for the VoiceSynthesizer module.
"""

import pytest
from pathlib import Path

from choirsynth.core.synthesizer import VoiceSynthesizer


class TestVoiceSynthesizer:
    """Test cases for VoiceSynthesizer class."""

    def test_init_sine_method(self):
        """Test initialization with sine method."""
        synth = VoiceSynthesizer(method='sine')
        assert synth.method == 'sine'

    def test_init_invalid_method(self):
        """Test initialization with invalid method."""
        with pytest.raises(ValueError) as exc_info:
            VoiceSynthesizer(method='invalid')
        assert 'Unsupported synthesis method' in str(exc_info.value)

    def test_synthesize_single_note(self, sample_notes, temp_dir):
        """Test synthesizing a single note."""
        notes = [sample_notes[0]]  # Just first note
        output = temp_dir / 'single.wav'

        synth = VoiceSynthesizer(method='sine')
        result = synth.synthesize_part(notes, output_path=str(output))

        assert Path(result).exists()
        assert Path(result).stat().st_size > 0

    def test_synthesize_multiple_notes(self, sample_notes, temp_dir):
        """Test synthesizing multiple notes."""
        output = temp_dir / 'multiple.wav'

        synth = VoiceSynthesizer(method='sine')
        result = synth.synthesize_part(sample_notes, output_path=str(output))

        assert Path(result).exists()
        assert Path(result).stat().st_size > 0

    def test_synthesize_with_rest(self, sample_notes_with_rest, temp_dir):
        """Test synthesizing notes with rests."""
        output = temp_dir / 'with_rest.wav'

        synth = VoiceSynthesizer(method='sine')
        result = synth.synthesize_part(
            sample_notes_with_rest,
            output_path=str(output)
        )

        assert Path(result).exists()

    def test_different_voice_types(self, sample_notes, temp_dir):
        """Test synthesis with different voice types."""
        synth = VoiceSynthesizer(method='sine')

        for voice_type in ['soprano', 'alto', 'tenor', 'bass']:
            output = temp_dir / f'{voice_type}.wav'
            result = synth.synthesize_part(
                sample_notes,
                output_path=str(output),
                voice_type=voice_type
            )
            assert Path(result).exists()

    def test_invalid_voice_type(self, sample_notes, temp_dir):
        """Test with invalid voice type."""
        output = temp_dir / 'invalid.wav'
        synth = VoiceSynthesizer(method='sine')

        with pytest.raises(ValueError) as exc_info:
            synth.synthesize_part(
                sample_notes,
                output_path=str(output),
                voice_type='invalid'
            )
        assert 'Invalid voice type' in str(exc_info.value)

    def test_different_tempos(self, sample_notes, temp_dir):
        """Test synthesis with different tempos."""
        synth = VoiceSynthesizer(method='sine')

        for tempo in [60, 120, 180]:
            output = temp_dir / f'tempo_{tempo}.wav'
            result = synth.synthesize_part(
                sample_notes,
                output_path=str(output),
                tempo=tempo
            )
            assert Path(result).exists()

    def test_get_estimated_duration(self, sample_notes):
        """Test duration estimation."""
        synth = VoiceSynthesizer(method='sine')
        duration = synth.get_estimated_duration(sample_notes, tempo=120.0)

        # 4 quarter notes at 120 BPM = 2 seconds
        assert duration == pytest.approx(2.0, abs=0.1)

    def test_get_estimated_duration_empty(self):
        """Test duration estimation with empty notes."""
        synth = VoiceSynthesizer(method='sine')
        duration = synth.get_estimated_duration([], tempo=120.0)

        assert duration == 0.0

    def test_supported_voice_types_property(self):
        """Test supported_voice_types property."""
        synth = VoiceSynthesizer(method='sine')
        voice_types = synth.supported_voice_types

        assert 'soprano' in voice_types
        assert 'alto' in voice_types
        assert 'tenor' in voice_types
        assert 'bass' in voice_types


class TestVoiceSynthesizerIntegration:
    """Integration tests for VoiceSynthesizer."""

    def test_synthesize_from_parser(self, sample_musicxml, temp_dir):
        """Test synthesis with data from parser."""
        from choirsynth.core.parser import ChoralParser

        parser = ChoralParser(str(sample_musicxml))
        parts = parser.extract_parts()
        tempo = parser.get_tempo()

        synth = VoiceSynthesizer(method='sine')

        for part_name, part_data in parts.items():
            output = temp_dir / f'{part_name.lower()}.wav'
            result = synth.synthesize_part(
                part_data['notes'],
                output_path=str(output),
                voice_type=part_name.lower(),
                tempo=tempo
            )
            assert Path(result).exists()
