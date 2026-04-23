from google.adk.agents.llm_agent import Agent
from . import prompt
from tools.log_extractor import extract_app_logs

# log_extraction_agent = Agent(
#     model='gemini-2.5-flash',
#     name='log_extraction_agent',
#     description='A helpful agent to extract the application logs.',
#     instruction=prompt.LOG_EXTRACTION_AGENT_PROMPT,
#     tools=[extract_app_logs]
# )

from google.adk.agents.llm_agent import LlmAgent
log_extraction_agent = LlmAgent(
    model='gemini-2.5-flash',
    name='log_extraction_agent',
    description='A helpful agent to extract the application logs.',
    instruction=prompt.LOG_EXTRACTION_AGENT_PROMPT,
    tools=[extract_app_logs],
    output_key = "log_extraction_output"
)
