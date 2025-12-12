import os
import traceback
import streamlit as st
from datetime import datetime
from src.engine.nl2sql_engine import NL2SQLEngine
from dotenv import load_dotenv
# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Health Analytics AI",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Function to load external CSS
def local_css(file_name):
    with open(file_name) as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

# Load the CSS file
try:
    local_css("assets/style.css")
except FileNotFoundError:
    st.error("style.css file not found. Please ensure it exists in the same directory.")

# Initialize session state
if 'engine' not in st.session_state:
    st.session_state.engine = None
if 'history' not in st.session_state:
    st.session_state.history = []
if 'current_query' not in st.session_state:
    st.session_state.current_query = ''

# Auto-initialize engine on first load
if st.session_state.engine is None:
    try:
        db_path = os.getenv('DB_PATH', 'health_analytics.db')
        api_key = os.getenv('GROQ_API_KEY')
        model = os.getenv('LLM_MODEL', 'openai/gpt-oss-120b')
        
        if not api_key:
            st.error("⚠️ GROQ_API_KEY not found in .env file")
            st.stop()
        
        if not os.path.exists(db_path):
            st.error(f"Database not found: {db_path}")
            st.info("Please run db_setup_sqlite.py first to create the database.")
            st.stop()
        
        # Initialize engine
        engine = NL2SQLEngine(db_path, api_key, model=model)
        if engine.connect_db():
            st.session_state.engine = engine
        else:
            st.error("Failed to connect to database")
            st.stop()
            
    except Exception as e:
        st.error(f"Initialization failed: {str(e)}")
        st.stop()

def display_example_queries():
    """Display example queries"""
    st.markdown("### Example Queries")
    
    examples = {
        "Demographics": [
            "What is the average BMI of patients who smoke?",
            "Compare average age between male and female patients"
        ],
        "Health Conditions": [
            "What percentage of patients have chronic kidney disease?",
            "Compare hemoglobin levels between patients with and without kidney disease"
        ],
        "Activity & Lifestyle": [
            "Show patients with high stress and low physical activity",
            "Compare average daily steps between smokers and non-smokers"
        ],
        "Risk Assessment": [
            "Identify high-risk patients with multiple health conditions",
            "Show patients with high salt intake and blood pressure issues"
        ]
    }
    
    for category, queries in examples.items():
        with st.expander(category, expanded=False):
            for query in queries:
                if st.button(query, key=f"ex_{hash(query)}", use_container_width=True):
                    st.session_state.current_query = query
                    st.rerun()

def display_query_history():
    """Display query history"""
    if st.session_state.history:
        st.markdown("### Query History")
        st.caption(f"{len(st.session_state.history)} queries")
        
        if st.button("Clear History", use_container_width=True):
            st.session_state.history = []
            st.rerun()
        
        st.markdown("---")
        
        for i, item in enumerate(reversed(st.session_state.history[-5:])):
            query_num = len(st.session_state.history) - i
            status_emoji = "✓" if item.get('status') == 'Completed' else "✗"
            
            with st.expander(f"{status_emoji} Query {query_num}: {item['query'][:35]}...", expanded=False):
                st.caption(f"{item['timestamp']}")
                if 'error' in item:
                    st.error(f"Error: {item['error']}")
                if st.button("Reload", key=f"hist_{i}", use_container_width=True):
                    st.session_state.current_query = item['query']
                    st.rerun()

