"""
Setup script for ChoirSynth package.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read version
version = {}
with open("choirsynth/__version__.py") as f:
    exec(f.read(), version)

# Read long description
readme = Path("README.md")
long_description = readme.read_text(encoding="utf-8") if readme.exists() else ""

setup(
    name="choirsynth",
    version=version["__version__"],
    author="ChoirSynth Team",
    author_email="contact@choirsynth.dev",
    description="AI-powered choral voice synthesis from music scores",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/choirsynth",
    packages=find_packages(exclude=["tests", "tests.*"]),
    include_package_data=True,
    python_requires=">=3.10",
    install_requires=[
        "Flask>=3.0.0",
        "Flask-CORS>=4.0.0",
        "music21>=9.1.0",
        "mido>=1.3.0",
        "pydub>=0.25.1",
        "numpy>=1.24.0",
        "python-dotenv>=1.0.0",
        "click>=8.1.0",
        "PyYAML>=6.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "pytest-flask>=1.3.0",
            "black>=23.12.0",
            "flake8>=6.1.0",
            "mypy>=1.7.0",
        ],
        "diffsinger": [
            "torch>=2.0.0",
            "g2pk>=0.9.4",
        ],
    },
    entry_points={
        "console_scripts": [
            "choirsynth=choirsynth.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Environment :: Console",
        "Environment :: Web Environment",
        "Framework :: Flask",
        "Intended Audience :: End Users/Desktop",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Sound/Audio :: Sound Synthesis",
        "Topic :: Multimedia :: Sound/Audio :: MIDI",
    ],
    keywords="choir, synthesis, musicxml, midi, voice, audio",
    license="MIT",
)
