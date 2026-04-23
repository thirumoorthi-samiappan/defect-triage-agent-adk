from google.adk.agents.llm_agent import Agent
from . import prompt

# rca_agent = Agent(
#     model='gemini-2.5-flash',
#     name='rca_agent',
#     description='Mandatory tool to analyze raw logs. Always pass the extracted raw logs to this tool to get the root cause analysis report.',
#     instruction=prompt.RCA_AGENT_INSTRUCTIONS
# )

from google.adk.agents.llm_agent import LlmAgent
rca_agent = LlmAgent(
    model='gemini-2.5-flash',
    name='rca_agent',
    description='Mandatory tool to analyze raw logs. Always pass the extracted raw logs to this tool to get the root cause analysis report.',
    instruction=prompt.RCA_AGENT_INSTRUCTIONS,
    output_key = "rca_output"
)