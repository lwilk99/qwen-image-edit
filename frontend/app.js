// API Configuration
const API_BASE_URL = 'http://localhost:8000';

// DOM Elements
const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('fileInput');
const previewContainer = document.getElementById('previewContainer');
const previewImage = document.getElementById('previewImage');
const removeImage = document.getElementById('removeImage');
const promptInput = document.getElementById('promptInput');
const submitBtn = document.getElementById('submitBtn');
const statusMessage = document.getElementById('statusMessage');
const resultPanel = document.getElementById('resultPanel');
const originalResult = document.getElementById('originalResult');
const editedResult = document.getElementById('editedResult');
const downloadBtn = document.getElementById('downloadBtn');
const newEditBtn = document.getElementById('newEditBtn');
const errorModal = document.getElementById('errorModal');
const errorMessage = document.getElementById('errorMessage');
const closeModal = document.getElementById('closeModal');

// State
let selectedFile = null;
let editedImageData = null;

// Initialize
function init() {
    setupDropzone();
    setupEventListeners();
}

// Dropzone Setup
function setupDropzone() {
    // Click to open file picker
    dropzone.addEventListener('click', () => fileInput.click());

    // Drag and drop events
    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.classList.add('drag-over');
    });

    dropzone.addEventListener('dragleave', () => {
        dropzone.classList.remove('drag-over');
    });

    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.classList.remove('drag-over');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });

    // File input change
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });
}

// Handle file selection
function handleFileSelect(file) {
    if (!file.type.startsWith('image/')) {
        showError('Please select an image file');
        return;
    }

    selectedFile = file;

    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => {
        previewImage.src = e.target.result;
        dropzone.style.display = 'none';
        previewContainer.style.display = 'block';
        updateSubmitButton();
    };
    reader.readAsDataURL(file);
}

// Remove selected image
function removeSelectedImage() {
    selectedFile = null;
    fileInput.value = '';
    previewImage.src = '';
    previewContainer.style.display = 'none';
    dropzone.style.display = 'block';
    updateSubmitButton();
}

// Update submit button state
function updateSubmitButton() {
    const hasImage = selectedFile !== null;
    const hasPrompt = promptInput.value.trim().length > 0;
    submitBtn.disabled = !(hasImage && hasPrompt);
}

// Setup event listeners
function setupEventListeners() {
    // Remove image button
    removeImage.addEventListener('click', removeSelectedImage);

    // Prompt input
    promptInput.addEventListener('input', updateSubmitButton);

    // Example prompts
    document.querySelectorAll('.example-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            promptInput.value = btn.dataset.prompt;
            updateSubmitButton();
            promptInput.focus();
        });
    });

    // Submit button
    submitBtn.addEventListener('click', handleSubmit);

    // Download button
    downloadBtn.addEventListener('click', handleDownload);

    // Edit result button - use result as new input
    const editResultBtn = document.getElementById('editResultBtn');
    if (editResultBtn) {
        editResultBtn.addEventListener('click', useResultAsInput);
    }

    // New edit button
    newEditBtn.addEventListener('click', resetEditor);

    // Modal close
    closeModal.addEventListener('click', () => {
        errorModal.style.display = 'none';
    });

    // Close modal on outside click
    errorModal.addEventListener('click', (e) => {
        if (e.target === errorModal) {
            errorModal.style.display = 'none';
        }
    });
}

// Handle form submission
async function handleSubmit() {
    if (!selectedFile || !promptInput.value.trim()) {
        showError('Please select an image and enter a prompt');
        return;
    }

    setLoading(true);
    showStatus('Uploading image and processing... This may take 30-60 seconds on first request.', 'info');

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('prompt', promptInput.value.trim());

    try {
        const response = await fetch(`${API_BASE_URL}/api/edit`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || `HTTP error: ${response.status}`);
        }

        const result = await response.json();
        handleEditResult(result);
    } catch (error) {
        console.error('Edit error:', error);
        if (error.message.includes('Failed to fetch')) {
            showError('Cannot connect to the server. Make sure the backend is running on port 8000.');
        } else {
            showError(error.message || 'An error occurred while processing the image');
        }
        setLoading(false);
        hideStatus();
    }
}

// Handle successful edit result
function handleEditResult(result) {
    setLoading(false);
    hideStatus();

    // Extract the output image from the result
    let outputImage = null;

    if (result.output) {
        // Handle different output formats from RunPod
        if (typeof result.output === 'string') {
            outputImage = result.output;
        } else if (result.output.output_image_base64) {
            // This is the format from qwen-image-edit-runpod handler
            outputImage = result.output.output_image_base64;
        } else if (result.output.image) {
            outputImage = result.output.image;
        } else if (result.output.image_url) {
            outputImage = result.output.image_url;
        } else if (result.output.result) {
            outputImage = result.output.result;
        }
    }

    if (!outputImage) {
        showError('No output image received from the API. Check console for details.');
        console.log('Full result:', result);
        return;
    }

    // Store for download and re-editing
    editedImageData = outputImage;
    console.log('editedImageData set, length:', editedImageData ? editedImageData.length : 0);

    // Show original and edited images
    originalResult.src = previewImage.src;

    // Handle base64 or URL
    if (outputImage.startsWith('data:') || outputImage.startsWith('http')) {
        editedResult.src = outputImage;
    } else {
        // Assume base64 without prefix
        editedResult.src = `data:image/png;base64,${outputImage}`;
    }

    // Show result panel
    resultPanel.style.display = 'block';
    resultPanel.scrollIntoView({ behavior: 'smooth' });
}

