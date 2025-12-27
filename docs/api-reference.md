# API Reference

## REST API Endpoints

### POST /api/upload

Upload a score file and start synthesis.

**Request:**
```
Content-Type: multipart/form-data

file: <MusicXML/MIDI file>
method: sine|diffsinger|openutau (optional, default: sine)
parts: Soprano,Alto (optional, specific parts only)
```

**Response 200:**
```json
{
    "job_id": "uuid",
    "status": "processing",
    "parts": ["Soprano", "Alto", "Tenor", "Bass"],
    "estimated_time": 15
}
```

### GET /api/status/<job_id>

Get job processing status.

**Response 200:**
```json
{
    "job_id": "uuid",
    "status": "completed",
    "progress": 100,
    "current_stage": "complete",
    "parts": {
        "Soprano": {
            "status": "completed",
            "duration_sec": 45.2,
            "url": "/api/download/uuid/Soprano"
        }
    },
    "mixed_url": "/api/download/uuid/mixed"
}
```

### GET /api/download/<job_id>/<track>

Download audio file.

**Parameters:**
- `track`: "mixed" or part name (Soprano, Alto, Tenor, Bass)

**Response 200:**
```
Content-Type: audio/wav
```

### DELETE /api/job/<job_id>

Delete a job and its files.

### GET /api/analyze/<job_id>

Get score analysis information.

### GET /api/health

Server health check.

**Response 200:**
```json
{
    "status": "healthy",
    "version": "0.1.0-alpha",
    "uptime_seconds": 3600,
    "active_jobs": 2
}
```

### GET /api/jobs

List all jobs.

## Python API

### ChoralParser

```python
from choirsynth.core.parser import ChoralParser

parser = ChoralParser('score.musicxml')
parts = parser.extract_parts()
tempo = parser.get_tempo()
time_sig = parser.get_time_signature()
```

### VoiceSynthesizer

```python
from choirsynth.core.synthesizer import VoiceSynthesizer

synth = VoiceSynthesizer(method='sine')
synth.synthesize_part(notes, output_path='output.wav', voice_type='soprano')
```

### ChoralMixer

```python
from choirsynth.core.mixer import ChoralMixer

mixer = ChoralMixer()
mixer.add_track('Soprano', 'soprano.wav')
mixer.add_track('Alto', 'alto.wav', volume_db=-3.0)
mixer.mix('output.wav')
```
