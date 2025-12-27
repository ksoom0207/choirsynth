"""
VoiceSynthesizer - Voice synthesis engine.

Synthesizes note data into audio files using various methods.
"""

import logging
import math
from pathlib import Path
from typing import Dict, List, Optional, Any

import numpy as np
from pydub import AudioSegment
from pydub.generators import Sine

logger = logging.getLogger(__name__)


class VoiceSynthesizer:
    """
    Voice synthesis engine for choral parts.

    Supported methods:
    - 'sine': Sine wave based synthesis (Phase 1 prototype)
    - 'diffsinger': DiffSinger AI synthesis (Phase 2)
    - 'openutau': OpenUTAU synthesis (Phase 2)
    """

    SUPPORTED_METHODS = {'sine', 'diffsinger', 'openutau'}

    # Voice type pitch offsets (in semitones from original)
    VOICE_OFFSETS = {
        'soprano': 0,
        'alto': -5,
        'tenor': -12,
        'bass': -19
    }

    # Default audio settings
    SAMPLE_RATE = 44100
    BIT_DEPTH = 16
    CHANNELS = 1  # Mono

    # ADSR envelope settings (ms)
    ATTACK_MS = 50
    DECAY_MS = 100
    SUSTAIN_LEVEL = 0.7
    RELEASE_MS = 100

    def __init__(self, method: str = 'sine', **kwargs):
        """
        Initialize synthesizer with specified method.

        Args:
            method: Synthesis method ('sine', 'diffsinger', 'openutau')
            **kwargs: Additional settings for each engine:
                - diffsinger: model_path, config_path
                - openutau: cli_path, voicebank_dir

        Raises:
            ValueError: If method is not supported.
        """
        if method not in self.SUPPORTED_METHODS:
            raise ValueError(
                f"Unsupported synthesis method: {method}. "
                f"Supported: {', '.join(self.SUPPORTED_METHODS)}"
            )

        self.method = method
        self.config = kwargs

        # Phase 2 engines (stubs for now)
        self._diffsinger_engine = None
        self._openutau_engine = None

        logger.info(f"Initialized VoiceSynthesizer with method: {method}")

    def synthesize_part(
        self,
        notes_data: List[Dict],
        lyrics: Optional[List[str]] = None,
        output_path: Optional[str] = None,
        voice_type: str = 'soprano',
        tempo: float = 120.0
    ) -> str:
        """
        Synthesize notes to WAV audio file.

        Args:
            notes_data: List of note dictionaries from ChoralParser.
            lyrics: Optional list of lyrics (for DiffSinger/OpenUTAU).
            output_path: Output WAV file path.
            voice_type: Voice type ('soprano', 'alto', 'tenor', 'bass').
            tempo: BPM (Beats Per Minute).

        Returns:
            Path to generated WAV file.

        Raises:
            ValueError: If voice_type is invalid.
            RuntimeError: If synthesis fails.
        """
        voice_type = voice_type.lower()
        if voice_type not in self.VOICE_OFFSETS:
            raise ValueError(
                f"Invalid voice type: {voice_type}. "
                f"Valid types: {', '.join(self.VOICE_OFFSETS.keys())}"
            )

        if output_path is None:
            output_path = f"output_{voice_type}.wav"

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        logger.info(
            f"Synthesizing {voice_type} part: "
            f"{len(notes_data)} notes, tempo={tempo} BPM"
        )

        try:
            if self.method == 'sine':
                return self._synthesize_sine(
                    notes_data, str(output_path), voice_type, tempo
                )
            elif self.method == 'diffsinger':
                return self._synthesize_diffsinger(
                    notes_data, lyrics, str(output_path), voice_type, tempo
                )
            elif self.method == 'openutau':
                return self._synthesize_openutau(
                    notes_data, lyrics, str(output_path), voice_type, tempo
                )
        except Exception as e:
            logger.error(f"Synthesis failed: {e}")
            raise RuntimeError(f"Synthesis failed: {e}")

    def _midi_to_hz(self, midi_pitch: int) -> float:
        """Convert MIDI pitch to frequency in Hz."""
        return 440.0 * (2 ** ((midi_pitch - 69) / 12))

    def _duration_to_ms(self, duration: float, tempo: float) -> int:
        """Convert duration in quarter lengths to milliseconds."""
        seconds_per_beat = 60.0 / tempo
        return int(duration * seconds_per_beat * 1000)

    def _apply_adsr_envelope(
        self,
        samples: np.ndarray,
        sample_rate: int = 44100
    ) -> np.ndarray:
        """
        Apply ADSR envelope to audio samples.

        Args:
            samples: Audio samples as numpy array.
            sample_rate: Sample rate in Hz.

        Returns:
            Samples with envelope applied.
        """
        total_samples = len(samples)
        envelope = np.ones(total_samples)

        attack_samples = int(self.ATTACK_MS * sample_rate / 1000)
        decay_samples = int(self.DECAY_MS * sample_rate / 1000)
        release_samples = int(self.RELEASE_MS * sample_rate / 1000)

        # Ensure we don't exceed total samples
        attack_samples = min(attack_samples, total_samples // 4)
        decay_samples = min(decay_samples, total_samples // 4)
        release_samples = min(release_samples, total_samples // 4)

        # Attack phase (linear ramp up)
        if attack_samples > 0:
            envelope[:attack_samples] = np.linspace(0, 1, attack_samples)

        # Decay phase (linear ramp down to sustain)
        if decay_samples > 0:
            decay_end = attack_samples + decay_samples
            envelope[attack_samples:decay_end] = np.linspace(
                1, self.SUSTAIN_LEVEL, decay_samples
            )

        # Sustain phase (constant level)
        sustain_end = total_samples - release_samples
        if sustain_end > attack_samples + decay_samples:
            envelope[attack_samples + decay_samples:sustain_end] = self.SUSTAIN_LEVEL

        # Release phase (linear ramp down to 0)
        if release_samples > 0:
            envelope[sustain_end:] = np.linspace(
                self.SUSTAIN_LEVEL, 0, release_samples
            )

        return samples * envelope

    def _generate_sine_tone(
        self,
        frequency: float,
        duration_ms: int,
        sample_rate: int = 44100,
        apply_envelope: bool = True
    ) -> np.ndarray:
        """
        Generate sine wave tone with optional envelope.

        Args:
            frequency: Tone frequency in Hz.
            duration_ms: Duration in milliseconds.
            sample_rate: Sample rate in Hz.
            apply_envelope: Whether to apply ADSR envelope.

        Returns:
            Audio samples as numpy array.
        """
        num_samples = int(duration_ms * sample_rate / 1000)
        t = np.linspace(0, duration_ms / 1000, num_samples, endpoint=False)

        # Generate sine wave
        samples = np.sin(2 * np.pi * frequency * t)

        # Apply envelope
        if apply_envelope:
            samples = self._apply_adsr_envelope(samples, sample_rate)

        return samples

    def _synthesize_sine(
        self,
        notes_data: List[Dict],
        output_path: str,
        voice_type: str,
        tempo: float
    ) -> str:
        """
        Synthesize using sine waves (Phase 1 prototype).

        Args:
            notes_data: List of note dictionaries.
            output_path: Output WAV file path.
            voice_type: Voice type for pitch offset.
            tempo: BPM.

        Returns:
            Path to generated file.
        """
        logger.info(f"Synthesizing with sine wave method")

        # Get pitch offset for voice type
        pitch_offset = self.VOICE_OFFSETS.get(voice_type, 0)

        # Collect all audio segments
        all_samples = []
        current_offset_ms = 0

        for i, note in enumerate(notes_data):
            # Calculate the note's start position in ms
            note_start_ms = self._duration_to_ms(note['offset'], tempo)
            note_duration_ms = self._duration_to_ms(note['duration'], tempo)

            # Add silence if there's a gap
            if note_start_ms > current_offset_ms:
                silence_duration = note_start_ms - current_offset_ms
                silence_samples = int(silence_duration * self.SAMPLE_RATE / 1000)
                all_samples.extend([0.0] * silence_samples)
                current_offset_ms = note_start_ms

            if note['pitch'] is None:
                # Rest - add silence
                silence_samples = int(note_duration_ms * self.SAMPLE_RATE / 1000)
                all_samples.extend([0.0] * silence_samples)
            else:
                # Note - generate tone
                adjusted_pitch = note['pitch'] + pitch_offset
                frequency = self._midi_to_hz(adjusted_pitch)

                # Ensure minimum duration for envelope
                actual_duration_ms = max(note_duration_ms, 100)
                tone_samples = self._generate_sine_tone(
                    frequency,
                    actual_duration_ms,
                    self.SAMPLE_RATE,
                    apply_envelope=True
                )
                all_samples.extend(tone_samples.tolist())

            current_offset_ms = note_start_ms + note_duration_ms

            # Log progress for long synthesis
            if (i + 1) % 50 == 0:
                logger.debug(f"Synthesized {i + 1}/{len(notes_data)} notes")

        # Convert to numpy array
        audio_array = np.array(all_samples, dtype=np.float64)

        # Normalize to prevent clipping
        max_val = np.max(np.abs(audio_array))
        if max_val > 0:
            audio_array = audio_array / max_val * 0.9  # Leave headroom

        # Convert to 16-bit integer samples
        audio_int16 = (audio_array * 32767).astype(np.int16)

        # Create AudioSegment from raw data
        audio_segment = AudioSegment(
            audio_int16.tobytes(),
            frame_rate=self.SAMPLE_RATE,
            sample_width=2,  # 16-bit
            channels=self.CHANNELS
        )

        # Normalize to -1 dB
        audio_segment = audio_segment.normalize()

        # Export
        audio_segment.export(output_path, format='wav')
        logger.info(f"Sine synthesis complete: {output_path}")

        return output_path

    def _synthesize_diffsinger(
        self,
        notes_data: List[Dict],
        lyrics: Optional[List[str]],
        output_path: str,
        voice_type: str,
        tempo: float
    ) -> str:
        """
        Synthesize using DiffSinger (Phase 2).

        This is a placeholder for Phase 2 implementation.
        """
        logger.warning("DiffSinger synthesis not yet implemented, falling back to sine")
        # TODO: Implement DiffSinger integration in Phase 2
        # - Load DiffSinger model
        # - Convert notes to DiffSinger format
        # - Run inference
        # - Post-process audio
        return self._synthesize_sine(notes_data, output_path, voice_type, tempo)

    def _synthesize_openutau(
        self,
        notes_data: List[Dict],
        lyrics: Optional[List[str]],
        output_path: str,
        voice_type: str,
        tempo: float
    ) -> str:
        """
        Synthesize using OpenUTAU (Phase 2).

        This is a placeholder for Phase 2 implementation.
        """
        logger.warning("OpenUTAU synthesis not yet implemented, falling back to sine")
        # TODO: Implement OpenUTAU integration in Phase 2
        # - Convert notes to USTX format
        # - Call OpenUTAU CLI
        # - Process output
        return self._synthesize_sine(notes_data, output_path, voice_type, tempo)

    def get_estimated_duration(
        self,
        notes_data: List[Dict],
        tempo: float = 120.0
    ) -> float:
        """
        Estimate the duration of synthesis in seconds.

        Args:
            notes_data: List of note dictionaries.
            tempo: BPM.

        Returns:
            Estimated duration in seconds.
        """
        if not notes_data:
            return 0.0

        last_note = notes_data[-1]
        total_beats = last_note['offset'] + last_note['duration']
        seconds_per_beat = 60.0 / tempo

        return total_beats * seconds_per_beat

    @property
    def supported_voice_types(self) -> List[str]:
        """Get list of supported voice types."""
        return list(self.VOICE_OFFSETS.keys())