// Handle download
function handleDownload() {
    if (!editedImageData) return;

    const link = document.createElement('a');
    link.download = `qwen-edit-${Date.now()}.png`;

    if (editedImageData.startsWith('data:')) {
        link.href = editedImageData;
    } else if (editedImageData.startsWith('http')) {
        // For URLs, open in new tab (CORS may prevent download)
        window.open(editedImageData, '_blank');
        return;
    } else {
        link.href = `data:image/png;base64,${editedImageData}`;
    }

    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// Reset editor for new edit
function resetEditor() {
    removeSelectedImage();
    promptInput.value = '';
    resultPanel.style.display = 'none';
    editedImageData = null;
    hideStatus();
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Use the edited result as the new input for further editing
function useResultAsInput() {
    if (!editedImageData) {
        console.error('No edited image data available');
        return;
    }

    // Get the base64 data (with or without prefix)
    let base64Data = editedImageData;
    let base64Content = editedImageData;

    if (base64Data.startsWith('data:')) {
        base64Content = base64Data.split(',')[1];
    } else {
        base64Data = `data:image/png;base64,${base64Data}`;
    }

    // Convert base64 to blob using atob (more reliable than fetch)
    try {
        const byteCharacters = atob(base64Content);
        const byteNumbers = new Array(byteCharacters.length);
        for (let i = 0; i < byteCharacters.length; i++) {
            byteNumbers[i] = byteCharacters.charCodeAt(i);
        }
        const byteArray = new Uint8Array(byteNumbers);
        const blob = new Blob([byteArray], { type: 'image/png' });

        const file = new File([blob], `edited-${Date.now()}.png`, { type: 'image/png' });
        selectedFile = file;

        // Update preview to show the edited image
        previewImage.src = base64Data;
        dropzone.style.display = 'none';
        previewContainer.style.display = 'block';

        // Clear prompt for new instruction
        promptInput.value = '';
        promptInput.focus();

        // Hide result panel and scroll to top
        resultPanel.style.display = 'none';
        editedImageData = null;
        window.scrollTo({ top: 0, behavior: 'smooth' });

        updateSubmitButton();
    } catch (error) {
        console.error('Error converting image:', error);
        showError('Failed to load edited image for re-editing');
    }
}

// UI Helpers
function setLoading(loading) {
    const btnText = submitBtn.querySelector('.btn-text');
    const btnLoading = submitBtn.querySelector('.btn-loading');

    if (loading) {
        btnText.style.display = 'none';
        btnLoading.style.display = 'flex';
        submitBtn.disabled = true;
    } else {
        btnText.style.display = 'inline';
        btnLoading.style.display = 'none';
        updateSubmitButton();
    }
}

function showStatus(message, type = 'info') {
    statusMessage.textContent = message;
    statusMessage.className = `status-message ${type}`;
    statusMessage.style.display = 'block';
}

function hideStatus() {
    statusMessage.style.display = 'none';
}

function showError(message) {
    errorMessage.textContent = message;
    errorModal.style.display = 'flex';
}

// Lightbox functionality
function setupLightbox() {
    const lightbox = document.getElementById('lightbox');
    const lightboxImage = document.getElementById('lightboxImage');
    const lightboxClose = document.getElementById('lightboxClose');

    // Click on result images to open lightbox
    document.querySelectorAll('.result-image-container img').forEach(img => {
        img.addEventListener('click', () => {
            lightboxImage.src = img.src;
            lightbox.style.display = 'flex';
        });
    });

    // Also allow clicking the preview image
    const previewImg = document.getElementById('previewImage');
    if (previewImg) {
        previewImg.style.cursor = 'zoom-in';
        previewImg.addEventListener('click', () => {
            if (previewImg.src) {
                lightboxImage.src = previewImg.src;
                lightbox.style.display = 'flex';
            }
        });
    }

    // Close lightbox on X button
    lightboxClose.addEventListener('click', () => {
        lightbox.style.display = 'none';
    });

    // Close lightbox on background click
    lightbox.addEventListener('click', (e) => {
        if (e.target === lightbox) {
            lightbox.style.display = 'none';
        }
    });

    // Close lightbox on Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && lightbox.style.display === 'flex') {
            lightbox.style.display = 'none';
        }
    });
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    init();
    setupLightbox();
});
