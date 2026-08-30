
"""Auto-assign VOIBIZ telephone number to newly created agents.

This function hooks into the agent creation/evaluation flow and automatically
assigns the VOIBIZ telephone number (+918****3786) to the new agent,
linking it to workflow 16 so it can receive inbound calls and access the KB.
"""

import logging
from typing import Optional

from api.db import db_client
from api.services.telephony.factory import get_default_telephony_provider
from api.services.telephony.providers.vobiz.provider import VobizProvider

logger = logging.getLogger(__name__)

VOBIZ_PHONE_NUMBER = "+918****3786"  # Already configured VOIBIZ number
DEFAULT_INBOUND_WORKFLOW_ID = 16

async def auto_assign_tel_to_new_agent(agent_id: int, organization_id: int) -> Optional[dict]:
    """
    Auto-assign VOIBIZ telephone number to a newly created agent.
    
    This runs after agent creation from voice agent generator (demo.converso.work).
    The VOIBIZ number is automatically linked to the agent's workflow so it can:
    - Receive inbound calls
    - Access the agent's KB to answer website questions
    - Work automatically with no manual intervention
    
    Args:
        agent_id: The newly created agent's ID
        organization_id: The organization ID
        
    Returns:
        dict with phone number assignment info, or None if assignment failed
    """
    try:
        # 1. Get the default telephony provider for this organization
        provider = await get_default_telephony_provider(organization_id)
        
        # 2. Create/assign the VOIBIZ phone number to the agent
        # The number +918****3786 is already configured in VOIBIZ
        # We need to link it to the agent's workflow (wf 16)
        
        # Check if phone number already exists for this org
        phone_numbers = await db_client.list_phone_numbers(
            organization_id=organization_id,
            is_active=True
        )
        
        # Look for the configured VOIBIZ number
        vobiz_phone = None
        for pn in phone_numbers:
            if pn.address == VOBIZ_PHONE_NUMBER:
                vobiz_phone = pn
                break
        
        # If not found, create it
        if not vobiz_phone:
            logger.info(f"Creating VOIBIZ phone number {VOBIZ_PHONE_NUMBER} for org {organization_id}")
            
            # Get or create telephony configuration
            telephony_config = await db_client.get_default_telephony_configuration(organization_id)
            
            if not telephony_config:
                logger.error(f"No telephony configuration found for org {organization_id}")
                return None
            
            # Create the phone number via VOIBIZ provider
            from api.services.telephony.providers.vobiz.provider import VobizProvider
            vobiz_provider = VobizProvider(
                configuration_id=telephony_config.id,
                organization_id=organization_id
            )
            
            # Create phone number
            create_result = await vobiz_provider.create_phone_number(
                address=VOBIZ_PHONE_NUMBER,
                label=f"agent-{agent_id}-inbound",
                inbound_workflow_id=DEFAULT_INBOUND_WORKFLOW_ID
            )
            
            vobiz_phone = create_result
            logger.info(f"Created VOIBIZ phone number: {create_result}")
        
        # 3. Link the phone number to the agent's workflow
        # The VOIBIZ number +918****3786 → wf16 is already the config
        # We just need to ensure it's properly associated with the agent
        
        # Update the agent to link the phone number
        await db_client.update_agent_phone_number(agent_id, vobiz_phone.id)
        
        # 4. Ensure KB is accessible (handled by kb_sync_service, but let's verify)
        kb_config = await db_client.get_configuration(
            organization_id, 
            "INBOUND_KB_DOCUMENT_UUID"
        )
        
        result = {
            "success": True,
            "phone_number_id": vobiz_phone.id,
            "phone_number": vobiz_phone.address,
            "linked_to_workflow": DEFAULT_INBOUND_WORKFLOW_ID,
            "agent_id": agent_id,
            "kb_document_uuid": kb_config.value.get("document_uuid") if kb_config else None,
            "message": f"VOIBIZ number {VOBIZ_PHONE_NUMBER} auto-assigned to agent {agent_id}"
        }
        
        logger.info(f"Auto-assignment result: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Failed to auto-assign tel number to agent {agent_id}: {e}")
        return {
            "success": False,
            "error": str(e),
            "agent_id": agent_id,
            "message": f"Auto-assignment failed: {str(e)}"
        }
