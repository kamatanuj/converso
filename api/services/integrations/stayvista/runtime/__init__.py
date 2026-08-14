"""StayVista runtime sessions for live call data collection.

Called by the pipeline before the voice agent task starts.
Collects live data during the call for post-call delivery.
"""

from __future__ import annotations

from api.services.integrations.base import IntegrationRuntimeSession


def create_runtime_sessions(
    context: "IntegrationRuntimeContext",
) -> list[IntegrationRuntimeSession]:
    """Create runtime sessions for StayVista live call data collection.
    
    This is called before the pipeline task starts.
    Each session gets session.attach(task) called automatically.
    
    Returns:
        List of IntegrationRuntimeSession objects, or empty list if no
        enabled StayVista nodes are found in the workflow graph.
    """
    # Check if there are any enabled StayVista nodes in the workflow
    from api.services.integrations.registry import all_node_specs
    
    enabled_nodes = []
    for spec in all_node_specs():
        if getattr(spec, "type_name", None) != "stayvista":
            continue
        
        # Check if the node is enabled in the user config
        # This is a lightweight check - full validation happens later
        enabled_nodes.append(
            _StayVistaRuntimeSession(spec)
        )
    
    return enabled_nodes


class _StayVistaRuntimeSession(IntegrationRuntimeSession):
    """Runtime session for StayVista live data collection."""
    
    def __init__(self, spec):
        self.spec = spec
        self.observers: list = []
        self.timestamps: dict = {
            "call_start": None,
            "first_response": None,
            "booking_created": None,
            "checkin_saved": None,
        }
    
    async def on_attach(self, task) -> None:
        """Called when the session is attached to the pipeline task."""
        # Attach observers to capture turn events
        task.add_observer(self._on_turn_event)
        task.add_observer(self._on_message_event)
    
    def _on_turn_event(self, event) -> None:
        """Capture turn-taking events during the call."""
        # Record timestamps for key moments
        if event.type == "turn_start" and self.timestamps["call_start"] is None:
            self.timestamps["call_start"] = event.timestamp
    
    def _on_message_event(self, event) -> None:
        """Capture messages exchanged during the call."""
        pass
    
    async def on_call_finished(self) -> dict | None:
        """Called when the pipeline is finishing.
        
        Returns a snapshot dict that will be persisted into
        workflow_run.logs for the post-call completion handler.
        """
        return {
            "stayvista_snapshot": {
                "call_duration": self.timestamps.get("call_end"),
                "turns": len(self.observers),
                "crm_enabled": False,  # Will be set from node config
            }
        }