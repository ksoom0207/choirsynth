"""
ChoralMixer - Audio mixing module.

Mixes multiple audio tracks into a single output file.
"""

import logging
from pathlib import Path
from typing import Dict, Optional, List

from pydub import AudioSegment

logger = logging.getLogger(__name__)


class ChoralMixer:
    """
    Mixer for combining multiple audio tracks.

    Supports:
    - Adding tracks with volume adjustment
    - Mixing all tracks into single output
    - Exporting individual parts
    """

    DEFAULT_SAMPLE_RATE = 44100
    DEFAULT_BIT_DEPTH = 16
    DEFAULT_CHANNELS = 1

    def __init__(self):
        """Initialize the mixer."""
        self.tracks: Dict[str, AudioSegment] = {}
        self.volumes: Dict[str, float] = {}

        logger.info("Initialized ChoralMixer")

    def add_track(
        self,
        part_name: str,
        audio_path: str,
        volume_db: float = 0.0
    ) -> None:
        """
        Add an audio track to the mixer.

        Args:
            part_name: Name of the part (e.g., 'Soprano').
            audio_path: Path to the WAV file.
            volume_db: Volume adjustment in dB (positive=louder, negative=quieter).

        Raises:
            FileNotFoundError: If audio file doesn't exist.
            ValueError: If audio format is invalid.
        """
        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        try:
            audio = AudioSegment.from_file(str(audio_path))
            self.tracks[part_name] = audio
            self.volumes[part_name] = volume_db

            logger.info(
                f"Added track '{part_name}': "
                f"duration={len(audio)}ms, volume={volume_db}dB"
            )
        except Exception as e:
            logger.error(f"Failed to load audio file: {e}")
            raise ValueError(f"Invalid audio format: {e}")

    def remove_track(self, part_name: str) -> None:
        """
        Remove a track from the mixer.

        Args:
            part_name: Name of the part to remove.
        """
        if part_name in self.tracks:
            del self.tracks[part_name]
            del self.volumes[part_name]
            logger.info(f"Removed track '{part_name}'")
        else:
            logger.warning(f"Track '{part_name}' not found")

    def set_volume(self, part_name: str, volume_db: float) -> None:
        """
        Set the volume for a specific track.

        Args:
            part_name: Name of the part.
            volume_db: Volume adjustment in dB.

        Raises:
            KeyError: If part doesn't exist.
        """
        if part_name not in self.tracks:
            raise KeyError(f"Track not found: {part_name}")

        self.volumes[part_name] = volume_db
        logger.info(f"Set volume for '{part_name}' to {volume_db}dB")

    def _normalize_track_lengths(self) -> Dict[str, AudioSegment]:
        """
        Normalize all tracks to the same length by padding with silence.

        Returns:
            Dictionary of length-normalized tracks.
        """
        if not self.tracks:
            return {}

        # Find maximum duration
        max_duration = max(len(track) for track in self.tracks.values())

        normalized = {}
        for name, track in self.tracks.items():
            if len(track) < max_duration:
                # Pad with silence
                silence = AudioSegment.silent(duration=max_duration - len(track))
                normalized[name] = track + silence
            else:
                normalized[name] = track

        return normalized

    def mix(
        self,
        output_path: str,
        normalize: bool = True,
        target_dbfs: float = -1.0
    ) -> str:
        """
        Mix all tracks into a single audio file.

        Args:
            output_path: Output WAV file path.
            normalize: Whether to apply peak normalization.
            target_dbfs: Target dBFS level for normalization.

        Returns:
            Path to the generated file.

        Raises:
            RuntimeError: If mixing fails or no tracks are loaded.
        """
        if not self.tracks:
            raise RuntimeError("No tracks to mix")

        logger.info(f"Mixing {len(self.tracks)} tracks")

        try:
            # Normalize track lengths
            normalized_tracks = self._normalize_track_lengths()

            # Apply volume adjustments
            adjusted_tracks = []
            for name, track in normalized_tracks.items():
                volume = self.volumes.get(name, 0.0)
                adjusted = track + volume  # pydub uses dB for gain
                adjusted_tracks.append(adjusted)

            # Mix all tracks together using overlay
            mixed = adjusted_tracks[0]
            for track in adjusted_tracks[1:]:
                mixed = mixed.overlay(track)

            # Normalize if requested
            if normalize:
                current_dbfs = mixed.dBFS
                gain = target_dbfs - current_dbfs
                mixed = mixed + gain
                logger.info(f"Normalized to {target_dbfs} dBFS (gain: {gain:.2f}dB)")

            # Ensure output directory exists
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Export
            mixed.export(str(output_path), format='wav')

            logger.info(f"Mix complete: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Mixing failed: {e}")
            raise RuntimeError(f"Mixing failed: {e}")

    def export_individual_parts(self, output_dir: str) -> Dict[str, str]:
        """
        Export each track as a separate file.

        Args:
            output_dir: Directory to save the files.

        Returns:
            Dictionary mapping part names to file paths.
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        exported = {}
        for name, track in self.tracks.items():
            # Apply volume adjustment
            volume = self.volumes.get(name, 0.0)
            adjusted = track + volume

            # Normalize
            adjusted = adjusted.normalize()

            # Export
            file_path = output_dir / f"{name.lower()}.wav"
            adjusted.export(str(file_path), format='wav')
            exported[name] = str(file_path)

            logger.info(f"Exported '{name}' to {file_path}")

        return exported

    def get_mix_info(self) -> Dict:
        """
        Get information about the current mix state.

        Returns:
            Dictionary with mix information.
        """
        if not self.tracks:
            return {
                'total_tracks': 0,
                'max_duration_ms': 0,
                'tracks': {}
            }

        track_info = {}
        for name, track in self.tracks.items():
            track_info[name] = {
                'duration_ms': len(track),
                'volume_db': self.volumes.get(name, 0.0),
                'channels': track.channels,
                'sample_rate': track.frame_rate,
                'sample_width': track.sample_width
            }

        return {
            'total_tracks': len(self.tracks),
            'max_duration_ms': max(len(t) for t in self.tracks.values()),
            'tracks': track_info
        }

    def get_track_names(self) -> List[str]:
        """Get list of track names."""
        return list(self.tracks.keys())

    def clear(self) -> None:
        """Remove all tracks from the mixer."""
        self.tracks.clear()
        self.volumes.clear()
        logger.info("Cleared all tracks")

    def get_total_duration(self) -> float:
        """
        Get total duration in seconds.

        Returns:
            Duration in seconds, or 0 if no tracks.
        """
        if not self.tracks:
            return 0.0

        max_ms = max(len(t) for t in self.tracks.values())
        return max_ms / 1000.0
