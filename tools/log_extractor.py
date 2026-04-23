import sqlalchemy
from google.cloud.sql.connector import Connector, IPTypes
import pandas as pd
import datetime
from sqlalchemy import select, func, text
from pgvector.sqlalchemy import Vector
from vertexai.language_models import TextEmbeddingModel
import vertexai
import json
import re

def clean_error_message(message):
    """Removes dynamic values like IDs, usernames, and hex codes to improve embedding accuracy."""
    if not message: return ""
    # Remove content inside single quotes (often specific IDs/usernames like 'user1234')
    message = re.sub(r"'.*?'", "'ID'", message)
    # Remove hex memory addresses
    message = re.sub(r"0x[a-fA-F0-9]+", "0xADDR", message)
    return message

def search_similar_errors_old(error_message, limit=10, threshold=0.6):
  # --- CONFIGURATION ---
  PROJECT_ID = "cog01k070bdrvp3y992jvz0tbz8mw"
  REGION = "us-central1"
  INSTANCE_NAME = "cog01k070bdrvp3y992jvz0tbz8mw:us-west2:defect-triage-agent-demo"
  DB_USER = "postgres"
  DB_PASS = "CloudSql@123"
  DB_NAME = "postgres"

  # 1. Initialize Vertex AI for the search query embedding
  vertexai.init(project=PROJECT_ID, location=REGION)
  embedding_model = TextEmbeddingModel.from_pretrained("text-embedding-005")

  # 2. Setup Cloud SQL Connection
  connector = Connector()
  def get_conn():
      return connector.connect(INSTANCE_NAME, "pg8000", user=DB_USER, password=DB_PASS, db=DB_NAME)

  engine = sqlalchemy.create_engine("postgresql+pg8000://", creator=get_conn)
  metadata = sqlalchemy.MetaData()

  # Reflect the existing table
  defect_logs = sqlalchemy.Table("defect_logs_kb", metadata, autoload_with=engine)

  # Clean the input to remove dynamic noise (e.g., specific usernames)
  cleaned_message = clean_error_message(error_message)

  # A. Generate embedding for the input search string
  query_vector = embedding_model.get_embeddings([cleaned_message])[0].values

  # B. Build the similarity query
  # We use cosine_distance: smaller distance = higher similarity
  distance_col = defect_logs.c.error_message_embed.cosine_distance(query_vector).label("distance")

  # Calculate similarity score (1 - distance) for easier reading
  similarity_score = (1 - distance_col).label("similarity")

  stmt = (
      select(defect_logs, similarity_score)
      .order_by(distance_col)
      .limit(limit * 3) # Fetch more to allow for in-memory deduplication
  )

  # C. Execute and Collect Results in JSON format
  results_json = []
  seen_issue_keys = set()

  with engine.connect() as conn:
      results = conn.execute(stmt).fetchall()
      for row in results:
          # Deduplicate by issue_key and enforce threshold
          if row.issue_key not in seen_issue_keys and row.similarity >= threshold:
              if len(results_json) >= limit:
                  break

              print(f"Similarity score: {row.similarity:.4f} | Found Match: {row.issue_key}")
              seen_issue_keys.add(row.issue_key)
              results_json.append({
                  "similarity": f"{row.similarity:.4f}",
                  "issue_key": row.issue_key,
                  "summary": row.summary,
                  "error_message": row.error_message,
                  "root_cause": row.root_cause
              })
          elif row.similarity < threshold:
              # Once similarity drops below threshold, subsequent results will too
              break

  connector.close()
  return json.dumps(results_json, indent=2)

def search_similar_errors(error_message, limit=10, threshold=0.7):
    # --- CONFIGURATION ---
    PROJECT_ID = "cog01k070bdrvp3y992jvz0tbz8mw"
    REGION = "us-central1"
    INSTANCE_NAME = "cog01k070bdrvp3y992jvz0tbz8mw:us-west2:defect-triage-agent-demo"
    DB_USER = "postgres"
    DB_PASS = "CloudSql@123"
    DB_NAME = "postgres"
    # Ensure DB_PASS is accessible here

    # 1. Initialize Vertex AI
    vertexai.init(project=PROJECT_ID, location=REGION)
    embedding_model = TextEmbeddingModel.from_pretrained("text-embedding-005")

    # 2. Setup Cloud SQL Connection
    connector = Connector()
    def get_conn():
        return connector.connect(INSTANCE_NAME, "pg8000", user=DB_USER, password=DB_PASS, db=DB_NAME)

    engine = sqlalchemy.create_engine("postgresql+pg8000://", creator=get_conn)

    # 3. Clean and Embed the input
    cleaned_message = clean_error_message(error_message)
    # Vertex AI returns a list of embedding objects; we get the values of the first one
    query_vector = embedding_model.get_embeddings([error_message])[0].values

    # 4. Build the Raw SQL Query
    # We use <=> for cosine distance. Similarity = 1 - distance.
    sql_query = text("""
        SELECT 
            issue_key, 
            summary, 
            error_message, 
            root_cause,
            (1 - (error_message_embed <=> :query_vector)) AS similarity
        FROM defect_logs_kb
        WHERE 1 - (error_message_embed <=> :query_vector) >= :threshold
        AND status in ('Done', 'Resolved')
        ORDER BY similarity DESC
        LIMIT :fetch_limit
    """)

    results_json = []
    seen_issue_keys = set()

    # 5. Execute and Process
    try:
        processing_limit = 2
        with engine.connect() as conn:
            # Execute with parameters (pg8000 handles the list-to-vector conversion)
            vector_str = "[" + ",".join(map(str, query_vector)) + "]"
            params = {
                "query_vector": vector_str,
                "threshold": threshold,
                "fetch_limit": limit
            }
            results = conn.execute(sql_query, params).fetchall()

            for row in results:
                # Manual deduplication by issue_key
                if row.issue_key not in seen_issue_keys and row.similarity >= threshold:
                    print(f"Similarity score: {row.similarity:.4f} | Found Match: {row.issue_key} | Error Message: {row.error_message}")
                    if len(results_json) >= processing_limit:
                        break
                    
                    seen_issue_keys.add(row.issue_key)
                    results_json.append({
                        "similarity": round(float(row.similarity), 4),
                        "issue_key": row.issue_key,
                        "summary": row.summary,
                        "error_message": row.error_message,
                        "root_cause": row.root_cause
                    })

    except Exception as e:
        print(f"Error during database execution: {e}")
    finally:
        connector.close()

    return json.dumps(results_json, indent=2)

