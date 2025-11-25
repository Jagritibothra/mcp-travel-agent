# app/agents/flightAgent.py
import logging
import os
from typing import Optional, Dict, Any
import requests

from google.adk.agents import LlmAgent
from google.adk.models.google_llm import Gemini
from ..prompts.prompts import flightPrompt

logger = logging.getLogger("flightAgent")
logger.setLevel(logging.INFO)

# Config (env)
RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")
RAPIDAPI_HOST = os.getenv("RAPIDAPI_HOST", "booking-com15.p.rapidapi.com")
RAPIDAPI_CURRENCY = os.getenv("RAPIDAPI_CURRENCY", "INR")
MCP_SEARCH_FLIGHTS = os.getenv("MCP_HOST", "http://localhost:8600") + "/tool/searchFlights"
RAPIDAPI_FLIGHTS_BASE = f"https://{RAPIDAPI_HOST}/api/v1/flights/searchFlights"

def search_flights(
    source: str,
    destination: str,
    date: str,
    non_stop: bool = True,
    time_window: Optional[str] = None,
    preferred_airline: Optional[str] = None,
    limit: int = 5
) -> Dict[str, Any]:
    """
    Flat signature for ADK parsing. Try RapidAPI Booking.com flights first, fallback to MCP.
    Returns MCP-like JSON: {"status":"success"|"error","count":N,"results":[...]}
    """
    print("Calling search_flights...")
    try:
        # Build RapidAPI query parameters (the booking-com API expects airport IDs in many cases).
        params = {
            "fromId": source,
            "toId": destination,
            "stops": "none" if non_stop else "any",
            "pageNo": 1,
            "adults": 1,
            "children": "0,17",
            "sort": "PRICE",  # attempt cheapest-first on provider
            "cabinClass": "ECONOMY",
            "currency_code": RAPIDAPI_CURRENCY,
        }
        # optional filters
        if preferred_airline:
            params["airline"] = preferred_airline
        if time_window:
            params["timeWindow"] = time_window

        # Only call RapidAPI if key present
        if RAPIDAPI_KEY:
            headers = {
                "x-rapidapi-host": RAPIDAPI_HOST,
                "x-rapidapi-key": RAPIDAPI_KEY
            }
            r = requests.get(RAPIDAPI_FLIGHTS_BASE, params=params, headers=headers, timeout=10)
            if r.ok:
                data = r.json()
                # Provider response shape varies; normalize to a simple results list if possible
                # Attempt to adapt: if provider returns 'data' or 'results', map them; otherwise keep raw
                results = data.get("results") or data.get("data") or data
                # Normalize to list-of-dicts
                if isinstance(results, dict):
                    results = [results]
                if not isinstance(results, list):
                    results = []
                # Keep only top `limit` cheapest (provider already sorted by PRICE if supported)
                return {"status":"success", "count": len(results), "results": results[:limit]}
            # if RapidAPI call fails, fallback below
        # Fallback to local MCP endpoint
        payload = {
            "source": source,
            "destination": destination,
            "date": date,
            "nonStop": bool(non_stop),
            "timeWindow": time_window,
            "preferredAirline": preferred_airline,
            "limit": int(limit),
        }
        # strip None / empty
        payload = {k:v for k,v in payload.items() if v is not None and v != ""}
        r2 = requests.post(MCP_SEARCH_FLIGHTS, json=payload, timeout=8)
        r2.raise_for_status()
        return r2.json()
    except Exception as e:
        logger.exception("search_flights failed")
        return {"status":"error","message":str(e)}

# LLM Agent — expose function as a tool by including the function in tools list
flight_agent = LlmAgent(
    name="flightAgent",
    model=Gemini(model="gemini-2.5-flash-lite"),
    instruction=flightPrompt,
    tools=[search_flights],
)

root_agent = flight_agent
