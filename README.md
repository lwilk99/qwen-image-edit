# Qwen Image Edit

A web application for AI-powered image editing using text prompts. Built on top of the Qwen-Image-Edit-2509 model deployed as a RunPod serverless endpoint.

## Features

- **Text-Prompted Image Editing**: Describe how you want to edit your image in natural language
- **Preserve Image Dimensions**: Output images maintain the same aspect ratio as the input
- **Iterative Editing**: Click "Edit This Result" to continue refining your edits
- **Image Zoom/Lightbox**: Click any image to view it full-screen
- **Drag & Drop Upload**: Easy image upload via drag and drop or file browser
- **Quick Prompt Examples**: One-click example prompts to get started

## Project Structure

```
qwen-image-edit/
├── backend/
│   ├── main.py           # FastAPI application
│   ├── runpod_client.py  # RunPod API client
│   └── config.py         # Configuration loader
├── frontend/
│   ├── index.html        # Main HTML page
│   ├── app.js            # Frontend JavaScript
│   └── styles.css        # CSS styles
├── .env                  # Environment variables (API keys)
└── README.md             # This file
```

## Setup

### Prerequisites

- Python 3.8+
- A RunPod account with a deployed Qwen Image Edit endpoint
- Node.js (optional, for development)

### Installation

1. **Clone or download this project**

2. **Install Python dependencies**:
   ```bash
   cd backend
   pip install fastapi uvicorn httpx python-dotenv pillow
   ```

3. **Configure environment variables**:

   Edit the `.env` file in the project root:
   ```
   RUNPOD_API_KEY=your_runpod_api_key_here
   RUNPOD_ENDPOINT_ID=your_endpoint_id_here
   ```

4. **Start the backend server**:
   ```bash
   cd backend
   python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

5. **Start the frontend server**:
   ```bash
   cd frontend
   python -m http.server 3000
   ```

6. **Open the application**:

   Navigate to `http://localhost:3000` in your browser.

## Usage

### Basic Editing

1. **Upload an image**: Drag and drop an image onto the upload area, or click to browse
2. **Enter a prompt**: Describe how you want to edit the image (e.g., "Add a sunset in the background")
3. **Click "Edit Image"**: Wait for the AI to process your request (30-60 seconds on first request)
4. **View results**: The original and edited images are displayed side by side

### Iterative Editing

After receiving a result, you can continue editing:

1. Click **"Edit This Result"** to use the edited image as your new input
2. Enter a new prompt for the next edit
3. Repeat as many times as you like to refine the result

### Viewing Images

- Click on any image (preview, original, or edited) to open it in full-screen lightbox mode
- Press **Escape** or click the **X** button to close the lightbox
- Click outside the image to close

### Example Prompts

- "Turn this into a watercolor painting"
- "Add a sunset in the background"
- "Make it look like winter with snow"
- "Convert to anime style"
- "Add sunglasses to the person"
- "Change the background to a beach"

## API Reference

### Backend Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API information |
| `/api/edit` | POST | Edit image with file upload |
| `/api/edit-url` | POST | Edit image from URL |
| `/api/edit-async` | POST | Start async edit job |
| `/api/status/{job_id}` | GET | Check job status |
| `/api/health` | GET | Health check |
| `/api/cancel/{job_id}` | POST | Cancel a job |

### POST /api/edit

Upload an image and edit it with a text prompt.

**Request (multipart/form-data)**:
- `file`: Image file (PNG, JPG, etc.)
- `prompt`: Text description of the edit

**Response**:
```json
{
  "status": "COMPLETED",
  "output": {
    "image": "base64_encoded_image_data"
  }
}
```

## Configuration

### Environment Variables

| Variable | Description |
|----------|-------------|
| `RUNPOD_API_KEY` | Your RunPod API key |
| `RUNPOD_ENDPOINT_ID` | Your deployed endpoint ID |

### Timeouts

Edit `backend/config.py` to adjust timeouts:

```python
SYNC_TIMEOUT = 120  # Seconds to wait for sync requests
ASYNC_TIMEOUT = 10  # Seconds for async/status requests
```

### Polling Settings

Edit `backend/main.py` to adjust polling behavior:

```python
MAX_POLL_TIME = 180  # Maximum seconds to wait for job completion
POLL_INTERVAL = 2    # Seconds between status checks
```

## RunPod Template

This application uses the `wlsdml1114/qwen_image_edit` template (v0.4) from RunPod Hub.

**Input Parameters**:
- `prompt` (string, required): Text prompt for the edit
- `image_base64` (string, required): Base64-encoded input image
- `seed` (integer, required): Random seed for reproducibility
- `width` (integer, required): Output image width in pixels
- `height` (integer, required): Output image height in pixels

## Troubleshooting

### "Cannot connect to the server"
- Ensure the backend is running on port 8000
- Check that CORS is enabled (it is by default)

### "Job timed out"
- The RunPod workers may be cold starting
- Try again - subsequent requests are faster

### "No output image received"
- Check the browser console for detailed error messages
- Verify your RunPod endpoint is active and healthy

### Images are distorted
- Ensure the backend server has been restarted after recent changes
- The application should preserve original image dimensions

## Technology Stack

- **Backend**: FastAPI (Python)
- **Frontend**: Vanilla JavaScript, HTML5, CSS3
- **AI Model**: Qwen-Image-Edit-2509
- **Infrastructure**: RunPod Serverless
- **Image Processing**: Pillow (PIL)

## License

This project is provided as-is for educational and personal use.

## Credits

- **Qwen Image Edit Model**: Alibaba Qwen Team
- **RunPod Template**: wlsdml1114
- **Powered by**: [RunPod](https://runpod.io)
