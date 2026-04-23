from google.adk.agents.llm_agent import Agent
from .sub_agents.log_extractor.log_agent import log_extraction_agent
from .sub_agents.rca_agent.rca_agent import rca_agent
from . import prompt

# root_agent = Agent(
#     model='gemini-2.5-flash',
#     name='root_agent',
#     description='A helpful orchestrator that delegates to sub-agents.',
#     instruction=prompt.ROOT_AGENT_INSTRUCTIONS,
#     sub_agents=[log_extraction_agent, rca_agent]
# )

from google.adk.agents.sequential_agent import SequentialAgent
from google.adk.agents.llm_agent import LlmAgent

root_agent = SequentialAgent(
    name="root_agent",
    sub_agents=[log_extraction_agent, rca_agent],
    description="Executes a sequence of log extraction, and root cause analyis.",
)
