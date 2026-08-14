"""StayVista knowledge base package.

Self-registers on import via kb_fetch. Auto-discovered by
api/services/knowledge_base/loader.py (scans all submodules of
api.services.knowledge_base except base, loader, and registry).

Provides:
- fetch_stayvista_kb() - Fetch and extract stayvista.com villa data
- StayVistaKBData - Pydantic model for extracted villa information
- Integration with Converso CRM and workflow system
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from api.services.knowledge_base.url_fetch import fetch_url_content
from api.services.knowledge_base.base import KBRegistry, KBNodeData

logger = logging.getLogger(__name__)


class StayVistaKBData(KBNodeData):
    """Pydantic model for StayVista knowledge base data."""
    
    villa_id: str = ""
    villa_name: str = ""
    destination: str = ""
    location: str = ""
    price_per_night: int = 0
    bedrooms: int = 0
    max_guests: int = 0
    bathrooms: int = 0
    property_type: str = ""
    amenities: List[str] = None
    description: str = ""
    rating: float = 0.0
    image: str = ""
    available: bool = True
    review_count: int = 0
    reviews: List[str] = None
    
    model_config = {
        "validate_assignment": True,
        "extra": "ignore"
    }
    
    def get_summary(self) -> str:
        """Get a concise summary of the villa."""
        parts = [f"Villa: {self.villa_name}"]
        parts.append(f"Location: {self.location}, {self.destination}")
        parts.append(f"Price: Rs.{self.price_per_night:,}/night")
        parts.append(f"Bedrooms: {self.bedrooms}, Guests: {self.max_guests}")
        if self.rating > 0:
            parts.append(f"Rating: {self.rating}/5 ({self.review_count} reviews)")
        if self.amenities:
            parts.append(f"Amenities: {', '.join(self.amenities[:5])}")
        return " | ".join(parts)


async def fetch_stayvista_kb() -> Dict[str, str]:
    """Fetch stayvista.com and extract villa knowledge base data.
    
    Returns:
        Dict mapping villa IDs to extracted text content with villa details.
    """
    results: Dict[str, str] = {}
    
    try:
        # Fetch the main stayvista.com site
        text, filename, content_type = await fetch_url_content("https://www.stayvista.com")
        results[filename] = text
        logger.info(f"Fetched main stayvista page: {len(text)} chars")
        
        # Also try to fetch via the local Converso StayVista API
        # which has the villa data already loaded
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                # Get all villas from the local API
                villa_response = await client.get(
                    "http://localhost:8901/api/villas",
                    timeout=10.0
                )
                if villa_response.status_code == 200:
                    villas = villa_response.json().get("villas", [])
                    logger.info(f"Fetched {len(villas)} villas from local API")
                    
                    for villa in villas:
                        villa_id = villa.get("id", "")
                        if villa_id:
                            # Create a summary from the API data
                            villa_info = villa.get("raw_text", "")[:500] if villa.get("raw_text") else ""
                            if villa_info:
                                results[villa_id] = villa_info
                                logger.debug(f"Added villa {villa_id} to KB")
        except Exception as e:
            logger.warning(f"Could not fetch from local API: {e}")
        
        # If we have the CRM villa data, add those too
        try:
            from api.services import crm_db
            # CRM villa data is already loaded in the server
            # We can access it through the knowledge base integration
        except Exception as e:
            logger.debug(f"CRM access: {e}")
        
    except Exception as e:
        logger.error(f"Error fetching stayvista KB: {e}")
    
    logger.info(f"StayVista KB finished with {len(results)} entries")
    return results


def extract_villa_from_text(text: str) -> Optional[dict]:
    """Extract villa information from fetched text.
    
    Args:
        text: The extracted text content
        
    Returns:
        Dict with villa info or None if can't extract
    """
    if not text or len(text) < 50:
        return None
    
    # Try to extract using regex patterns
    info = {
        "villa_id": None,
        "villa_name": "",
        "price": None,
        "location": "",
        "destination": "",
    }
    
    # Look for villa ID
    id_match = re.search(r'["\']?id["\']?\s*:\s*["\']?(\w+)["\']?', text, re.I)
    if id_match:
        info["villa_id"] = id_match.group(1)
    
    # Look for name
    name_match = re.search(r'["\']?name["\']?\s*:\s*["\']?([^"\']+)["\']?', text, re.I)
    if name_match:
        info["villa_name"] = name_match.group(1).strip()[:100]
    
    # Look for price
    price_match = re.search(r'Rs?\.?\s*([0-9,]+)', text)
    if price_match:
        info["price"] = price_match.group(1)
    
    # Look for location/destination
    for kw in ["goa", "kerala", "rajasthan", "bangalore", "mumbai", "delhi"]:
        if kw in text.lower():
            info["destination"] = kw.title()
            break
    
    return info if info["villa_id"] else None


# Register this knowledge base source
KB_REGISTRY = KBRegistry()
KB_REGISTRY.register("stayvista", fetch_stayvista_kb, StayVistaKBData)

__all__ = ["fetch_stayvista_kb", "StayVistaKBData", "KB_REGISTRY", "extract_villa_from_text"]
