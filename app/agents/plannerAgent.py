# app/agents/plannerAgent.py
import logging
from google.adk.agents import LlmAgent
from google.adk.models.google_llm import Gemini
from google.adk.tools import AgentTool
from google.genai import types
import os

from ..prompts.prompts import plannerPrompt
from ..agents.flightAgent import root_agent as flightAgent
from ..agents.hotelAgent import root_agent as hotelAgent
from ..agents.attractionAgent import root_agent as attractionAgent
from ..agents.exportAgent import root_agent as exportAgent

logger = logging.getLogger("plannerAgent")
logger.setLevel(logging.INFO)

retry_config = types.HttpRetryOptions(
    attempts=4, exp_base=5, initial_delay=1,
    http_status_codes=[429, 500, 503, 504]
)

# Planner uses sub-agents as true AgentTool instances
planner_agent = LlmAgent(
    name="plannerAgent",
    model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
    instruction=plannerPrompt,
    tools=[
        AgentTool(flightAgent),
        AgentTool(hotelAgent),
        AgentTool(attractionAgent),
        AgentTool(exportAgent)
    ],
)

root_agent = planner_agent
