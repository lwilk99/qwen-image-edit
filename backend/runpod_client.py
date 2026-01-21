import httpx
from typing import Optional
import base64
from config import RUNPOD_API_KEY, RUNPOD_BASE_URL, SYNC_TIMEOUT, ASYNC_TIMEOUT


class RunPodClient:
    """Async client for RunPod Qwen Image Edit serverless endpoint."""

    def __init__(self):
        self.base_url = RUNPOD_BASE_URL
        self.headers = {
            "Authorization": f"Bearer {RUNPOD_API_KEY}",
            "Content-Type": "application/json"
        }

    async def run_sync(self, prompt: str, image_url: Optional[str] = None,
                       image_base64: Optional[str] = None,
                       seed: int = 42, width: int = 1024, height: int = 1024) -> dict:
        """
        Run a synchronous job - waits for completion and returns result.

        Args:
            prompt: The edit instruction for the image
            image_url: URL to the source image (publicly accessible)
            image_base64: Base64-encoded image data (alternative to URL)
            seed: Random seed for deterministic output
            width: Output image width in pixels
            height: Output image height in pixels

        Returns:
            dict with job result including edited image
        """
        payload = self._build_payload(prompt, image_url, image_base64, seed, width, height)

        async with httpx.AsyncClient(timeout=SYNC_TIMEOUT) as client:
            response = await client.post(
                f"{self.base_url}/runsync",
                headers=self.headers,
                json=payload
            )
            response.raise_for_status()
            return response.json()

    async def run_async(self, prompt: str, image_url: Optional[str] = None,
                        image_base64: Optional[str] = None,
                        seed: int = 42, width: int = 1024, height: int = 1024) -> dict:
        """
        Start an async job - returns immediately with job_id.

        Args:
            prompt: The edit instruction for the image
            image_url: URL to the source image (publicly accessible)
            image_base64: Base64-encoded image data (alternative to URL)
            seed: Random seed for deterministic output
            width: Output image width in pixels
            height: Output image height in pixels

        Returns:
            dict with job_id for status polling
        """
        payload = self._build_payload(prompt, image_url, image_base64, seed, width, height)

        async with httpx.AsyncClient(timeout=ASYNC_TIMEOUT) as client:
            response = await client.post(
                f"{self.base_url}/run",
                headers=self.headers,
                json=payload
            )
            response.raise_for_status()
            return response.json()

    async def get_status(self, job_id: str) -> dict:
        """
        Get the status of an async job.

        Args:
            job_id: The job ID returned from run_async

        Returns:
            dict with job status and result if completed
        """
        async with httpx.AsyncClient(timeout=ASYNC_TIMEOUT) as client:
            response = await client.get(
                f"{self.base_url}/status/{job_id}",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()

    async def health_check(self) -> dict:
        """
        Check the health status of the endpoint.

        Returns:
            dict with endpoint health information
        """
        async with httpx.AsyncClient(timeout=ASYNC_TIMEOUT) as client:
            response = await client.get(
                f"{self.base_url}/health",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()

    async def cancel_job(self, job_id: str) -> dict:
        """
        Cancel a running or queued job.

        Args:
            job_id: The job ID to cancel

        Returns:
            dict with cancellation status
        """
        async with httpx.AsyncClient(timeout=ASYNC_TIMEOUT) as client:
            response = await client.post(
                f"{self.base_url}/cancel/{job_id}",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()

    def _build_payload(self, prompt: str, image_url: Optional[str] = None,
                       image_base64: Optional[str] = None,
                       seed: int = 42, width: int = 1024, height: int = 1024) -> dict:
        """Build the request payload for the Qwen Image Edit model."""
        if not image_url and not image_base64:
            raise ValueError("Either image_url or image_base64 must be provided")

        input_data = {
            "prompt": prompt,
            "seed": seed,
            "width": width,
            "height": height
        }

        if image_url:
            input_data["image_url"] = image_url
        elif image_base64:
            # Strip data URL prefix if present - endpoint expects raw base64
            if image_base64.startswith("data:"):
                image_base64 = image_base64.split(",", 1)[1]
            input_data["image_base64"] = image_base64

        return {"input": input_data}


def encode_image_to_base64(image_bytes: bytes) -> str:
    """Convert image bytes to base64 string."""
    return base64.b64encode(image_bytes).decode("utf-8")
