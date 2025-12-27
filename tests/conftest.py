"""
Pytest configuration and fixtures for ChoirSynth tests.
"""

import os
import tempfile
from pathlib import Path

import pytest

from app import create_app
from config import TestingConfig


@pytest.fixture
def app():
    """Create Flask application for testing."""
    app = create_app('testing')

    # Create temp directories
    TestingConfig.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    TestingConfig.OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    yield app


@pytest.fixture
def client(app):
    """Create Flask test client."""
    return app.test_client()


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_musicxml(temp_dir):
    """Create a minimal sample MusicXML file for testing."""
    content = '''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 3.1 Partwise//EN"
    "http://www.musicxml.org/dtds/partwise.dtd">
<score-partwise version="3.1">
  <part-list>
    <score-part id="P1">
      <part-name>Soprano</part-name>
    </score-part>
  </part-list>
  <part id="P1">
    <measure number="1">
      <attributes>
        <divisions>1</divisions>
        <time>
          <beats>4</beats>
          <beat-type>4</beat-type>
        </time>
      </attributes>
      <direction placement="above">
        <direction-type>
          <metronome>
            <beat-unit>quarter</beat-unit>
            <per-minute>120</per-minute>
          </metronome>
        </direction-type>
      </direction>
      <note>
        <pitch>
          <step>C</step>
          <octave>5</octave>
        </pitch>
        <duration>1</duration>
        <type>quarter</type>
      </note>
      <note>
        <pitch>
          <step>D</step>
          <octave>5</octave>
        </pitch>
        <duration>1</duration>
        <type>quarter</type>
      </note>
      <note>
        <pitch>
          <step>E</step>
          <octave>5</octave>
        </pitch>
        <duration>1</duration>
        <type>quarter</type>
      </note>
      <note>
        <pitch>
          <step>F</step>
          <octave>5</octave>
        </pitch>
        <duration>1</duration>
        <type>quarter</type>
      </note>
    </measure>
  </part>
</score-partwise>
'''
    file_path = temp_dir / 'sample.musicxml'
    file_path.write_text(content)
    return file_path


@pytest.fixture
def sample_satb_musicxml(temp_dir):
    """Create a 4-part SATB MusicXML file for testing."""
    content = '''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 3.1 Partwise//EN"
    "http://www.musicxml.org/dtds/partwise.dtd">
<score-partwise version="3.1">
  <part-list>
    <score-part id="P1"><part-name>Soprano</part-name></score-part>
    <score-part id="P2"><part-name>Alto</part-name></score-part>
    <score-part id="P3"><part-name>Tenor</part-name></score-part>
    <score-part id="P4"><part-name>Bass</part-name></score-part>
  </part-list>
  <part id="P1">
    <measure number="1">
      <attributes>
        <divisions>1</divisions>
        <time><beats>4</beats><beat-type>4</beat-type></time>
      </attributes>
      <note>
        <pitch><step>C</step><octave>5</octave></pitch>
        <duration>4</duration>
        <type>whole</type>
      </note>
    </measure>
  </part>
  <part id="P2">
    <measure number="1">
      <attributes>
        <divisions>1</divisions>
        <time><beats>4</beats><beat-type>4</beat-type></time>
      </attributes>
      <note>
        <pitch><step>E</step><octave>4</octave></pitch>
        <duration>4</duration>
        <type>whole</type>
      </note>
    </measure>
  </part>
  <part id="P3">
    <measure number="1">
      <attributes>
        <divisions>1</divisions>
        <time><beats>4</beats><beat-type>4</beat-type></time>
      </attributes>
      <note>
        <pitch><step>G</step><octave>3</octave></pitch>
        <duration>4</duration>
        <type>whole</type>
      </note>
    </measure>
  </part>
  <part id="P4">
    <measure number="1">
      <attributes>
        <divisions>1</divisions>
        <time><beats>4</beats><beat-type>4</beat-type></time>
      </attributes>
      <note>
        <pitch><step>C</step><octave>3</octave></pitch>
        <duration>4</duration>
        <type>whole</type>
      </note>
    </measure>
  </part>
</score-partwise>
'''
    file_path = temp_dir / 'satb.musicxml'
    file_path.write_text(content)
    return file_path


@pytest.fixture
def sample_notes():
    """Sample note data for synthesis tests."""
    return [
        {'pitch': 60, 'duration': 1.0, 'offset': 0.0, 'lyric': None},
        {'pitch': 62, 'duration': 1.0, 'offset': 1.0, 'lyric': None},
        {'pitch': 64, 'duration': 1.0, 'offset': 2.0, 'lyric': None},
        {'pitch': 65, 'duration': 1.0, 'offset': 3.0, 'lyric': None},
    ]


@pytest.fixture
def sample_notes_with_rest():
    """Sample note data with rests."""
    return [
        {'pitch': 60, 'duration': 1.0, 'offset': 0.0, 'lyric': None},
        {'pitch': None, 'duration': 0.5, 'offset': 1.0, 'lyric': None},  # Rest
        {'pitch': 64, 'duration': 1.0, 'offset': 1.5, 'lyric': None},
    ]
