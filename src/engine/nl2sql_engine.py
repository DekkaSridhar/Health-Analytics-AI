import sys
import os
import sqlite3
from sqlite3 import Error
from groq import Groq
from typing import Dict, Any
from dotenv import load_dotenv
# Load environment variables
load_dotenv()

# Import Pydantic models from separate file
from src.models.pydantic_models import SQLQuery, HealthInsight

# Import prompts from external file
from src.config.prompts import (
    SCHEMA_CONTEXT, 
    SQL_GENERATION_SYSTEM_PROMPT, 
    INSIGHTS_GENERATION_SYSTEM_PROMPT, 
    INSIGHTS_USER_PROMPT_TEMPLATE
)


class NL2SQLEngine:
    def __init__(self, db_path: str, groq_api_key: str, model: str):
        self.db_path = db_path
        self.model = model
        self.connection = None
        
        # Initialize Groq client
        try:
            self.groq_client = Groq(api_key=groq_api_key)
            print(f"[INFO] Groq client initialized")
        except Exception as e:
            print(f"[ERROR] Failed to initialize Groq client: {e}")
            raise

        self.schema_context = SCHEMA_CONTEXT
        print(f"[INFO] Engine initialized with model: {model}")

    def connect_db(self):
        """Establish connection to SQLite database"""
        try:
            if not os.path.exists(self.db_path):
                print(f"[ERROR] Database file not found: {self.db_path}")
                return False
            
            # check_same_thread=False is needed for Streamlit
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row # Returns results like dicts
            print(f"[SUCCESS] Connected to database: {self.db_path}")
            return True
        except Error as e:
            print(f"[ERROR] Database connection failed: {e}")
            return False

    def close_db(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            print("[INFO] Database connection closed")

    def generate_sql_query(self, user_question: str) -> SQLQuery:
        """Step 1: Convert Natural Language to SQL using LLM"""
        
        # Format the system prompt with schema
        system_prompt = SQL_GENERATION_SYSTEM_PROMPT.format(schema_context=self.schema_context)
        user_prompt = f"Generate a SQLite query for this question:\n\n{user_question}"
        
        try:
            print("[Step 1] Generating SQL...")
            completion = self.groq_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1, # Low temperature for precise SQL
                response_format={"type": "json_object"} # Force JSON mode
            )
            
            response_text = completion.choices[0].message.content.strip()
            
            # Use Pydantic to validate and parse the JSON response
            sql_query = SQLQuery.model_validate_json(response_text)
            
            print(f"[SQL Generated] {sql_query.sql}")
            return sql_query
            
        except Exception as e:
            print(f"[ERROR] SQL Generation failed: {e}")
            raise

    def execute_sql_query(self, sql_query: SQLQuery) -> Dict[str, Any]:
        """Step 2: Execute the SQL query on the database"""
        try:
            print("[Step 2] Executing SQL...")
            cursor = self.connection.cursor()
            cursor.execute(sql_query.sql)
            
            rows = cursor.fetchall()
            
            # Get column names
            columns = [description[0] for description in cursor.description] if cursor.description else []
            
            # Convert rows to standard list of lists
            data = [list(row) for row in rows]
            
            cursor.close()
            
            result = {
                "columns": columns,
                "data": data,
                "row_count": len(data)
            }
            print(f"[Success] Retrieved {result['row_count']} rows")
            return result
            
        except Error as e:
            print(f"[ERROR] SQL Execution failed: {e}")
            raise ValueError(f"Database error: {e}")

    def generate_insights(self, user_question: str, sql_query: SQLQuery, result_data: Dict) -> HealthInsight:
        """Step 3: Generate analysis and insights from the data"""
        
        # Format data for the LLM to read
        data_summary = self._format_results_for_llm(result_data)
        
        system_prompt = INSIGHTS_GENERATION_SYSTEM_PROMPT
        user_prompt = INSIGHTS_USER_PROMPT_TEMPLATE.format(
            user_query=user_question,
            sql_query=sql_query.sql,
            explanation=sql_query.explanation,
            data_summary=data_summary
        )

        try:
            print("[Step 3] Generating Insights...")
            completion = self.groq_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7 # Higher temperature for creative analysis
            )
            
            insights_text = completion.choices[0].message.content.strip()
            
            return HealthInsight(
                user_query=user_question,
                sql_generated=sql_query.sql,
                data_summary=data_summary,
                insights=insights_text,
                limitations="Educational demo only. Consult a professional for medical advice."
            )
            
        except Exception as e:
            print(f"[ERROR] Insight generation failed: {e}")
            raise

    def _format_results_for_llm(self, result: Dict, max_rows: int = 50) -> str:
        """Helper to format database rows into a string for the LLM"""
        if result['row_count'] == 0:
            return "No results found."
        
        columns = result['columns']
        data = result['data']
        
        # Create a simple text table
        formatted = " | ".join(columns) + "\n"
        formatted += "-" * len(formatted) + "\n"
        
        # Limit rows to avoid token overflow
        for row in data[:max_rows]:
            formatted += " | ".join(str(val) for val in row) + "\n"
            
        if result['row_count'] > max_rows:
            formatted += f"\n... ({result['row_count'] - max_rows} more rows hidden)"
            
        return formatted

    def process_query(self, user_question: str) -> HealthInsight:
        """Main pipeline: NL -> SQL -> Execution -> Insights"""
        print(f"\n--- Processing: {user_question} ---")
        
        # 1. Generate SQL
        sql_query_obj = self.generate_sql_query(user_question)
        
        # 2. Execute SQL
        query_result = self.execute_sql_query(sql_query_obj)
        
        # 3. Generate Insights
        final_insight = self.generate_insights(user_question, sql_query_obj, query_result)
        
        print("--- Done ---\n")
        return final_insight


if __name__ == "__main__":
    # Simple test to verify the engine works
    DB_PATH = os.getenv('DB_PATH', r"health_analytics.db")
    API_KEY = os.getenv('GROQ_API_KEY')
    model = os.getenv('LLM_MODEL', 'openai/gpt-oss-120b')
    
    if not API_KEY:
        print("Error: GROQ_API_KEY not set.")
        sys.exit(1)

    engine = NL2SQLEngine(DB_PATH, API_KEY, model)
    
    if engine.connect_db():
        test_q = "What is the average BMI of patients who smoke?"
        try:
            result = engine.process_query(test_q)
            print("\nFINAL INSIGHTS:")
            print(result.insights)
        except Exception as e:
            print(f"Test failed: {e}")
        finally:
            engine.close_db()
