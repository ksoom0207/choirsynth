# Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Web Browser                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │   Upload    │  │   Player    │  │    Download         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     Flask Application                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  REST API   │  │  Templates  │  │  Static Files       │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      Core Modules                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │   Parser    │──│ Synthesizer │──│      Mixer          │  │
│  │ (music21)   │  │  (pydub)    │  │     (pydub)         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     File System                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │   Uploads   │  │   Outputs   │  │      Models         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Module Descriptions

### Parser (choirsynth/core/parser.py)

Handles MusicXML and MIDI file parsing using music21 library.

- Extracts note data (pitch, duration, lyrics)
- Identifies parts (Soprano, Alto, Tenor, Bass)
- Extracts tempo and time signature

### Synthesizer (choirsynth/core/synthesizer.py)

Converts note data into audio waveforms.

- **Sine method**: Prototype using pydub sine wave generator
- **DiffSinger method**: AI-based synthesis (Phase 2)
- **OpenUTAU method**: UTAU-based synthesis (Phase 2)

### Mixer (choirsynth/core/mixer.py)

Combines multiple audio tracks into final output.

- Volume adjustment per track
- Length normalization
- Peak normalization

## Data Flow

1. **Upload**: User uploads score file
2. **Parse**: Parser extracts part data
3. **Synthesize**: Each part is synthesized independently
4. **Mix**: All parts are combined
5. **Download**: User downloads result

## Background Processing

Jobs are processed asynchronously using a threaded queue:

```python
job_queue.put({
    'job_id': uuid,
    'score_path': path,
    'method': 'sine',
    'parts': ['Soprano', 'Alto']
})
```

Worker thread processes jobs sequentially and updates status.
