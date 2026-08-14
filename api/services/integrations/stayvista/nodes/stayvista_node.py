"""StayVista voice inbound agent node.

Pydantic model + NodeSpec for the StayVista integration workflow node.
Follows the exact Paygent integration pattern.
"""

from __future__ import annotations

from pydantic import model_validator

from api.services.integrations.base import IntegrationNodeRegistration
from api.services.workflow.node_data import BaseNodeData
from api.services.workflow.node_specs._base import (
    GraphConstraints,
    NodeCategory,
    NodeExample,
    PropertyType,
)
from api.services.workflow.node_specs.model_spec import (
    build_spec,
    node_spec,
    spec_field,
)


@node_spec(
    name="stayvista",
    display_name="StayVista Voice Agent",
    description="Voice inbound agent for StayVista villa bookings — handles villa search, pricing, booking, check-in, and complaints.",
    llm_hint=(
        "StayVista is a voice inbound agent for villa bookings. "
        "It does not participate in the conversation graph and should not be connected to other nodes. "
        "Use the workflow nodes to query villas, get pricing, create bookings, save check-in data, and send confirmations."
    ),
    docs_url="https://converso.work/docs/stayvista",
    category=NodeCategory.integration,
    icon="Hotel",
    examples=[
        NodeExample(
            name="stayvista_booking",
            data={
                "name": "StayVista Booking",
                "stayvista_enabled": True,
                "stayvista_base_url": "http://localhost:8901",
                "stayvista_api_key": "sk-live-xxxxxxxxxxxxxxxx",
                "stayvista_tts_voice": "en-IN-Neerja",
                "stayvista_crm_enabled": True,
                "stayvista_indicator": "villa-booking",
            },
        )
    ],
    graph_constraints=GraphConstraints(
        min_incoming=0, max_incoming=0, min_outgoing=0, max_outgoing=0, max_instances=1
    ),
    property_order=(
        "name",
        "stayvista_enabled",
        "stayvista_base_url",
        "stayvista_api_key",
        "stayvista_tts_voice",
        "stayvista_crm_enabled",
        "stayvista_indicator",
    ),
    field_overrides={
        "name": {
            "spec_default": "StayVista",
            "description": "Short identifier for this StayVista configuration.",
        },
        "stayvista_enabled": {
            "display_name": "Enabled",
            "description": "When false, StayVista skips all booking tracking for this call.",
        },
        "stayvista_base_url": {
            "display_name": "Base URL",
            "description": "StayVista backend API URL (e.g. http://localhost:8901)",
        },
        "stayvista_api_key": {
            "display_name": "API Key",
            "description": "API key for authenticating with the StayVista backend",
            "required": True,
        },
        "stayvista_tts_voice": {
            "display_name": "TTS Voice",
            "description": "Voice ID for text-to-speech responses",
            "spec_default": "en-IN-Neerja",
        },
        "stayvista_crm_enabled": {
            "display_name": "CRM Enabled",
            "description": "When true, bookings and complaints are saved to CRM database",
        },
        "stayvista_indicator": {
            "display_name": "Indicator",
            "description": "The billing event name sent at the end of the call (e.g. villa-booking)",
            "spec_default": "villa-booking",
        },
    },
)
class StayVistaNodeData(BaseNodeData):
    """Pydantic model for StayVista integration node data."""

    stayvista_enabled: bool = spec_field(
        default=True,
        ui_type=PropertyType.boolean,
        display_name="Enabled",
        description="When false, StayVista skips all booking tracking for this call.",
    )
    stayvista_base_url: str | None = spec_field(
        default="http://localhost:8901",
        ui_type=PropertyType.string,
        display_name="Base URL",
        description="StayVista backend API URL (e.g. http://localhost:8901)",
    )
    stayvista_api_key: str | None = spec_field(
        default=None,
        ui_type=PropertyType.string,
        display_name="API Key",
        description="API key for authenticating with the StayVista backend",
    )
    stayvista_tts_voice: str | None = spec_field(
        default="en-IN-Neerja",
        ui_type=PropertyType.string,
        display_name="TTS Voice",
        description="Voice ID for text-to-speech responses",
    )
    stayvista_crm_enabled: bool = spec_field(
        default=True,
        ui_type=PropertyType.boolean,
        display_name="CRM Enabled",
        description="When true, bookings and complaints are saved to CRM database",
    )
    stayvista_indicator: str = spec_field(
        default="villa-booking",
        ui_type=PropertyType.string,
        display_name="Indicator",
        description="The billing event name sent at the end of the call (e.g. villa-booking)",
    )

    @model_validator(mode="after")
    def _validate_enabled_config(self) -> "StayVistaNodeData":
        """Validate that required fields are present when integration is enabled."""
        if not self.stayvista_enabled:
            return self

        missing: list[str] = []
        if not self.stayvista_base_url or not self.stayvista_base_url.strip():
            missing.append("stayvista_base_url")
        if not self.stayvista_api_key or not self.stayvista_api_key.strip():
            missing.append("stayvista_api_key")

        if missing:
            fields = ", ".join(missing)
            raise ValueError(
                f"StayVista node is enabled but missing required fields: {fields}"
            )

        return self


SPEC = build_spec(StayVistaNodeData)

NODE = IntegrationNodeRegistration(
    type_name="stayvista",
    data_model=StayVistaNodeData,
    node_spec=SPEC,
    sensitive_fields=("stayvista_api_key",),
)
