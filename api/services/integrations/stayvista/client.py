"""StayVista delivery client for post-call data delivery.

Provides the deliver() function that sends snapshot data to external systems.
Mirrors paygent/client.py exactly.
"""

from __future__ import annotations

import httpx
from typing import Any, Dict, Optional

from loguru import logger


class StayVistaCallSnapshot:
    """Typed snapshot of call data for delivery."""
    
    def __init__(
        self,
        session_id: str,
        agent_id: str,
        customer_id: str,
        is_realtime: bool,
        stt_provider: str,
        stt_model: str,
        stt_audio_seconds: float,
        llm_provider: str,
        llm_model: str,
        llm_prompt_tokens: int,
        llm_completion_tokens: int,
        llm_cached_tokens: int,
        tts_provider: str,
        tts_model: str,
        tts_characters: int,
        call_disposition: str,
        total_duration_seconds: int,
    ):
        self.session_id = session_id
        self.agent_id = agent_id
        self.customer_id = customer_id
        self.is_realtime = is_realtime
        self.stt_provider = stt_provider
        self.stt_model = stt_model
        self.stt_audio_seconds = stt_audio_seconds
        self.llm_provider = llm_provider
        self.llm_model = llm_model
        self.llm_prompt_tokens = llm_prompt_tokens
        self.llm_completion_tokens = llm_completion_tokens
        self.llm_cached_tokens = llm_cached_tokens
        self.tts_provider = tts_provider
        self.tts_model = tts_model
        self.tts_characters = tts_characters
        self.call_disposition = call_disposition
        self.total_duration_seconds = total_duration_seconds


class StayVistaDeliveryConfig:
    """Configuration for delivering snapshot data."""
    
    def __init__(
        self,
        api_key: str,
        base_url: str,
        agent_id: str,
        customer_id: str,
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.agent_id = agent_id
        self.customer_id = customer_id


async def deliver(config: StayVistaDeliveryConfig, snapshot: StayVistaCallSnapshot) -> Dict[str, Any]:
    """Deliver the call snapshot to the StayVista backend API.
    
    Sends the call data to the /api/create-booking or /api/log-complaint
    endpoints depending on the call disposition.
    
    Args:
        config: Delivery configuration with API key and base URL
        snapshot: The call snapshot data
        
    Returns:
        Dict with delivery result status
    """
    async with httpx.AsyncClient() as client:
        try:
            # Prepare the payload based on call disposition
            payload = {
                "session_id": snapshot.session_id,
                "agent_id": snapshot.agent_id,
                "customer_id": snapshot.customer_id,
                "disposition": snapshot.call_disposition,
                "duration_seconds": snapshot.total_duration_seconds,
                "tts_characters": snapshot.tts_characters,
                "llm_prompt_tokens": snapshot.llm_prompt_tokens,
                "llm_completion_tokens": snapshot.llm_completion_tokens,
                "stt_audio_seconds": snapshot.stt_audio_seconds,
                "timestamp": datetime.now().isoformat(),
            }
            
            # Choose endpoint based on disposition
            if snapshot.call_disposition == "completed":
                endpoint = f"{config.base_url}/api/create-booking"
            elif snapshot.call_disposition == "cancelled":
                endpoint = f"{config.base_url}/api/cancel-booking"
            else:
                endpoint = f"{config.base_url}/api/log-complaint"
            
            response = await client.post(
                endpoint,
                json=payload,
                headers={
                    "Authorization": f"Bearer {config.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
            
            response.raise_for_status()
            
            result = response.json()
            logger.info(
                "[stayvista] Delivery successful: {} nodes, disposition={}",
                snapshot.session_id,
                snapshot.call_disposition,
            )
            
            return {
                "success": True,
                "status_code": response.status_code,
                "response": result,
                "endpoint": endpoint,
            }
            
        except httpx.HTTPStatusError as e:
            logger.error(
                "[stayvista] HTTP error during delivery: {} - {}",
                e.response.status_code,
                e.response.text,
            )
            return {
                "success": False,
                "status_code": e.response.status_code,
                "error": e.response.text,
            }
        except Exception as e:
            logger.error("[stayvista] Delivery failed: {}", e)
            return {
                "success": False,
                "error": str(e),
            }
