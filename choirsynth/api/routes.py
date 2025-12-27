"""
REST API routes for ChoirSynth.

Provides endpoints for file upload, synthesis status, and download.
"""

import logging
import os
import threading
import uuid
from datetime import datetime
from pathlib import Path
from queue import Queue
from typing import Dict, Optional

from flask import Blueprint, request, jsonify, send_file, current_app

from choirsynth.core.parser import ChoralParser
from choirsynth.core.synthesizer import VoiceSynthesizer
from choirsynth.core.mixer import ChoralMixer
from choirsynth.utils.validators import (
    validate_file_extension,
    validate_file_size,
    sanitize_filename,
    ALLOWED_SCORE_EXTENSIONS
)
from choirsynth.utils.file_utils import cleanup_job_files

logger = logging.getLogger(__name__)

# Blueprint
api_bp = Blueprint('api', __name__)

# Job management
job_queue: Queue = Queue()
job_status: Dict[str, Dict] = {}

# Server start time for uptime calculation
_server_start_time = datetime.utcnow()


def get_upload_folder() -> Path:
    """Get upload folder path from app config or default."""
    if current_app:
        return Path(current_app.config.get('UPLOAD_FOLDER', 'uploads'))
    return Path('uploads')


def get_output_folder() -> Path:
    """Get output folder path from app config or default."""
    if current_app:
        return Path(current_app.config.get('OUTPUT_FOLDER', 'outputs'))
    return Path('outputs')


def background_worker():
    """Background worker for processing synthesis jobs."""
    while True:
        try:
            job_data = job_queue.get()
            if job_data is None:
                break

            job_id = job_data['job_id']
            score_path = job_data['score_path']
            method = job_data['method']
            parts_filter = job_data.get('parts')

            process_job(job_id, score_path, method, parts_filter)

        except Exception as e:
            logger.error(f"Background worker error: {e}")
        finally:
            job_queue.task_done()


def process_job(
    job_id: str,
    score_path: str,
    method: str,
    parts_filter: Optional[list] = None
):
    """
    Process a synthesis job.

    Args:
        job_id: Unique job identifier.
        score_path: Path to the uploaded score file.
        method: Synthesis method.
        parts_filter: Optional list of parts to synthesize.
    """
    output_folder = get_output_folder()
    output_folder.mkdir(parents=True, exist_ok=True)

    try:
        # Update status: parsing
        job_status[job_id]['status'] = 'processing'
        job_status[job_id]['current_stage'] = 'parsing'
        job_status[job_id]['progress'] = 5

        # Parse score
        parser = ChoralParser(score_path)
        score_parts = parser.extract_parts()
        tempo = parser.get_tempo()

        # Filter parts if requested
        if parts_filter:
            score_parts = {
                k: v for k, v in score_parts.items()
                if k in parts_filter
            }

        job_status[job_id]['parts'] = {}
        job_status[job_id]['progress'] = 10

        # Update status: synthesis
        job_status[job_id]['current_stage'] = 'synthesis'

        # Synthesize each part
        synthesizer = VoiceSynthesizer(method=method)
        mixer = ChoralMixer()

        total_parts = len(score_parts)
        for idx, (part_name, part_data) in enumerate(score_parts.items()):
            output_wav = output_folder / f"{job_id}_{part_name}.wav"

            # Synthesize
            synthesizer.synthesize_part(
                part_data['notes'],
                part_data.get('lyrics', []),
                str(output_wav),
                voice_type=part_name.lower(),
                tempo=tempo
            )

            # Add to mixer
            mixer.add_track(part_name, str(output_wav))

            # Update part status
            job_status[job_id]['parts'][part_name] = {
                'status': 'completed',
                'duration_sec': synthesizer.get_estimated_duration(
                    part_data['notes'], tempo
                ),
                'url': f"/api/download/{job_id}/{part_name}"
            }

            # Update progress (10-80% for synthesis)
            progress = 10 + int(((idx + 1) / total_parts) * 70)
            job_status[job_id]['progress'] = progress

            logger.info(f"Job {job_id}: Synthesized {part_name}")

        # Update status: mixing
        job_status[job_id]['current_stage'] = 'mixing'
        job_status[job_id]['progress'] = 85

        # Mix all tracks
        mixed_path = output_folder / f"{job_id}_mixed.wav"
        mixer.mix(str(mixed_path))

        job_status[job_id]['progress'] = 95

        # Complete
        job_status[job_id]['status'] = 'completed'
        job_status[job_id]['progress'] = 100
        job_status[job_id]['current_stage'] = 'complete'
        job_status[job_id]['mixed_url'] = f"/api/download/{job_id}/mixed"
        job_status[job_id]['completed_at'] = datetime.utcnow().isoformat() + 'Z'

        logger.info(f"Job {job_id}: Completed successfully")

    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}")
        job_status[job_id]['status'] = 'failed'
        job_status[job_id]['error'] = str(e)


