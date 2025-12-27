/**
 * ChoirSynth - Main Application JavaScript
 */

// Global state
let currentJobId = null;
let statusCheckInterval = null;

// DOM Elements
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const fileInfo = document.getElementById('file-info');
const fileName = document.getElementById('file-name');
const clearFile = document.getElementById('clear-file');
const uploadSection = document.getElementById('upload-section');
const progressSection = document.getElementById('progress-section');
const resultSection = document.getElementById('result-section');
const errorSection = document.getElementById('error-section');
const options = document.getElementById('options');
const startButton = document.getElementById('start-synthesis');
const cancelButton = document.getElementById('cancel-job');
const newUploadButton = document.getElementById('new-upload');
const errorRetryButton = document.getElementById('error-retry');

// Initialize event listeners
function init() {
    // Drop zone events
    dropZone.addEventListener('click', () => fileInput.click());
    dropZone.addEventListener('dragover', handleDragOver);
    dropZone.addEventListener('dragleave', handleDragLeave);
    dropZone.addEventListener('drop', handleDrop);

    // File input
    fileInput.addEventListener('change', handleFileSelect);

    // Clear file button
    if (clearFile) {
        clearFile.addEventListener('click', resetFileSelection);
    }

    // Start synthesis button
    if (startButton) {
        startButton.addEventListener('click', startSynthesis);
    }

    // Cancel button
    if (cancelButton) {
        cancelButton.addEventListener('click', cancelJob);
    }

    // New upload button
    if (newUploadButton) {
        newUploadButton.addEventListener('click', resetUI);
    }

    // Error retry button
    if (errorRetryButton) {
        errorRetryButton.addEventListener('click', resetUI);
    }
}

// Drag and drop handlers
function handleDragOver(e) {
    e.preventDefault();
    dropZone.classList.add('drag-over');
}

function handleDragLeave(e) {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
}

function handleDrop(e) {
    e.preventDefault();
    dropZone.classList.remove('drag-over');

    const file = e.dataTransfer.files[0];
    if (file && isValidFile(file)) {
        fileInput.files = e.dataTransfer.files;
        displayFileName(file.name);
    }
}

// File selection handler
function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file && isValidFile(file)) {
        displayFileName(file.name);
    }
}

// Validate file type
function isValidFile(file) {
    const validExtensions = ['.musicxml', '.xml', '.mid', '.midi'];
    const extension = '.' + file.name.split('.').pop().toLowerCase();

    if (!validExtensions.includes(extension)) {
        showError('Invalid file format. Please upload a MusicXML or MIDI file.');
        return false;
    }

    return true;
}

// Display selected file name
function displayFileName(name) {
    dropZone.style.display = 'none';
    fileInfo.style.display = 'flex';
    fileName.textContent = name;
    options.style.display = 'flex';
}

// Reset file selection
function resetFileSelection() {
    fileInput.value = '';
    dropZone.style.display = 'block';
    fileInfo.style.display = 'none';
    options.style.display = 'none';
}

// Start synthesis
async function startSynthesis() {
    const file = fileInput.files[0];
    if (!file) {
        showError('Please select a file first.');
        return;
    }

    const method = document.getElementById('synthesis-method').value;

    const formData = new FormData();
    formData.append('file', file);
    formData.append('method', method);

    try {
        // Show progress section
        uploadSection.style.display = 'none';
        progressSection.style.display = 'block';
        updateProgress(0, 'Uploading...');

        // Upload file
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Upload failed');
        }

        const data = await response.json();
        currentJobId = data.job_id;

        // Start status checking
        checkStatus();
        statusCheckInterval = setInterval(checkStatus, 2000);

    } catch (error) {
        console.error('Synthesis error:', error);
        showError(error.message);
    }
}

// Check job status
async function checkStatus() {
    if (!currentJobId) return;

    try {
        const response = await fetch(`/api/status/${currentJobId}`);
        const data = await response.json();

        // Update progress
        updateProgress(data.progress, getStageText(data.current_stage));

        if (data.status === 'completed') {
            clearInterval(statusCheckInterval);
            displayResults(data);
        } else if (data.status === 'failed') {
            clearInterval(statusCheckInterval);
            showError(data.error || 'Synthesis failed');
        }

    } catch (error) {
        console.error('Status check error:', error);
    }
}

// Get stage text
function getStageText(stage) {
    const stages = {
        'queued': 'Waiting in queue...',
        'parsing': 'Analyzing score...',
        'synthesis': 'Synthesizing voices...',
        'mixing': 'Mixing tracks...',
        'complete': 'Complete!'
    };
    return stages[stage] || 'Processing...';
}

// Update progress bar
function updateProgress(percent, text) {
    const progressFill = document.getElementById('progress-fill');
    const progressText = document.getElementById('progress-text');

    progressFill.style.width = percent + '%';
    progressText.textContent = text + ' (' + percent + '%)';
}

// Display results
function displayResults(data) {
    progressSection.style.display = 'none';
    resultSection.style.display = 'block';

    // Set mixed audio source
    const mixedPlayer = document.getElementById('mixed-player');
    mixedPlayer.src = data.mixed_url;

    // Generate part players
    const partsContainer = document.getElementById('parts-container');
    partsContainer.innerHTML = '';

    for (const [partName, partData] of Object.entries(data.parts)) {
        const partCard = document.createElement('div');
        partCard.className = 'player-card';
        partCard.innerHTML = `
            <h4>${partName}</h4>
            <audio controls src="${partData.url}"></audio>
            <button class="btn-download" data-track="${partName}">
                Download ${partName}
            </button>
        `;
        partsContainer.appendChild(partCard);
    }

    // Add download event listeners
    document.querySelectorAll('.btn-download').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const track = e.target.dataset.track;
            downloadTrack(track);
        });
    });
}

// Download track
function downloadTrack(track) {
    if (!currentJobId) return;
    window.location.href = `/api/download/${currentJobId}/${track}`;
}

// Cancel job
async function cancelJob() {
    if (!currentJobId) return;

    clearInterval(statusCheckInterval);

    try {
        await fetch(`/api/job/${currentJobId}`, {
            method: 'DELETE'
        });
    } catch (error) {
        console.error('Cancel error:', error);
    }

    resetUI();
}

// Show error
function showError(message) {
    uploadSection.style.display = 'none';
    progressSection.style.display = 'none';
    resultSection.style.display = 'none';
    errorSection.style.display = 'block';

    document.getElementById('error-message').textContent = message;

    clearInterval(statusCheckInterval);
}

// Reset UI
function resetUI() {
    uploadSection.style.display = 'block';
    progressSection.style.display = 'none';
    resultSection.style.display = 'none';
    errorSection.style.display = 'none';

    resetFileSelection();

    currentJobId = null;
    clearInterval(statusCheckInterval);
}

// Initialize on load
document.addEventListener('DOMContentLoaded', init);
