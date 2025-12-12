# **Health Analytics AI**

A natural-language–to-SQL health analytics system.  
Users ask questions in plain English, and the system:

1. Converts the question into SQL  
2. Executes it on a health database  
3. Generates AI-driven insights using **GPT-OSS-120B via Groq**

---

## **🚀 Setup**

**1. Install Dependencies**
pip install -r requirements.txt

**2. Configure Environment Variables**
Create a .env file in the project root:
GROQ_API_KEY=your_api_key_here
DB_PATH=health_analytics.db
LLM_MODEL=openai/gpt-oss-120b

**3. Run the Application**
streamlit run app.py
Your application will run at:
http://localhost:8501

---

## 📁 Project Structure
├── app.py                      # Main Streamlit application
├── health_analytics.db         # SQLite health database
├── requirements.txt            # Python dependencies
├── .env                        # API keys & configs

├── assets/
│   └── style.css               # Custom UI styling

├── scripts/
│   └── db_setup.py             # Database initialization

└── src/
    ├── config/
    │   └── prompts.py          # System prompts & schema context for LLM
    │
    ├── engine/
    │   └── nl2sql_engine.py    # NL → SQL → Execution → Insights engine
    │
    └── models/
        └── pydantic_models.py  # Validation schemas (SQLQuery, HealthInsight)

---
## 🔑 Key Components
app.py
Streamlit interface for entering queries

Displays SQL results, insights, and history

nl2sql_engine.py
Converts natural language to SQL

Executes SQL queries safely

Generates contextual insights using GPT-OSS-120B

pydantic_models.py
Ensures safe, validated SQL output

Structures AI-generated insights

prompts.py
Contains system prompts and templates

Provides database schema context for accurate SQL generation

style.css
Defines cappuccino-themed UI styling and dark sidebar