# Start background worker thread
_worker_thread = threading.Thread(target=background_worker, daemon=True)
_worker_thread.start()


@api_bp.route('/upload', methods=['POST'])
def upload_file():
    """
    Upload a score file and start synthesis.

    Request (multipart/form-data):
        file: Score file (MusicXML/MIDI)
        method: Synthesis method (optional, default: sine)
        parts: Comma-separated part names (optional)

    Response 200:
        {
            "job_id": "uuid",
            "status": "processing",
            "parts": ["Soprano", "Alto", ...],
            "estimated_time": 15
        }
    """
    # Check if file is present
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({'error': 'No file selected'}), 400

    # Validate file extension
    if not validate_file_extension(file.filename, ALLOWED_SCORE_EXTENSIONS):
        return jsonify({
            'error': 'Invalid file format',
            'details': f"Only {', '.join(ALLOWED_SCORE_EXTENSIONS)} files are supported"
        }), 400

    # Get options
    method = request.form.get('method', 'sine')
    parts_str = request.form.get('parts', '')
    parts_filter = [p.strip() for p in parts_str.split(',') if p.strip()] or None

    # Generate job ID
    job_id = str(uuid.uuid4())

    # Save file
    upload_folder = get_upload_folder()
    upload_folder.mkdir(parents=True, exist_ok=True)

    safe_filename = sanitize_filename(file.filename)
    file_path = upload_folder / f"{job_id}_{safe_filename}"
    file.save(str(file_path))

    # Validate file size
    max_size = current_app.config.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024)
    if not validate_file_size(str(file_path), max_size):
        file_path.unlink()
        return jsonify({
            'error': 'File too large',
            'max_size': f"{max_size // (1024 * 1024)}MB"
        }), 413

    # Quick parse to get parts
    try:
        parser = ChoralParser(str(file_path))
        detected_parts = parser.get_part_names()
    except Exception as e:
        file_path.unlink()
        return jsonify({
            'error': 'Failed to parse score',
            'details': str(e)
        }), 400

    # Initialize job status
    job_status[job_id] = {
        'job_id': job_id,
        'status': 'queued',
        'progress': 0,
        'current_stage': 'queued',
        'parts': {},
        'created_at': datetime.utcnow().isoformat() + 'Z',
        'file_name': safe_filename
    }

    # Queue job
    job_queue.put({
        'job_id': job_id,
        'score_path': str(file_path),
        'method': method,
        'parts': parts_filter
    })

    # Estimate time (rough: 1 second per note per part)
    estimated_time = len(detected_parts) * 5

    return jsonify({
        'job_id': job_id,
        'status': 'processing',
        'parts': detected_parts,
        'estimated_time': estimated_time
    })


@api_bp.route('/status/<job_id>', methods=['GET'])
def get_status(job_id: str):
    """
    Get job status.

    Response 200:
        {
            "job_id": "uuid",
            "status": "completed",
            "progress": 100,
            "current_stage": "complete",
            "parts": {...},
            "mixed_url": "/api/download/uuid/mixed",
            ...
        }

    Response 404:
        {"error": "Job not found"}
    """
    if job_id not in job_status:
        return jsonify({
            'error': 'Job not found',
            'job_id': job_id
        }), 404

    return jsonify(job_status[job_id])


