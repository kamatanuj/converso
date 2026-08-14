"""StayVista knowledge base fetcher.

Fetches www.stayvista.com and extracts villa property details
for use as the agent's knowledge base.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urlparse

import httpx
from loguru import logger

from api.services.knowledge_base.url_fetch import fetch_url_content, _TextExtractor, _generate_filename


STAYVISTA_URL = "https://www.stayvista.com"
MAX_VILLA_PAGES = 50  # Limit number of villa pages to fetch


class _StayVistaPageExtractor(_TextExtractor):
    """Extractor specialized for stay villa property pages."""
    
    # Additional block tags specific to property listings
    _BLOCK_TAGS = frozenset({
        "p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
        "section", "article", "main", "td", "th", "blockquote", "pre", "hr",
        "ul", "ol", "table", "tbody", "thead", "dl", "dt", "dd",
        "span", "a", "img", "time", "div", "detail", "summary",
    })
    
    # Property-specific keywords we want to capture
    _PROPERTY_KEYWORDS = {
        "bedrooms", "bathrooms", "pool", "wifi", "ac", "chef", "parking",
        "pet", "beach", "view", "bedroom", "bathroom", "kitchen", "garden",
        "caretaker", "price", "rating", "review", "destination",
        "location", "property_type", "max_guests", "available"
    }


class _StayVistaKeywordExtractor(_TextExtractor):
    """Extract property-related content from stay villa pages."""
    
    def __init__(self):
        super().__init__()
        self._found_keywords: dict[str, list[str]] = {kw: [] for kw in self._PROPERTY_KEYWORDS}
        self._all_text: list[str] = []
    
    def handle_data(self, data: str):
        super().handle_data(data)
        text = data.strip()
        if text:
            self._all_text.append(text.lower())
            # Check for property keywords
            for kw in self._PROPERTY_KEYWORDS:
                if kw in text.lower():
                    # Avoid duplicates
                    if text not in self._found_keywords[kw]:
                        self._found_keywords[kw].append(text)
    
    def get_keywords(self) -> dict[str, list[str]]:
        return self._found_keywords
    
    def get_all_text(self) -> list[str]:
        return self._all_text


async def fetch_stayvista_kb() -> dict[str, str]:
    """Fetch stayvista.com villa knowledge base data.
    
    Returns:
        Dict mapping villa IDs/filenames to extracted text content.
    """
    results: dict[str, str] = {}
    
    try:
        # First fetch the main site
        text, filename, content_type = await fetch_url_content(STAYVISTA_URL)
        results[filename] = text
        logger.info(f"Fetched main stayvista page: {len(text)} chars")
        
        # In a full implementation, we would also fetch individual villa pages
        # For now, the main page provides the overview structure
        # The actual villa data is already in the Converso CRM (villa_data.py)
        
    except Exception as e:
        logger.error(f"Error fetching stayvista KB: {e}")
    
    return results


async def fetch_villa_details_via_api(villa_id: str) -> dict | None:
    """Fetch villa details from the Converso StayVista backend API.
    
    This converses with the local StayVista server running on port 8901
    to get detailed villa information.
    
    Args:
        villa_id: The villa ID to look up
        
    Returns:
        Villa details dict or None if not found
    """
    try:
        import httpx
        async with httpx.AsyncClient() as client:
            # Try the local stayvista API
            response = await client.get(
                f"http://localhost:8901/api/villa-details",
                json={"villa_id": villa_id},
                timeout=10.0
            )
            if response.status_code == 200:
                return response.json()
    except Exception as e:
        logger.warning(f"Could not fetch villa details for {villa_id}: {e}")
    
    # Fall back to CRM database
    from api.services import crm_db
    # Note: CRM has its own villa_data module
    return None


def extract_villa_info_from_text(text: str) -> dict | None:
    """Extract villa information from fetched text content.
    
    Looks for villa ID, name, price, location, and key details
    in the extracted text.
    
    Args:
        text: The extracted text from a villa page
        
    Returns:
        Dict with villa info or None
    """
    if not text or len(text) < 100:
        return None
    
    # Look for villa ID patterns
    villa_id_match = re.search(r'Villa[_\s-](\w+)|id["\s:]*"?(\w+)"?', text, re.I)
    villa_id = villa_id_match.group(1) or villa_id_match.group(2) if villa_id_match else None
    
    # Look for price
    price_match = re.search(r'Rs?\.?\s*([0-9,]+)', text)
    price = price_match.group(1) if price_match else None
    
    # Look for location
    location_match = re.search(r'([A-Za-z\s]+(?:Goa|Kerala|Rajasthan|Bangalore|Mumbai|Delhi))', text, re.I)
    location = location_match.group(1).strip() if location_match else None
    
    if not villa_id:
        return None
    
    return {
        "villa_id": villa_id,
        "raw_text": text[:2000] if text else "",
        "price": price,
        "location": location,
    }
