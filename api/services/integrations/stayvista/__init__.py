"""StayVista voice inbound agent integration package.

Self-registers on import via register_package. Auto-discovered by
api/services/integrations/loader.py (scans all submodules of
api.services.integrations except base, loader, and registry).

Provides workflow nodes for the StayVista voice AI agent:
- elevenlabs_connect - Connect to AI agent (native Converso LLM)
- search_villas - Query available villas
- get_pricing - Calculate pricing with GST/discounts
- create_booking - Create a booking
- save_checkin - Save guest check-in data
- complete_checkin - Finalize check-in
- log_complaint - Log guest complaints
- send_confirmation - Send booking confirmation email
"""

from __future__ import annotations

from api.services.integrations.base import IntegrationPackageSpec
from api.services.integrations.registry import register_package

from .nodes.stayvista_node import NODE, StayVistaNodeData
from .runtime import create_runtime_sessions
from .completion import run_completion

PACKAGE = register_package(
    IntegrationPackageSpec(
        name="stayvista",
        nodes=(NODE,),
        create_runtime_sessions=create_runtime_sessions,
        run_completion=run_completion,
    )
)

__all__ = ["PACKAGE"]
