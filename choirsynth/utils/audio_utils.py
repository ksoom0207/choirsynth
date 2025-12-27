"""
Audio utility functions.

Provides audio conversion and normalization utilities.
"""

import logging
from pathlib import Path
from typing import Optional

from pydub import AudioSegment

logger = logging.getLogger(__name__)


def normalize_audio(
    audio_path: str,
    output_path: Optional[str] = None,
    target_dbfs: float = -1.0
) -> str:
    """
    Normalize audio file to target dBFS level.

    Args:
        audio_path: Path to input audio file.
        output_path: Path to output file (defaults to overwriting input).
        target_dbfs: Target dBFS level.

    Returns:
        Path to normalized audio file.
    """
    if output_path is None:
        output_path = audio_path

    audio = AudioSegment.from_file(audio_path)

    # Calculate gain needed
    current_dbfs = audio.dBFS
    gain = target_dbfs - current_dbfs

    # Apply gain
    normalized = audio + gain

    # Export
    normalized.export(output_path, format='wav')

    logger.info(
        f"Normalized {audio_path} from {current_dbfs:.2f} dBFS "
        f"to {target_dbfs:.2f} dBFS"
    )

    return output_path


def convert_format(
    input_path: str,
    output_path: str,
    output_format: str = 'wav',
    sample_rate: Optional[int] = None,
    channels: Optional[int] = None
) -> str:
    """
    Convert audio file to different format.

    Args:
        input_path: Path to input audio file.
        output_path: Path to output file.
        output_format: Output format ('wav', 'mp3', 'ogg', etc.).
        sample_rate: Target sample rate (None to keep original).
        channels: Target number of channels (None to keep original).

    Returns:
        Path to converted audio file.
    """
    audio = AudioSegment.from_file(input_path)

    # Apply sample rate conversion
    if sample_rate is not None:
        audio = audio.set_frame_rate(sample_rate)

    # Apply channel conversion
    if channels is not None:
        audio = audio.set_channels(channels)

    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # Export
    audio.export(output_path, format=output_format)

    logger.info(f"Converted {input_path} to {output_format}: {output_path}")

    return output_path


def get_audio_info(audio_path: str) -> dict:
    """
    Get information about an audio file.

    Args:
        audio_path: Path to audio file.

    Returns:
        Dictionary with audio information.
    """
    audio = AudioSegment.from_file(audio_path)

    return {
        'duration_ms': len(audio),
        'duration_sec': len(audio) / 1000.0,
        'channels': audio.channels,
        'sample_rate': audio.frame_rate,
        'sample_width': audio.sample_width,
        'bit_depth': audio.sample_width * 8,
        'dbfs': audio.dBFS,
        'max_dbfs': audio.max_dBFS
    }


def trim_silence(
    audio_path: str,
    output_path: Optional[str] = None,
    silence_thresh: float = -50.0,
    min_silence_len: int = 100
) -> str:
    """
    Trim silence from beginning and end of audio file.

    Args:
        audio_path: Path to input audio file.
        output_path: Path to output file (defaults to overwriting input).
        silence_thresh: Silence threshold in dBFS.
        min_silence_len: Minimum silence length in ms.

    Returns:
        Path to trimmed audio file.
    """
    from pydub.silence import detect_leading_silence

    if output_path is None:
        output_path = audio_path

    audio = AudioSegment.from_file(audio_path)

    # Detect and trim leading silence
    start_trim = detect_leading_silence(
        audio,
        silence_threshold=silence_thresh,
        chunk_size=10
    )

    # Detect and trim trailing silence
    end_trim = detect_leading_silence(
        audio.reverse(),
        silence_threshold=silence_thresh,
        chunk_size=10
    )

    # Trim
    trimmed = audio[start_trim:len(audio) - end_trim]

    # Export
    trimmed.export(output_path, format='wav')

    logger.info(
        f"Trimmed {start_trim}ms from start, "
        f"{end_trim}ms from end: {output_path}"
    )

    return output_path


def mix_audio_files(
    file_paths: list,
    output_path: str,
    volumes: Optional[list] = None,
    normalize: bool = True
) -> str:
    """
    Mix multiple audio files into one.

    Args:
        file_paths: List of audio file paths.
        output_path: Path to output file.
        volumes: Optional list of volume adjustments in dB.
        normalize: Whether to normalize the output.

    Returns:
        Path to mixed audio file.
    """
    if not file_paths:
        raise ValueError("No files to mix")

    if volumes is None:
        volumes = [0.0] * len(file_paths)

    # Load all audio files
    audios = []
    for path, vol in zip(file_paths, volumes):
        audio = AudioSegment.from_file(path)
        audio = audio + vol  # Apply volume
        audios.append(audio)

    # Find maximum duration
    max_len = max(len(a) for a in audios)

    # Pad shorter audios with silence
    padded = []
    for audio in audios:
        if len(audio) < max_len:
            silence = AudioSegment.silent(duration=max_len - len(audio))
            padded.append(audio + silence)
        else:
            padded.append(audio)

    # Mix using overlay
    mixed = padded[0]
    for audio in padded[1:]:
        mixed = mixed.overlay(audio)

    # Normalize
    if normalize:
        mixed = mixed.normalize()

    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # Export
    mixed.export(output_path, format='wav')

    logger.info(f"Mixed {len(file_paths)} files to {output_path}")

    return output_path
