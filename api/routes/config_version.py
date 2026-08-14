from fastapi import APIRouter
from loguru import logger

from api.constants import (
    APP_VERSION,
    AUTH_PROVIDER,
    BACKEND_API_ENDPOINT,
    DEPLOYMENT_MODE,
    ENABLE_COTURN,
    ENABLE_SIGNUP,
    FORCE_TURN_RELAY,
    STACK_AUTH_PROJECT_ID,
    STACK_PUBLISHABLE_CLIENT_KEY,
)
from api.utils.common import get_backend_endpoints, is_local_or_private_url

router = APIRouter()  # No prefix — /api/v1 prefix added by app.py


@router.get("/config/version")
async def get_config_version():
    logger.debug("Config version endpoint called")
    backend_endpoint, _ = await get_backend_endpoints()
    tunnel_url = (
        backend_endpoint
        if is_local_or_private_url(BACKEND_API_ENDPOINT)
        and not is_local_or_private_url(backend_endpoint)
        else None
    )
    is_stack = AUTH_PROVIDER == "stack"
    return {
        "ui": APP_VERSION,  # UI version same as API version for simplicity
        "api": APP_VERSION,
        "deploymentMode": DEPLOYMENT_MODE,
        "authProvider": AUTH_PROVIDER,
        "turnEnabled": ENABLE_COTURN,
        "forceTurnRelay": FORCE_TURN_RELAY,
        "tunnelUrl": tunnel_url,
        "backendApiEndpoint": BACKEND_API_ENDPOINT,
        "backend": {
            "status": "reachable",
            "url": BACKEND_API_ENDPOINT,
            "message": None,
        },
    }