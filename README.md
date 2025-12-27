# ChoirSynth

**Transform Scores into Choir** - AI-powered choral voice synthesis system

[![Python Version](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://github.com/yourusername/choirsynth/workflows/Tests/badge.svg)](https://github.com/yourusername/choirsynth/actions)

ChoirSynth is an AI-powered choral voice synthesis system that transforms MusicXML/MIDI scores into realistic choir performances with part-based voice synthesis (Soprano, Alto, Tenor, Bass).

## Features

- **Score Parsing**: Support for MusicXML and MIDI file formats
- **Part-based Synthesis**: Independent synthesis for Soprano, Alto, Tenor, and Bass
- **Audio Mixing**: Per-part volume control and professional mixing
- **Web Interface**: Drag-and-drop upload with real-time audio player
- **Docker Support**: Easy deployment with Docker containers
- **CLI Tool**: Command-line interface for batch processing

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/choirsynth.git
cd choirsynth

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install system dependencies (Ubuntu/Debian)
sudo apt-get install ffmpeg libsndfile1
```

### Running the Web Server

```bash
python app.py

# Open http://localhost:5000 in your browser
```

### CLI Usage

```bash
# Synthesize a score
choirsynth synthesize examples/sample_satb.musicxml -o output.wav

# Analyze a score
choirsynth analyze examples/sample_satb.musicxml

# Start the server
choirsynth serve --host 0.0.0.0 --port 5000
```

### Docker

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f
```

## API Reference

### Upload Score

```http
POST /api/upload
Content-Type: multipart/form-data

file: <MusicXML/MIDI file>
method: sine|diffsinger|openutau (optional)
```

### Check Status

```http
GET /api/status/<job_id>
```

### Download Audio

```http
GET /api/download/<job_id>/mixed
GET /api/download/<job_id>/<part_name>
```

### Health Check

```http
GET /api/health
```

## Development

### Running Tests

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=choirsynth
```

### Code Style

```bash
# Format code
black choirsynth tests

# Lint
flake8 choirsynth tests

# Type check
mypy choirsynth
```

## Roadmap

### Phase 1 (Current - Prototype)
- [x] Score parsing (MusicXML/MIDI)
- [x] Sine wave synthesis
- [x] Web interface
- [x] CLI tool

### Phase 2 (In Progress)
- [ ] DiffSinger integration
- [ ] OpenUTAU support
- [ ] MIDI to USTX conversion

### Phase 3 (Future)
- [ ] Custom voice bank training
- [ ] WebSocket real-time streaming
- [ ] Multi-language lyrics support

## Project Structure

```
choirsynth/
├── choirsynth/           # Main package
│   ├── core/             # Core modules (parser, synthesizer, mixer)
│   ├── api/              # REST API routes
│   └── utils/            # Utility functions
├── templates/            # HTML templates
├── static/               # CSS, JS, images
├── tests/                # Test suite
├── docs/                 # Documentation
└── examples/             # Sample files
```

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [music21](https://web.mit.edu/music21/) - Music score processing
- [DiffSinger](https://github.com/openvpi/DiffSinger) - AI voice synthesis
- [OpenUTAU](https://github.com/stakira/OpenUtau) - UTAU engine
