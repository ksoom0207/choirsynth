"""
Tests for the REST API module.
"""

import io
import pytest


class TestAPIHealth:
    """Test cases for health check endpoint."""

    def test_health_check(self, client):
        """Test health check returns correct data."""
        response = client.get('/api/health')

        assert response.status_code == 200
        data = response.get_json()

        assert data['status'] == 'healthy'
        assert 'version' in data
        assert 'uptime_seconds' in data
        assert 'active_jobs' in data


class TestAPIUpload:
    """Test cases for file upload endpoint."""

    def test_upload_valid_musicxml(self, client, sample_musicxml):
        """Test uploading a valid MusicXML file."""
        with open(sample_musicxml, 'rb') as f:
            data = {
                'file': (f, 'test.musicxml'),
                'method': 'sine'
            }

            response = client.post(
                '/api/upload',
                data=data,
                content_type='multipart/form-data'
            )

        assert response.status_code == 200
        json_data = response.get_json()

        assert 'job_id' in json_data
        assert json_data['status'] == 'processing'
        assert 'parts' in json_data

    def test_upload_no_file(self, client):
        """Test upload without file."""
        response = client.post('/api/upload')

        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data

    def test_upload_invalid_format(self, client):
        """Test upload with invalid file format."""
        data = {
            'file': (io.BytesIO(b'invalid content'), 'test.txt')
        }

        response = client.post(
            '/api/upload',
            data=data,
            content_type='multipart/form-data'
        )

        assert response.status_code == 400
        json_data = response.get_json()
        assert 'error' in json_data
        assert 'Invalid file format' in json_data['error']


class TestAPIStatus:
    """Test cases for job status endpoint."""

    def test_status_nonexistent_job(self, client):
        """Test status for nonexistent job."""
        response = client.get('/api/status/nonexistent-job-id')

        assert response.status_code == 404
        data = response.get_json()
        assert 'error' in data

    def test_status_after_upload(self, client, sample_musicxml):
        """Test status after uploading a file."""
        # Upload file first
        with open(sample_musicxml, 'rb') as f:
            upload_response = client.post(
                '/api/upload',
                data={'file': (f, 'test.musicxml')},
                content_type='multipart/form-data'
            )

        job_id = upload_response.get_json()['job_id']

        # Check status
        response = client.get(f'/api/status/{job_id}')

        assert response.status_code == 200
        data = response.get_json()
        assert data['job_id'] == job_id
        assert 'status' in data


class TestAPIDownload:
    """Test cases for download endpoint."""

    def test_download_nonexistent_job(self, client):
        """Test download for nonexistent job."""
        response = client.get('/api/download/nonexistent-job-id/mixed')

        assert response.status_code == 404


class TestAPIJobManagement:
    """Test cases for job management endpoints."""

    def test_delete_nonexistent_job(self, client):
        """Test deleting nonexistent job."""
        response = client.delete('/api/job/nonexistent-job-id')

        assert response.status_code == 404

    def test_delete_job(self, client, sample_musicxml):
        """Test deleting a job."""
        # Upload file first
        with open(sample_musicxml, 'rb') as f:
            upload_response = client.post(
                '/api/upload',
                data={'file': (f, 'test.musicxml')},
                content_type='multipart/form-data'
            )

        job_id = upload_response.get_json()['job_id']

        # Delete job
        response = client.delete(f'/api/job/{job_id}')

        assert response.status_code == 200
        data = response.get_json()
        assert 'message' in data


class TestAPIJobsList:
    """Test cases for jobs list endpoint."""

    def test_list_jobs(self, client):
        """Test listing jobs."""
        response = client.get('/api/jobs')

        assert response.status_code == 200
        data = response.get_json()
        assert 'jobs' in data
        assert isinstance(data['jobs'], list)
