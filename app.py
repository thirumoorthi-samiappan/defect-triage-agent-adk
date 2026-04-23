from flask import Flask, render_template, request, jsonify
from agents.triage_agent import root_agent
from dotenv import load_dotenv
import os
import asyncio
import json
import re
from google.genai import types
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner

# Load environment variables from .env file
# This is important so that triage_agent.py can access the API_KEY
load_dotenv()

app = Flask(__name__)

# The root_agent is now imported directly.
# It is initialized within the agents/triage_agent.py file,
# which reads the GOOGLE_API_KEY from the environment.

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
async def chat():
    bot_response = None
    user_message = request.json.get("message")
    
    # Create session service
    session_service = InMemorySessionService()
    
    # Create a session
    session = await session_service.create_session(
        state={}, 
        app_name='Defect Triaging Agent Demo App', 
        user_id='demo_user'
    )
    
    # Create runner
    runner = Runner(
        app_name='Defect Triaging Agent Demo App',
        agent=root_agent,
        session_service=session_service,
    )
    
    content = types.Content(role="user", parts=[types.Part(text=user_message)])
    
    # Run agent and process events
    events_async = runner.run_async(
        session_id=session.id,
        user_id=session.user_id,
        new_message=content
    )
    
    # Process events and extract response text by concatenating all parts.
    bot_response_parts = []
    async for event in events_async:
        print("event author: ", event.author)
        # Safely extract the agent identifier without defaulting to "root_agent"
        agent_identifier = event.author
        
        # If the event is from a known agent and it is NOT the root_agent, skip it
        if agent_identifier == "log_extraction_agent":
        # if agent_identifier is not None and agent_identifier != "root_agent":
            continue
            
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    bot_response_parts.append(part.text)

    full_response = "".join(bot_response_parts)

    # Attempt to extract JSON from markdown code blocks
    try:
        json_match = re.search(r'(\{.*\})', full_response, re.DOTALL)
        if json_match:
            parsed_data = json.loads(json_match.group(0))
            
            formatted_response = ""
            for key, value in parsed_data.items():
                display_key = key.replace('_', ' ').title()
                
                # Check specifically for the History Defects section
                if key.lower() == "history defects" and value.lower() != "n/a":
                    lines = [line.strip() for line in value.strip().split('\n') if line.strip()]
                    
                    if lines:
                        # Use a multi-line string but ensure no leading whitespace 
                        # is added to the final string variable.
                        # table_html = '<table border="1" style="width:100%; border-collapse: collapse; margin-top: 0px;">'
                        table_html = '<table style="width:100%; border-collapse: collapse; border: 1px solid #5b5b5b; margin-top: 5px;">'
                        table_html += '<thead style="background-color: #606060; color: white;"><tr>'
                        table_html += '<th style="padding: 8px; text-align: center; border: 1px solid #eeeeee;">JIRA ID</th>'
                        table_html += '<th style="padding: 8px; text-align: center; border: 1px solid #eeeeee;">Summary</th>'
                        table_html += '<th style="padding: 8px; text-align: center; border: 1px solid #eeeeee;">Error Message</th>'
                        table_html += '<th style="padding: 8px; text-align: center; border: 1px solid #eeeeee;">Root Cause</th></tr></thead><tbody>'
                        
                        for line in lines:
                            columns = [col.strip() for col in line.split('|')]
                            if len(columns) >= 4:
                                table_html += f'<tr><td style="padding: 8px; border: 1px solid #5b5b5b;">{columns[0]}</td>'
                                table_html += f'<td style="padding: 8px; border: 1px solid #5b5b5b;">{columns[1]}</td>'
                                table_html += f'<td style="padding: 8px; border: 1px solid #5b5b5b;">{columns[2]}</td>'
                                table_html += f'<td style="padding: 8px; border: 1px solid #5b5b5b;">{columns[3]}</td></tr>'
                        
                        table_html += "</tbody></table>"
                        
                        # CRITICAL: No <br> after </strong> and no spaces before {table_html}
                        formatted_response += f"<strong>{display_key}:</strong>{table_html}<br><br>"
                    else:
                        formatted_response += f"<strong>{display_key}:</strong><br>No historical defects found.<br><br>"
                else:
                    formatted_response += f"<strong>{display_key}:</strong><br>{value}<br><br>"
            
            return jsonify({"response": formatted_response.strip()})
            
    except (json.JSONDecodeError, Exception) as e:
        print(f"Parsing error: {e}")
        pass

    return jsonify({"response": full_response})

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 8081))
    app.run(host='0.0.0.0', port=port)