def extract_app_logs(session_id):
  """
    Extracts application logs for a specific session ID.
    Args:
        session_id: The unique ID of the user session (xxx-yyyy-zzzz-kkkk).
    """
  triage_context = {"session_id": session_id}
  connector = Connector()

  # Define a callable creator function for the engine
  def create_db_connection():
      return connector.connect(
          "cog01k070bdrvp3y992jvz0tbz8mw:us-west2:defect-triage-agent-demo",
          "pg8000",
          user="postgres",
          password="CloudSql@123",
          db="postgres",
          ip_type=IPTypes.PUBLIC
      )

  engine = sqlalchemy.create_engine(
          "postgresql+pg8000://",
          creator=create_db_connection, # Pass the callable function
          )
  query = text("""SELECT  timestamp,
                       http_status,
                       api_name,
                       request,
                       response,
                       error_message
               FROM application_logs
               WHERE http_status != '200'
               AND   session_id = :session_id
               ORDER BY timestamp DESC;""")

  with engine.connect() as db_conn:
    results = db_conn.execute(query, {"session_id": session_id}).fetchall()
    if not results:
        return {"session_id": session_id, "error": "No logs found"}
        
    # Convert results to DataFrame
    df = pd.DataFrame(results, columns=['timestamp', 'http_status', 'api_name', 'request', 'response', 'error_message'])
  error_message = df['error_message'][0]
  transaction_ts = df['timestamp'][0]
  api_name = df['api_name'][0]
  trans_ts_two_days_ago = transaction_ts - datetime.timedelta(days=1)
  triage_context['app_logs'] = df.to_dict(orient='records')

  query_git = text("""SELECT api_name,
                      committed_date
               FROM git_commit_logs
               WHERE api_name = :api_name
               AND   committed_date >= :date_limit
               ORDER BY committed_date DESC;""")
               
  with engine.connect() as db_conn:
    results = db_conn.execute(query_git, {"api_name": api_name, "date_limit": trans_ts_two_days_ago}).fetchall()
    commit_df = pd.DataFrame(results, columns=['api_name', 'committed_date'])
  if len(commit_df) > 0:
    triage_context['git_commit_logs'] = True
  else:
    triage_context['git_commit_logs'] = False

  connector.close()
  similar_errors_with_rc = search_similar_errors(error_message)
  triage_context['similar_errors_with_rc'] = json.loads(similar_errors_with_rc)
  
  return triage_context

  
def extract_app_logs_old(session_id):
  """
    Extracts application logs for a specific session ID.
    Args:
        session_id: The unique ID of the user session (xxx-yyyy-zzzz-kkkk).
    """
  connector = Connector()

  # Define a callable creator function for the engine
  def create_db_connection():
      return connector.connect(
          "cog01k070bdrvp3y992jvz0tbz8mw:us-west2:defect-triage-agent-demo",
          "pg8000",
          user="postgres",
          password="CloudSql@123",
          db="postgres",
          ip_type=IPTypes.PUBLIC
      )

  engine = sqlalchemy.create_engine(
          "postgresql+pg8000://",
          creator=create_db_connection, # Pass the callable function
          )
  query = f"""SELECT session_id,
                      timestamp,
                      http_status,
                      api_name,
                      request,
                      response,
                      error_message
              FROM application_logs
              where http_status != '200'
              and   session_id = '{session_id}'
              order by timestamp desc;"""
  with engine.connect() as db_conn:
    results = db_conn.execute(sqlalchemy.text(query)).fetchall()
    # Convert results to DataFrame
    df = pd.DataFrame(results, columns=['session_id', 'timestamp', 'http_status', 'api_name', 'request', 'response', 'error_message'])
  connector.close()
  return df['error_message'][0] # Return the DataFrame