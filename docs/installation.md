# Installation Guide

## System Requirements

- Python 3.10 or higher
- ffmpeg
- libsndfile

## Quick Installation

### Using pip

```bash
pip install choirsynth
```

### From Source

```bash
git clone https://github.com/yourusername/choirsynth.git
cd choirsynth
pip install -e .
```

## System Dependencies

### Ubuntu/Debian

```bash
sudo apt-get update
sudo apt-get install ffmpeg libsndfile1
```

### macOS

```bash
brew install ffmpeg libsndfile
```

### Windows

Download and install ffmpeg from https://ffmpeg.org/download.html

## Docker Installation

```bash
docker pull yourusername/choirsynth
docker run -p 5000:5000 yourusername/choirsynth
```

## Verification

```bash
choirsynth --version
```

## Troubleshooting

### ffmpeg not found

Ensure ffmpeg is in your system PATH.

### Import errors

Make sure all dependencies are installed:

```bash
pip install -r requirements.txt
```
