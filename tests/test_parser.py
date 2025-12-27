"""
Tests for the ChoralParser module.
"""

import pytest
from pathlib import Path

from choirsynth.core.parser import ChoralParser


class TestChoralParser:
    """Test cases for ChoralParser class."""

    def test_init_with_valid_file(self, sample_musicxml):
        """Test initialization with valid MusicXML file."""
        parser = ChoralParser(str(sample_musicxml))
        assert parser.file_path == sample_musicxml

    def test_init_with_nonexistent_file(self):
        """Test initialization with nonexistent file."""
        with pytest.raises(FileNotFoundError):
            ChoralParser('nonexistent.musicxml')

    def test_init_with_invalid_extension(self, temp_dir):
        """Test initialization with unsupported file format."""
        invalid_file = temp_dir / 'test.txt'
        invalid_file.write_text('test content')

        with pytest.raises(ValueError) as exc_info:
            ChoralParser(str(invalid_file))
        assert 'Unsupported file format' in str(exc_info.value)

    def test_extract_parts_single_part(self, sample_musicxml):
        """Test extracting parts from single-part score."""
        parser = ChoralParser(str(sample_musicxml))
        parts = parser.extract_parts()

        assert len(parts) == 1
        assert 'Soprano' in parts

        soprano = parts['Soprano']
        assert 'notes' in soprano
        assert 'tempo' in soprano
        assert 'time_signature' in soprano

    def test_extract_parts_satb(self, sample_satb_musicxml):
        """Test extracting parts from SATB score."""
        parser = ChoralParser(str(sample_satb_musicxml))
        parts = parser.extract_parts()

        assert len(parts) == 4
        assert 'Soprano' in parts
        assert 'Alto' in parts
        assert 'Tenor' in parts
        assert 'Bass' in parts

    def test_extract_notes(self, sample_musicxml):
        """Test that notes are correctly extracted."""
        parser = ChoralParser(str(sample_musicxml))
        parts = parser.extract_parts()
        notes = parts['Soprano']['notes']

        assert len(notes) == 4

        # Check first note (C5)
        assert notes[0]['pitch'] == 72  # MIDI pitch for C5
        assert notes[0]['duration'] == 1.0

    def test_get_tempo(self, sample_musicxml):
        """Test tempo extraction."""
        parser = ChoralParser(str(sample_musicxml))
        tempo = parser.get_tempo()

        assert tempo == 120.0

    def test_get_tempo_default(self, sample_satb_musicxml):
        """Test default tempo when not specified."""
        parser = ChoralParser(str(sample_satb_musicxml))
        tempo = parser.get_tempo()

        # Should return default 120.0 if not found
        assert isinstance(tempo, float)
        assert tempo > 0

    def test_get_time_signature(self, sample_musicxml):
        """Test time signature extraction."""
        parser = ChoralParser(str(sample_musicxml))
        time_sig = parser.get_time_signature()

        assert time_sig == (4, 4)

    def test_get_part_names(self, sample_satb_musicxml):
        """Test getting part names."""
        parser = ChoralParser(str(sample_satb_musicxml))
        names = parser.get_part_names()

        assert len(names) == 4
        assert 'Soprano' in names

    def test_get_total_duration(self, sample_musicxml):
        """Test total duration calculation."""
        parser = ChoralParser(str(sample_musicxml))
        duration = parser.get_total_duration()

        assert duration > 0
        assert isinstance(duration, float)

    def test_get_analysis(self, sample_satb_musicxml):
        """Test comprehensive analysis."""
        parser = ChoralParser(str(sample_satb_musicxml))
        analysis = parser.get_analysis()

        assert 'tempo' in analysis
        assert 'time_signature' in analysis
        assert 'total_duration' in analysis
        assert 'parts' in analysis
        assert len(analysis['parts']) == 4

    def test_caching(self, sample_musicxml):
        """Test that parsed data is cached."""
        parser = ChoralParser(str(sample_musicxml))

        parts1 = parser.extract_parts()
        parts2 = parser.extract_parts()

        # Should return the same cached object
        assert parts1 is parts2


class TestChoralParserEdgeCases:
    """Edge case tests for ChoralParser."""

    def test_empty_measure(self, temp_dir):
        """Test handling of empty measures."""
        content = '''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 3.1 Partwise//EN"
    "http://www.musicxml.org/dtds/partwise.dtd">
<score-partwise version="3.1">
  <part-list>
    <score-part id="P1"><part-name>Part</part-name></score-part>
  </part-list>
  <part id="P1">
    <measure number="1">
      <attributes>
        <divisions>1</divisions>
        <time><beats>4</beats><beat-type>4</beat-type></time>
      </attributes>
    </measure>
  </part>
</score-partwise>
'''
        file_path = temp_dir / 'empty.musicxml'
        file_path.write_text(content)

        parser = ChoralParser(str(file_path))
        parts = parser.extract_parts()

        # Should succeed but have no notes
        assert len(parts) == 1
        # Notes list might be empty or have rests
