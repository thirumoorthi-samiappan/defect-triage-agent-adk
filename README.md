# Defect Triaging Agent Bot

A Flask-based agentic chatbot designed to assist with defect triaging. The bot leverages Google's Gemini AI & ADK framework to provide intelligent responses to user queries and includes built-in tools for specific information retrieval, such as application log retrieval, finding relevant error messages from historical defects, finding latest code commit details, and more.

## Features

- **Agentic AI**: Uses Google Gemini (`gemini 2.5-flash`) to provide intelligent responses.
- **Tool Integration**: Capable of invoking local Python tools (e.g., application log retrieval, finding relevant error messages from historical defects, finding latest code commit details) based on query context.
- **Clean UI**: A modern, full-screen chat interface with organized sections for the header, and input.
- **Secure Configuration**: Uses environment variables to manage sensitive API keys.

## Prerequisites

Before you begin, ensure you have the following installed:
- Python 3.10 or higher

## Local Setup

1. **Clone the Repository**
   ```bash
   git clone https://github.com/Cognizant-CDB-AIA-BAI-AI-OI/defect-triage-bot-adk.git
   cd defect-triage-agent-bot
   ```

2. **Create a Virtual Environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Configuration**
   Create a `.env` file in the root directory:
   ```bash
   touch .env
   ```
   Add your Google API key to the `.env` file:
   ```text
   GOOGLE_GENAI_USE_VERTEXAI=0
   GOOGLE_API_KEY="YOUR_GEMINI_API_KEY_HERE"
   ```

## Running the Application

Start the Flask server by running:
```bash
python3 app.py
```
The application will be available at `http://127.0.0.1:8080`.

## Project Structure

- `app.py`: The main Flask application entry point.
- `agents/`: Contains the agent logic and `Agent` class definitions.
- `tools/`: Modular tools that the agent can invoke.
- `templates/`: HTML templates for the frontend.
- `static/`: CSS and JavaScript files for UI styling and logic.
- `.env`: Local environment variables (ignored by Git).
- `.gitignore`: Specifies files and folders for Git to ignore.

## Cloud Run Deployment

To deploy this application to Google Cloud Run:

1. **Authenticate gcloud CLI**
   Ensure you have the Google Cloud CLI installed and run:
   ```bash
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID
   ```

2. **Deploy the Service**
   Execute the following command to deploy the application directly from source:
   ```bash
   gcloud run deploy defect-triage-agent-bot --source . --region us-central1 --allow-unauthenticated --set-env-vars GOOGLE_API_KEY="YOUR_GEMINI_API_KEY_HERE",GOOGLE_GENAI_USE_VERTEXAI=0
   ```
   Once deployed, Cloud Run will provide a service URL where you can access the chatbot.

## Deployment and Git Commands

To push your current code to the new repository while ensuring your `.env` file is NOT uploaded:

1. **Switch Remote Origin**
   ```bash
   git remote remove origin
   git remote add origin https://github.com/Cognizant-CDB-AIA-BAI-AI-OI/defect-triage-bot-adk.git
   ```

2. **Push Changes**
   ```bash
   git add .
   git commit -m "Initial commit to new repository"
   git push -u origin main
   ```