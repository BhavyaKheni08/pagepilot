"""
Vision Service
==============
Provides image analysis capabilities using a local Ollama instance running Llama 3.2 Vision.
"""

import logging
import base64
import httpx
from typing import Optional
from app.config.settings import settings

logger = logging.getLogger(__name__)

class VisionProcessor:
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        # Ensure the user has pulled `llama3.2-vision`
        self.model = "llama3.2-vision" 

    async def analyze_image(self, image_source: str, is_local_path: bool = False) -> str:
        """
        Analyze an image and return a descriptive text.
        
        Args:
            image_source: URL or local path to the image.
            is_local_path: If True, treats image_source as a file path.
        
        Returns:
            A string description of the image, or an empty string if analysis fails.
        """
        try:
            # Skip SVGs as Ollama's vision models don't support them
            if image_source.lower().split('?')[0].endswith('.svg'):
                logger.info(f"Skipping vision analysis for SVG: {image_source}")
                return ""

            image_data = await self._get_image_bytes(image_source, is_local_path)
            if not image_data:
                return ""

            # Encode to base64
            b64_image = base64.b64encode(image_data).decode("utf-8")

            # Call Ollama API
            # https://github.com/ollama/ollama/blob/main/docs/api.md#generate-a-chat-completion
            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": "Describe this image in detail. Focus on text, diagrams, and key visual elements. Be concise but comprehensive.",
                        "images": [b64_image]
                    }
                ],
                "stream": False
            }

            async with httpx.AsyncClient(timeout=settings.VISION_TIMEOUT) as client:
                response = await client.post(f"{self.base_url}/api/chat", json=payload)
                if response.status_code == 404:
                    logger.error(f"Ollama model '{self.model}' not found. Please run 'ollama pull {self.model}'")
                    return ""
                response.raise_for_status()
                result = response.json()
                
            description = result.get("message", {}).get("content", "")
            return description.strip()

        except httpx.HTTPStatusError as e:
            logger.error(f"Ollama API error for {image_source}: {e.response.status_code} - {e.response.text}")
            return ""
        except Exception as e:
            logger.error(f"Vision analysis failed for {image_source}: {type(e).__name__}: {e}")
            return ""

    async def _get_image_bytes(self, source: str, is_local: bool) -> Optional[bytes]:
        """Fetch image bytes from URL or local file."""
        if is_local:
            try:
                with open(source, "rb") as f:
                    return f.read()
            except IOError as e:
                logger.error(f"Failed to read local image {source}: {e}")
                return None
        else:
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.get(source)
                    resp.raise_for_status()
                    return resp.content
            except Exception as e:
                logger.error(f"Failed to download image from {source}: {e}")
                return None