@api_bp.route('/download/<job_id>/<track>', methods=['GET'])
def download_track(job_id: str, track: str):
    """
    Download an audio file.

    Args:
        job_id: Job ID
        track: 'mixed' or part name (Soprano, Alto, etc.)

    Response 200:
        Audio file (WAV)

    Response 404:
        {"error": "File not found"}
    """
    if job_id not in job_status:
        return jsonify({
            'error': 'Job not found',
            'job_id': job_id
        }), 404

    output_folder = get_output_folder()

    if track.lower() == 'mixed':
        file_path = output_folder / f"{job_id}_mixed.wav"
        filename = f"choirsynth_mixed.wav"
    else:
        file_path = output_folder / f"{job_id}_{track}.wav"
        filename = f"choirsynth_{track.lower()}.wav"

    if not file_path.exists():
        return jsonify({'error': 'File not found'}), 404

    return send_file(
        str(file_path),
        mimetype='audio/wav',
        as_attachment=True,
        download_name=filename
    )


@api_bp.route('/job/<job_id>', methods=['DELETE'])
def delete_job(job_id: str):
    """
    Delete a job and its files.

    Response 200:
        {"message": "Job deleted successfully"}

    Response 404:
        {"error": "Job not found"}
    """
    if job_id not in job_status:
        return jsonify({
            'error': 'Job not found',
            'job_id': job_id
        }), 404

    # Clean up files
    upload_folder = get_upload_folder()
    output_folder = get_output_folder()

    cleanup_job_files(job_id, str(upload_folder))
    cleanup_job_files(job_id, str(output_folder))

    # Remove from status
    del job_status[job_id]

    return jsonify({
        'message': 'Job deleted successfully',
        'job_id': job_id
    })


@api_bp.route('/analyze/<job_id>', methods=['GET'])
def analyze_job(job_id: str):
    """
    Get score analysis for a job.

    Response 200:
        {
            "job_id": "uuid",
            "tempo": 120,
            "time_signature": [4, 4],
            "total_duration": 45.2,
            "parts": {...}
        }
    """
    if job_id not in job_status:
        return jsonify({
            'error': 'Job not found',
            'job_id': job_id
        }), 404

    job = job_status[job_id]
    upload_folder = get_upload_folder()

    # Find the original score file
    score_files = list(upload_folder.glob(f"{job_id}_*"))
    if not score_files:
        return jsonify({'error': 'Score file not found'}), 404

    try:
        parser = ChoralParser(str(score_files[0]))
        analysis = parser.get_analysis()
        analysis['job_id'] = job_id
        return jsonify(analysis)
    except Exception as e:
        return jsonify({
            'error': 'Analysis failed',
            'details': str(e)
        }), 500


@api_bp.route('/health', methods=['GET'])
def health_check():
    """
    Server health check.

    Response 200:
        {
            "status": "healthy",
            "version": "0.1.0-alpha",
            "uptime_seconds": 3600,
            "active_jobs": 2
        }
    """
    from choirsynth import __version__

    uptime = (datetime.utcnow() - _server_start_time).total_seconds()
    active_jobs = sum(
        1 for j in job_status.values()
        if j['status'] in ('queued', 'processing')
    )

    return jsonify({
        'status': 'healthy',
        'version': __version__,
        'uptime_seconds': int(uptime),
        'active_jobs': active_jobs
    })


@api_bp.route('/jobs', methods=['GET'])
def list_jobs():
    """
    List all jobs.

    Response 200:
        {
            "jobs": [...]
        }
    """
    jobs = list(job_status.values())

    # Sort by created_at descending
    jobs.sort(
        key=lambda x: x.get('created_at', ''),
        reverse=True
    )

    return jsonify({'jobs': jobs})
