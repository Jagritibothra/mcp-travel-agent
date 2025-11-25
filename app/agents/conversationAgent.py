# app/agents/conversationAgent.py
import re, logging
from typing import Optional, Dict, Any
from google.adk.agents import LlmAgent
from google.adk.models.google_llm import Gemini
from google.adk.tools import AgentTool
from ..prompts.prompts import conversationalPrompt
from ..agents.plannerAgent import root_agent as plannerAgent
from google.genai import types

logger = logging.getLogger("conversationAgent")
logger.setLevel(logging.INFO)

retry_config = types.HttpRetryOptions(attempts=3, exp_base=3, initial_delay=1)

# Expose planner agent as a tool to conversation agent
planner_tool = AgentTool(plannerAgent)

def extract_from_text(text: str) -> Dict[str, Any]:
    """
    Best-effort extraction from natural text. Returns dict with keys planner expects.
    - Should extract: userId (or name & email), source, destination, start_date, end_date,
      attraction_category, nightly_budget, total_budget, flight/hotel budget split if present.
    """
    res = {}
    # userId, email
    m_email = re.search(r"([A-Za-z0-9_.+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9-.]+)", text)
    if m_email: res["email"] = m_email.group(1)
    m_user = re.search(r"\b(U\d{3,}|user\s*id[:=]\s*\w+)\b", text, re.IGNORECASE)
    if m_user:
        res["userId"] = m_user.group(1)
    # dates
    m_dates = re.findall(r"(\d{4}-\d{2}-\d{2})", text)
    if len(m_dates) >= 2:
        res["start_date"], res["end_date"] = m_dates[0], m_dates[1]
    elif len(m_dates) == 1:
        res["start_date"] = m_dates[0]
    # cities / codes: try "from X to Y"
    m_cities = re.search(r"from\s+([\w.\- ]+?)\s+to\s+([\w.\- ]+?)(?:\s|,|$)", text, flags=re.IGNORECASE)
    if m_cities:
        res["source"] = m_cities.group(1).strip()
        res["destination"] = m_cities.group(2).strip()
    # budgets
    m_budget = re.search(r"budget\s*(?:under|<=|<)\s*₹?\s*([\d,]+)", text, flags=re.IGNORECASE)
    if m_budget:
        res["nightly_budget"] = int(m_budget.group(1).replace(",", ""))
    # attraction category
    m_cat = re.search(r"\b(nature|heritage|adventure|food|shopping)\b", text, re.IGNORECASE)
    if m_cat:
        res["attraction_category"] = m_cat.group(1).lower()

    # if user gave a name: "my name is"
    m_name = re.search(r"my name is\s+([A-Za-z ]+)", text, re.IGNORECASE)
    if m_name:
        res["name"] = m_name.group(1).strip()

    # try to detect source/destination codes like BOM.AIRPORT
    m_code = re.search(r"([A-Z]{3}\.AIRPORT)", text)
    if m_code:
        # If multiple codes present, first is source etc — best effort
        codes = re.findall(r"([A-Z]{3}\.AIRPORT)", text)
        if codes:
            res["source"] = codes[0]
            if len(codes) >= 2:
                res["destination"] = codes[1]

    return res

conversation_agent = LlmAgent(
    name="conversationAgent",
    model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
    instruction=conversationalPrompt,
    tools=[planner_tool],
)

root_agent = conversation_agent
print("✅ conversationAgent module loaded")