from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import httpx
import asyncio
import io
from PIL import Image

from runpod_client import RunPodClient, encode_image_to_base64
from config import RUNPOD_API_KEY, RUNPOD_ENDPOINT_ID

MAX_POLL_TIME = 180  # Maximum time to wait for job completion (seconds)
POLL_INTERVAL = 2    # Time between status checks (seconds)

app = FastAPI(
    title="Qwen Image Edit API",
    description="API for editing images using Qwen-Image-Edit-2509 model via RunPod",
    version="1.0.0"
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize RunPod client
client = RunPodClient()


class EditRequest(BaseModel):
    prompt: str
    image_url: Optional[str] = None


class AsyncEditResponse(BaseModel):
    job_id: str
    status: str


class JobStatusResponse(BaseModel):
    id: str
    status: str
    output: Optional[dict] = None
    error: Optional[str] = None


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Qwen Image Edit API",
        "version": "1.0.0",
        "endpoints": {
            "edit": "POST /api/edit - Edit image with file upload",
            "edit_url": "POST /api/edit-url - Edit image from URL",
            "edit_async": "POST /api/edit-async - Start async edit job",
            "status": "GET /api/status/{job_id} - Check job status",
            "health": "GET /api/health - Check API and RunPod health"
        }
    }


@app.post("/api/edit")
async def edit_image(
    prompt: str = Form(...),
    file: UploadFile = File(...)
):
    """
    Edit an uploaded image using a text prompt.

    - **prompt**: The edit instruction (e.g., "Turn this cat into a dog")
    - **file**: The image file to edit (PNG, JPG, etc.)

    Returns the edited image as base64 or URL.
    """
    if not RUNPOD_API_KEY or not RUNPOD_ENDPOINT_ID:
        raise HTTPException(
            status_code=500,
            detail="RunPod API key or endpoint ID not configured"
        )

    # Read and encode the uploaded image
    image_bytes = await file.read()
    image_base64 = encode_image_to_base64(image_bytes)

    # Get original image dimensions to preserve aspect ratio
    try:
        img = Image.open(io.BytesIO(image_bytes))
        width, height = img.size
    except Exception:
        width, height = 1024, 1024  # Fallback to default

    try:
        result = await client.run_sync(prompt=prompt, image_base64=image_base64, width=width, height=height)

        # If job is queued or in progress, poll for completion
        status = result.get("status", "")
        job_id = result.get("id", "")

        if status in ["IN_QUEUE", "IN_PROGRESS"] and job_id:
            elapsed = 0
            while elapsed < MAX_POLL_TIME:
                await asyncio.sleep(POLL_INTERVAL)
                elapsed += POLL_INTERVAL

                result = await client.get_status(job_id)
                status = result.get("status", "")

                if status == "COMPLETED":
                    break
                elif status == "FAILED":
                    error_msg = result.get("error", "Job failed")
                    raise HTTPException(status_code=500, detail=error_msg)

            if status not in ["COMPLETED"]:
                raise HTTPException(
                    status_code=504,
                    detail=f"Job timed out after {MAX_POLL_TIME}s. Status: {status}"
                )

        return JSONResponse(content=result)
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Request timed out. The model may be cold starting. Please try again."
        )
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Please wait and try again."
            )
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"RunPod API error: {e.response.text}"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/edit-url")
async def edit_image_from_url(request: EditRequest):
    """
    Edit an image from a URL using a text prompt.

    - **prompt**: The edit instruction
    - **image_url**: URL to the source image (must be publicly accessible)

    Returns the edited image as base64 or URL.
    """
    if not request.image_url:
        raise HTTPException(status_code=400, detail="image_url is required")

    if not RUNPOD_API_KEY or not RUNPOD_ENDPOINT_ID:
        raise HTTPException(
            status_code=500,
            detail="RunPod API key or endpoint ID not configured"
        )

    try:
        result = await client.run_sync(
            prompt=request.prompt,
            image_url=request.image_url
        )
        return JSONResponse(content=result)
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Request timed out. The model may be cold starting. Please try again."
        )
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Please wait and try again."
            )
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"RunPod API error: {e.response.text}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/edit-async", response_model=AsyncEditResponse)
async def edit_image_async(
    prompt: str = Form(...),
    file: UploadFile = File(...)
):
    """
    Start an async image edit job.

    Returns a job_id that can be used to poll for status.
    """
    if not RUNPOD_API_KEY or not RUNPOD_ENDPOINT_ID:
        raise HTTPException(
            status_code=500,
            detail="RunPod API key or endpoint ID not configured"
        )

    image_bytes = await file.read()
    image_base64 = encode_image_to_base64(image_bytes)

    try:
        result = await client.run_async(prompt=prompt, image_base64=image_base64)
        return AsyncEditResponse(
            job_id=result.get("id", ""),
            status=result.get("status", "UNKNOWN")
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """
    Get the status of an async job.

    - **job_id**: The job ID from edit-async

    Returns job status and result if completed.
    """
    try:
        result = await client.get_status(job_id)
        return JobStatusResponse(
            id=result.get("id", job_id),
            status=result.get("status", "UNKNOWN"),
            output=result.get("output"),
            error=result.get("error")
        )
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Error fetching job status: {e.response.text}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
async def health_check():
    """
    Check the health of the API and RunPod endpoint.

    Returns health status of both the backend and RunPod.
    """
    health_status = {
        "backend": "healthy",
        "runpod": "unknown",
        "endpoint_id": RUNPOD_ENDPOINT_ID,
        "api_key_configured": bool(RUNPOD_API_KEY)
    }

    if not RUNPOD_API_KEY or not RUNPOD_ENDPOINT_ID:
        health_status["backend"] = "misconfigured"
        return JSONResponse(content=health_status, status_code=503)

    try:
        runpod_health = await client.health_check()
        health_status["runpod"] = "healthy"
        health_status["runpod_details"] = runpod_health
    except Exception as e:
        health_status["runpod"] = "unhealthy"
        health_status["runpod_error"] = str(e)

    return health_status


@app.post("/api/cancel/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a running or queued job."""
    try:
        result = await client.cancel_job(job_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
