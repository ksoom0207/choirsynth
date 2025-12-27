"""
ChoralParser - Music score parsing module.

Parses MusicXML and MIDI files to extract part-based note data.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

import music21
from music21 import converter, instrument, note, chord, tempo, meter

logger = logging.getLogger(__name__)


class ChoralParser:
    """
    Parser for choral music scores.

    Supports:
    - MusicXML (.musicxml, .xml)
    - MIDI (.mid, .midi)
    """

    SUPPORTED_EXTENSIONS = {'.musicxml', '.xml', '.mid', '.midi'}

    # Standard choral part names for detection
    CHORAL_PART_NAMES = {
        'soprano': ['soprano', 'sop', 's', 'treble'],
        'alto': ['alto', 'alt', 'a', 'contralto'],
        'tenor': ['tenor', 'ten', 't'],
        'bass': ['bass', 'bas', 'b', 'baritone']
    }

    def __init__(self, file_path: str):
        """
        Initialize parser with a music score file.

        Args:
            file_path: Path to the music score file.

        Raises:
            FileNotFoundError: If file does not exist.
            ValueError: If file format is not supported.
        """
        self.file_path = Path(file_path)

        if not self.file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if self.file_path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format: {self.file_path.suffix}. "
                f"Supported: {', '.join(self.SUPPORTED_EXTENSIONS)}"
            )

        self._score: Optional[music21.stream.Score] = None
        self._parts_data: Optional[Dict[str, Dict]] = None

        logger.info(f"Initializing parser for: {file_path}")

    def _load_score(self) -> music21.stream.Score:
        """Load and cache the music score."""
        if self._score is None:
            logger.info(f"Loading score: {self.file_path}")
            try:
                self._score = converter.parse(str(self.file_path))
                logger.info(f"Score loaded successfully")
            except Exception as e:
                logger.error(f"Failed to parse score: {e}")
                raise RuntimeError(f"Failed to parse score: {e}")
        return self._score

    def _normalize_part_name(self, part_name: str) -> str:
        """
        Normalize part name to standard choral voice type.

        Args:
            part_name: Original part name from the score.

        Returns:
            Normalized part name (Soprano, Alto, Tenor, Bass) or original.
        """
        name_lower = part_name.lower().strip()

        for voice_type, aliases in self.CHORAL_PART_NAMES.items():
            for alias in aliases:
                if alias in name_lower:
                    return voice_type.capitalize()

        return part_name

    def _extract_notes_from_part(self, part: music21.stream.Part) -> List[Dict[str, Any]]:
        """
        Extract note data from a single part.

        Args:
            part: music21 Part object.

        Returns:
            List of note dictionaries with pitch, duration, lyric, offset.
        """
        notes_data = []

        for element in part.recurse().notesAndRests:
            note_dict = {
                'offset': float(element.offset),
                'duration': float(element.quarterLength),
                'lyric': None,
                'pitch': None
            }

            if isinstance(element, note.Rest):
                # Rest - pitch is None
                note_dict['pitch'] = None
            elif isinstance(element, note.Note):
                # Single note
                note_dict['pitch'] = element.pitch.midi
                if element.lyric:
                    note_dict['lyric'] = element.lyric
            elif isinstance(element, chord.Chord):
                # Chord - use the highest note (common for melody)
                note_dict['pitch'] = max(p.midi for p in element.pitches)
                # Check for lyrics on the chord
                if hasattr(element, 'lyric') and element.lyric:
                    note_dict['lyric'] = element.lyric

            notes_data.append(note_dict)

        # Sort by offset
        notes_data.sort(key=lambda x: x['offset'])

        return notes_data

    def _get_part_tempo(self, part: music21.stream.Part) -> float:
        """Extract tempo from part or return default."""
        for element in part.recurse():
            if isinstance(element, tempo.MetronomeMark):
                return float(element.number)
        return 120.0

    def _get_part_time_signature(self, part: music21.stream.Part) -> Tuple[int, int]:
        """Extract time signature from part or return default."""
        for element in part.recurse():
            if isinstance(element, meter.TimeSignature):
                return (element.numerator, element.denominator)
        return (4, 4)

    def extract_parts(self) -> Dict[str, Dict]:
        """
        Extract all parts with their note data.

        Returns:
            Dictionary mapping part names to their data:
            {
                'Soprano': {
                    'instrument': 'Voice',
                    'notes': [...],
                    'tempo': 120.0,
                    'time_signature': (4, 4)
                },
                ...
            }

        Raises:
            RuntimeError: If parsing fails.
        """
        if self._parts_data is not None:
            return self._parts_data

        logger.info("Extracting parts from score")
        score = self._load_score()

        self._parts_data = {}
        part_count = 0

        for part in score.parts:
            part_count += 1

            # Determine part name
            if part.partName:
                part_name = self._normalize_part_name(part.partName)
            else:
                # Fall back to instrument name or generic name
                instr = part.getInstrument()
                if instr and instr.instrumentName:
                    part_name = self._normalize_part_name(instr.instrumentName)
                else:
                    part_name = f"Part_{part_count}"

            # Handle duplicate part names
            original_name = part_name
            counter = 2
            while part_name in self._parts_data:
                part_name = f"{original_name}_{counter}"
                counter += 1

            # Get instrument name
            instr = part.getInstrument()
            instrument_name = instr.instrumentName if instr else 'Unknown'

            # Extract data
            notes = self._extract_notes_from_part(part)
            part_tempo = self._get_part_tempo(part)
            time_sig = self._get_part_time_signature(part)

            # Extract lyrics list
            lyrics = [n['lyric'] for n in notes if n['lyric']]

            self._parts_data[part_name] = {
                'instrument': instrument_name,
                'notes': notes,
                'tempo': part_tempo,
                'time_signature': time_sig,
                'lyrics': lyrics
            }

            logger.info(
                f"Extracted part '{part_name}': "
                f"{len(notes)} notes, tempo={part_tempo}, "
                f"time_sig={time_sig[0]}/{time_sig[1]}"
            )

        logger.info(f"Total parts extracted: {len(self._parts_data)}")
        return self._parts_data

    def to_midi(self, part_name: str, output_path: str) -> str:
        """
        Export a specific part to MIDI file.

        Args:
            part_name: Name of the part to export.
            output_path: Output MIDI file path.

        Returns:
            Path to the created file.

        Raises:
            ValueError: If part_name not found.
        """
        score = self._load_score()

        for part in score.parts:
            name = part.partName or "Unknown"
            normalized = self._normalize_part_name(name)

            if normalized == part_name or name == part_name:
                output_path = Path(output_path)
                output_path.parent.mkdir(parents=True, exist_ok=True)

                part.write('midi', fp=str(output_path))
                logger.info(f"Exported part '{part_name}' to: {output_path}")
                return str(output_path)

        raise ValueError(f"Part not found: {part_name}")

    def get_tempo(self) -> float:
        """
        Get the tempo of the score.

        Returns:
            BPM (Beats Per Minute). Returns 120.0 if not specified.
        """
        score = self._load_score()

        for element in score.recurse():
            if isinstance(element, tempo.MetronomeMark):
                return float(element.number)

        return 120.0

    def get_time_signature(self) -> Tuple[int, int]:
        """
        Get the time signature of the score.

        Returns:
            Tuple of (numerator, denominator). Returns (4, 4) if not specified.
        """
        score = self._load_score()

        for element in score.recurse():
            if isinstance(element, meter.TimeSignature):
                return (element.numerator, element.denominator)

        return (4, 4)

    def get_part_names(self) -> List[str]:
        """
        Get all part names in the score.

        Returns:
            List of part names.
        """
        parts = self.extract_parts()
        return list(parts.keys())

    def get_total_duration(self) -> float:
        """
        Get total duration of the score in seconds.

        Returns:
            Duration in seconds.
        """
        parts = self.extract_parts()
        tempo_bpm = self.get_tempo()

        max_duration = 0.0
        for part_data in parts.values():
            if part_data['notes']:
                last_note = part_data['notes'][-1]
                duration = last_note['offset'] + last_note['duration']
                max_duration = max(max_duration, duration)

        # Convert quarter lengths to seconds
        seconds_per_beat = 60.0 / tempo_bpm
        return max_duration * seconds_per_beat

    def get_analysis(self) -> Dict:
        """
        Get comprehensive analysis of the score.

        Returns:
            Dictionary with analysis data.
        """
        parts = self.extract_parts()

        analysis = {
            'tempo': self.get_tempo(),
            'time_signature': self.get_time_signature(),
            'total_duration': self.get_total_duration(),
            'parts': {}
        }

        for part_name, part_data in parts.items():
            notes = part_data['notes']
            pitched_notes = [n for n in notes if n['pitch'] is not None]

            pitch_range = None
            if pitched_notes:
                pitches = [n['pitch'] for n in pitched_notes]
                pitch_range = [min(pitches), max(pitches)]

            analysis['parts'][part_name] = {
                'note_count': len(pitched_notes),
                'rest_count': len(notes) - len(pitched_notes),
                'pitch_range': pitch_range,
                'has_lyrics': bool(part_data.get('lyrics'))
            }

        return analysis
