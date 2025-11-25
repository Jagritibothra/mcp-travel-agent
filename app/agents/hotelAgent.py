# app/agents/hotelAgent.py
import logging
import os
from typing import Optional, Dict, Any
import requests

from google.adk.agents import LlmAgent
from google.adk.models.google_llm import Gemini
from ..prompts.prompts import hotelPrompt

logger = logging.getLogger("hotelAgent")
logger.setLevel(logging.INFO)

RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")
RAPIDAPI_HOST = os.getenv("RAPIDAPI_HOST", "booking-com15.p.rapidapi.com")
RAPIDAPI_CURRENCY = os.getenv("RAPIDAPI_CURRENCY", "INR")
MCP_SEARCH_HOTELS = os.getenv("MCP_HOST", "http://localhost:8600") + "/tool/searchHotels"
RAPIDAPI_HOTELS_BASE = f"https://{RAPIDAPI_HOST}/api/v1/hotels/searchHotels"

def search_hotels(
    city: str,
    max_price: Optional[float] = None,
    min_rating: Optional[float] = None,
    limit: int = 5
) -> Dict[str, Any]:
    """
    Flat parameters; try RapidAPI Booking.com hotels first, fallback to MCP.
    Returns MCP-like JSON: {"status":"success","count":N,"results":[...]}
    """
    print("Calling search_hotels...")
    try:
        params = {
            "search_type": "CITY",
            "page_number": 1,
            "room_qty": 1,
            "adults": 1,
            "children_age": "0,17",
            "currency_code": RAPIDAPI_CURRENCY,
            "languagecode": "en-us",
            "location": city
        }
        if max_price is not None:
            params["price_to"] = float(max_price)
        if min_rating is not None:
            params["min_review_score"] = float(min_rating)

        if RAPIDAPI_KEY:
            headers = {
                "x-rapidapi-host": RAPIDAPI_HOST,
                "x-rapidapi-key": RAPIDAPI_KEY
            }
            r = requests.get(RAPIDAPI_HOTELS_BASE, params=params, headers=headers, timeout=10)
            if r.ok:
                data = r.json()
                hits = data.get("results") or data.get("data") or data
                if isinstance(hits, dict):
                    hits = [hits]
                if not isinstance(hits, list):
                    hits = []
                # We prefer cheapest-first per your choice; attempt to sort
                try:
                    hits.sort(key=lambda h: float(h.get("price", h.get("pricePerNight", 1e9))))
                except Exception:
                    pass
                return {"status":"success","count":len(hits),"results":hits[:limit]}
        # Fallback to local MCP
        payload = {"city": city, "limit": int(limit)}
        if max_price is not None:
            payload["maxPrice"] = float(max_price)
        if min_rating is not None:
            payload["minRating"] = float(min_rating)
        r2 = requests.post(MCP_SEARCH_HOTELS, json=payload, timeout=8)
        r2.raise_for_status()
        return r2.json()
    except Exception as e:
        logger.exception("search_hotels failed")
        return {"status":"error","message":str(e)}

hotel_agent = LlmAgent(
    name="hotelAgent",
    model=Gemini(model="gemini-2.5-flash-lite"),
    instruction=hotelPrompt,
    tools=[search_hotels],
)

root_agent = hotel_agent