def format_insight_display(result):
    """Display results"""
    tab1, tab2, tab3 = st.tabs(["Insights", "SQL Query", "Data Summary"])
    
    with tab1:
        st.markdown('<div class="insight-box">', unsafe_allow_html=True)
        st.markdown("### AI-Generated Health Insights")
        st.markdown(result.insights)
        st.markdown('</div>', unsafe_allow_html=True)
        
        if result.limitations:
            st.markdown('<div class="warning-box">', unsafe_allow_html=True)
            st.markdown("#### ⚠️ Important Disclaimer")
            st.markdown(result.limitations)
            st.markdown('</div>', unsafe_allow_html=True)
    
    with tab2:
        st.markdown("### Generated SQL Query")
        st.markdown('<div class="sql-box">', unsafe_allow_html=True)
        st.code(result.sql_generated, language="sql")
        st.markdown('</div>', unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Query Type", "Analytical")
        with col2:
            st.metric("Database", "SQLite")
        with col3:
            st.metric("Status", "Success")
    
    with tab3:
        st.markdown("### Retrieved Data")
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.text(result.data_summary)
        st.markdown('</div>', unsafe_allow_html=True)

def main():
    """Main application"""
    
    # Header
    st.markdown("""
    <div style="text-align: center; margin-bottom: 2.5rem;">
        <h1 class="main-header">Health Analytics AI</h1>
        <p class="sub-header">Transform health data into actionable insights with artificial intelligence</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        # Branding
        st.markdown("""
        <div style="text-align: center; padding: 0.5rem 0 1.5rem 0;">
            <h2 style="color: white; font-size: 1.6rem; margin: 0; font-weight: 700;">Health AI</h2>
            <p style="color: #94a3b8; font-size: 0.9rem; margin-top: 0.25rem;">Analytics Platform</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Status indicator
        st.markdown('<div class="status-badge status-connected">Connected</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Info section
        with st.expander("About", expanded=False):
            st.markdown("""
            **Dataset:**
            - 2,000 patients
            - 20,000 activity records
            
            **Technology:**
            - GPT-OSS-120B (Groq)
            - SQLite Database
            - NL2SQL Engine
            
            **Features:**
            - Natural language queries
            - Real-time SQL generation
            - AI-powered insights
            """)
        
        st.markdown("---")
        
        display_example_queries()
        
        st.markdown("---")
        
        display_query_history()
    
    # Main content - Query interface
    st.markdown("### Ask Your Question")
    
    user_question = st.text_area(
        "Type your health data query here...",
        value=st.session_state.current_query,
        height=110,
        placeholder="e.g., What is the average BMI of patients who smoke?",
        key="query_input",
        label_visibility="collapsed"
    )
    
    col1, col2 = st.columns([3, 1])
    with col1:
        analyze_btn = st.button("Analyze Query", type="primary", use_container_width=True)
    with col2:
        if st.button("Clear", type="secondary", use_container_width=True):
            st.session_state.current_query = ''
            st.rerun()
    
    # Process query
    if analyze_btn and user_question:
        query_record = {
            'query': user_question,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'status': 'Processing'
        }
        
        with st.spinner("AI is analyzing your query..."):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            try:
                status_text.text("Validating query...")
                progress_bar.progress(25)
                
                status_text.text("Generating SQL...")
                progress_bar.progress(50)
                
                status_text.text("Executing query...")
                progress_bar.progress(75)
                
                status_text.text("Creating insights...")
                result = st.session_state.engine.process_query(user_question)
                progress_bar.progress(100)
                
                query_record['status'] = 'Completed'
                query_record['result'] = result
                st.session_state.history.append(query_record)
                
                progress_bar.empty()
                status_text.empty()
                
                st.success("Analysis complete")
                
                format_insight_display(result)
                
                st.markdown("---")
                st.markdown("### Export Options")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    report_text = f"""HEALTH DATA ANALYSIS REPORT
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

QUERY: {result.user_query}

SQL: {result.sql_generated}

INSIGHTS:
{result.insights}

LIMITATIONS:
{result.limitations}
"""
                    st.download_button(
                        "Download Report",
                        data=report_text,
                        file_name=f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                        use_container_width=True
                    )
                
                with col2:
                    st.download_button(
                        "Download SQL",
                        data=result.sql_generated,
                        file_name=f"query_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql",
                        use_container_width=True
                    )
                
                with col3:
                    if st.button("New Query", use_container_width=True):
                        st.session_state.current_query = ''
                        st.rerun()
                
            except Exception as e:
                progress_bar.empty()
                status_text.empty()
                query_record['status'] = 'Failed'
                query_record['error'] = str(e)
                st.session_state.history.append(query_record)
                
                st.error(f"Analysis failed: {str(e)}")
                with st.expander("Error Details"):
                    st.code(traceback.format_exc())
    
    # Footer
    st.markdown("""
    <div class="footer">
        <h4>Health Analytics AI Platform</h4>
        <p style="margin-bottom: 0.875rem; font-weight: 500;">Powered by GPT-OSS-120B and Advanced NLP</p>
        <p style="font-size: 0.875rem;">
            ! Educational purposes only. Consult healthcare professionals for medical decisions. !
        </p>
        <p style="font-size: 0.8rem; margin-top: 0.875rem; color: #8b7a6a;">
            Version 1.0.0 | 2025 Health Analytics Project
        </p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
