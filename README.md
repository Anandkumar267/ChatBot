# ChatBot
🤖 Agentic AI Chatbot with LangGraph

An intelligent, tool-enabled conversational AI chatbot built using LangGraph, LangChain, Groq, and Streamlit. The application supports multiple tools, Retrieval-Augmented Generation (RAG), persistent conversation history, and Human-in-the-Loop (HITL) approval for sensitive actions.

🚀 Features
Agentic AI Architecture: Uses LangGraph to build an agent that can decide when to call external tools.
LLM Integration: Powered by Groq API using the Qwen model (qwen/qwen3.8-27b).
Multiple Tool Integrations:
🔍 Web Search – Search the web using Tavily.
📈 Stock Price – Retrieve stock market prices using Alpha Vantage.
🌤️ Weather – Get real-time weather information using OpenWeatherMap.
🧮 Calculator – Perform mathematical calculations.
📄 RAG – Retrieve relevant information from uploaded PDF documents.
💹 Stock Purchase Simulation – Simulate stock purchases with human approval.
Retrieval-Augmented Generation (RAG):
Upload PDF documents.
Extract and split document content into chunks.
Generate embeddings using Google Gemini Embeddings.
Store and retrieve vectors using FAISS.
Human-in-the-Loop: Requires explicit human approval or rejection before executing simulated stock purchase operations.
Conversation Memory: Maintains conversation history using LangGraph checkpointing and SQLite.
Multiple Chat Sessions: Create new conversations and switch between previously saved chats.
Interactive UI: Built with Streamlit for a simple and user-friendly interface.


Workflow Explanation
The user sends a message through the Streamlit interface.
The LangGraph chat node processes the message using the Qwen model.
The LLM decides whether a tool is required.
If a tool is required, the ToolNode executes the requested tool.
For stock purchase simulations, LangGraph interrupts execution and requests human approval.
The tool result is passed back to the LLM.
The LLM generates a natural-language response.
Conversation state is persisted using SQLite checkpointing.
🛠️ Tech Stack
Technology	Purpose
Python	Backend development
LangChain	LLM and tool integration
LangGraph	Agent workflow orchestration
Groq	LLM inference
Qwen	Language model
Streamlit	Frontend interface
Google Gemini Embeddings	Text embeddings
FAISS	Vector database
PyPDFLoader	PDF document loading
Tavily	Web search
Alpha Vantage	Stock market data
OpenWeatherMap	Weather information
SQLite	Conversation persistence
📂 Project Structure
text
Agentic-Chatbot/
│
├── backend.py                  # LangGraph agent and tool definitions
├── frontend.py                 # Streamlit frontend application
│
├── faiss_db/                   # FAISS vector database (generated)
│
├── chatbot_conversions.db      # SQLite conversation checkpoint database
│
├── .env                        # API keys and environment variables
├── .gitignore                  # Files excluded from Git
├── requirements.txt            # Project dependencies
└── README.md                   # Project documentation

⚙️ Installation and Setup
1. Clone the Repository
bash
git clone https://github.com/Anandkumar267/ChatBot.git

bash
cd YOUR_REPOSITORY

2. Create a Virtual Environment
bash
python -m venv venv


Activate the environment:

Windows:

bash
venv\Scripts\activate


Linux / macOS:

bash
source venv/bin/activate

3. Install Dependencies
bash
pip install -r requirements.txt

4. Configure API Keys

Create a .env file in the project root directory.

env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
GOOGLE_API_KEY=your_google_api_key


API Keys Required:

Groq: https://console.groq.com/
Tavily: https://tavily.com/
Google AI Studio: https://aistudio.google.com/
Alpha Vantage: https://www.alphavantage.co/
OpenWeatherMap: https://openweathermap.org/api

Note: The current backend code contains hardcoded Alpha Vantage and OpenWeatherMap API keys. Move these keys into .env and load them using os.getenv() before publishing the project.

5. Run the Application
bash
streamlit run frontend.py


The application will open in your browser, usually at:

text
http://localhost:8501

📄 PDF Upload and RAG Workflow

The application supports document-based question answering.

Open the Streamlit application.
Navigate to the sidebar.
Upload a PDF document.
Click Upload & Ingest PDF.
The PDF is loaded using PyPDFLoader.
Text is divided into chunks using RecursiveCharacterTextSplitter.
Gemini Embeddings generate vector representations.
FAISS stores the generated embeddings.
Ask questions about the uploaded document.
The agent retrieves relevant chunks and generates an answer.

RAG Configuration:

Parameter	Value
Chunk Size	1000
Chunk Overlap	100
Embedding Model	gemini-embedding-001
Vector Store	FAISS
Retrieval Type	Similarity Search
Top-K Documents	4
👨‍💻 Human-in-the-Loop (HITL)

One of the key features is Human-in-the-Loop execution using LangGraph's interrupt() and Command(resume=...).

For example, when the agent decides to simulate a stock purchase:

text
Approve buying 10 shares of AAPL?


The application pauses execution and displays two options:

✅ Approve – Resume execution and simulate the purchase.
❌ Reject – Cancel the purchase operation.

This demonstrates how human approval can be integrated into agentic workflows before executing sensitive operations.

Note: Stock purchases are simulated. No real brokerage transaction takes place.

💬 Conversation Management

The application uses LangGraph's SQLite checkpointing to maintain conversation state.

Features include:

Persistent conversation history.
Unique thread IDs for each chat.
Create new conversations.
Switch between previous conversations.
Resume interrupted workflows.
🔐 Security Considerations
Never upload API keys or .env files to GitHub.
Store API credentials in environment variables.
Add .env, database files, and generated vector databases to .gitignore.
Avoid using unrestricted eval() for calculator expressions in production.
Validate external API responses and handle rate limits.
Use appropriate safeguards before connecting tools to real financial services.
🔮 Future Improvements
Add support for multiple PDF documents.
Implement document-specific vector stores.
Add authentication and user management.
Improve calculator security using a safe mathematical expression parser.
Add streaming responses with better UI feedback.
Integrate additional APIs and external tools.
Deploy the application using Streamlit Community Cloud or another hosting platform.
Add support for different LLM providers.
Improve error handling and logging.
