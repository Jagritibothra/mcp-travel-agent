# app/agents/attractionAgent.py
# import logging
# from typing import Optional, Dict, Any
# import requests

# from google.adk.agents import LlmAgent
# from google.adk.models.google_llm import Gemini
# from ..prompts.prompts import attractionPrompt

# logger = logging.getLogger("attractionAgent")
# logger.setLevel(logging.INFO)

# MCP_SEARCH_ATTRACTIONS = "http://localhost:8600/tool/searchAttractions"

# def search_attractions(
#     city: str,
#     category: Optional[str] = None,
#     limit: int = 10
# ) -> Dict[str, Any]:
#     logger.info("Calling search_attractions (MCP)")
#     print("Calling search_attractions...")

#     try:
#         payload = {"city": (city or "").strip(), "category": category, "limit": int(limit)}
#         payload = {k: v for k, v in payload.items() if v is not None and v != ""}
#         r = requests.post(MCP_SEARCH_ATTRACTIONS, json=payload, timeout=8)
#         r.raise_for_status()
#         return r.json()
#     except Exception as e:
#         logger.exception("search_attractions failed")
#         return {"status": "error", "message": str(e)}

# attraction_agent = LlmAgent(
#     name="attractionAgent",
#     model=Gemini(model="gemini-2.5-flash-lite"),
#     instruction=attractionPrompt,
#     tools=[search_attractions],
# )

# root_agent = attraction_agent

# app/agents/attractionAgent.py
import logging
from typing import Dict, Any
from google.adk.agents import LlmAgent
from google.adk.models.google_llm import Gemini
from google.adk.tools import google_search
from ..prompts.prompts import attractionPrompt

logger = logging.getLogger("attractionAgent")
logger.setLevel(logging.INFO)
print("✅ attractionAgent module loaded")

# Expose built-in google_search tool to the attraction agent
attractionAgent = LlmAgent(
    name="attractionAgent",
    model=Gemini(model="gemini-2.5-flash-lite"),
    instruction=attractionPrompt,
    tools=[google_search],
)

root_agent = attractionAgent

