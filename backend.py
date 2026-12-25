
from typing import Annotated, TypedDict, Literal, Any
from langgraph.types import interrupt, Command
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
import os
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
from langchain_google_genai import GoogleGenerativeAIEmbeddings, GoogleGenerativeAI
from langchain_groq import ChatGroq
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
from langgraph.graph import START, END, StateGraph
import uuid
from langchain_community.vectorstores import FAISS
load_dotenv()
model = "qwen/qwen3.8-27b"

llm = ChatGroq(model=model, api_key=os.getenv('GROQ_API_KEY'))
embeddings = GoogleGenerativeAIEmbeddings(model='gemini-embedding-001')

def ingest_rag_document(path):
    DB_PATH = 'faiss_db'
    loader = PyPDFLoader(path)
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    chunks = splitter.split_documents(docs)
    vector_store = FAISS.from_documents(chunks, embeddings)
    vector_store.save_local(DB_PATH)

def get_retriever():
    DB_PATH = 'faiss_db'
    vector_store = FAISS.load_local(folder_path=DB_PATH, embeddings=embeddings, allow_dangerous_deserialization=True)
    retriever= vector_store.as_retriever(search_type='similarity' , search_kwargs={'k':4})
    return retriever
from langgraph.prebuilt import ToolNode, tools_condition
from tavily import TavilyClient
from langchain_core.tools import tool
from langgraph.graph.message import add_messages
import math
import requests


tavily = TavilyClient(api_key=os.getenv('TAVILY_API_KEY'))


@tool
def calculator(expression: str):
    """Calculate a mathematical expression."""
    return eval(expression)
@tool
def get_stock_price(symbol: str) -> dict:
    """Fetch latest stock price for a given symbol eg AAPL, TSLA
        using  Alpha Vantage with API key in the URL
    """
    url= f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=FGX0I3NE7SRHR1BN"
    r= requests.get(url)
    return r.json()


@tool
def get_weather(city: str) -> dict:
    """
    Get current weather information for a given city.

    Args:
        city: City name, for example Patna, Delhi, or London.

    Returns:
        Current temperature, feels-like temperature, humidity,
        weather description, and wind speed.
    """
    API_KEY = "934cd5f53746815c4d6a235e5754eda6"

    if not API_KEY:
        return {"error": "OpenWeather API key is missing."}

    url = "https://api.openweathermap.org/data/2.5/weather"

    params = {
        "q": city,
        "appid": API_KEY,
        "units": "metric"
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=10
        )
        response.raise_for_status()

        data = response.json()

        return {
            "city": data["name"],
            "country": data["sys"]["country"],
            "temperature": data["main"]["temp"],
            "feels_like": data["main"]["feels_like"],
            "humidity": data["main"]["humidity"],
            "weather": data["weather"][0]["description"],
            "wind_speed": data["wind"]["speed"],
            "unit": "Celsius"
        }

    except requests.exceptions.HTTPError:
        return {
            "error": "Weather API returned an error.",
            "details": response.text
        }

    except requests.exceptions.RequestException as e:
        return {"error": str(e)}

@tool
def purchase_stock(symbol: str, quantity: int) -> dict:
    """Simulate the purchasing  a given quantity of a stock symbol.
        HUMAN IN THE LOOP:
        Before confirming the purchase, this tool will interrupt
        and wait for the human decision ("yes", anything else).

        NOTE:
        This is mock implementation:
        -No real brokerage API is called
        - IT simply returns a confirmation payload

    
    """
    decision = interrupt(f"Approve buying {quantity} shares of {symbol}? (yes or no)")
    if(isinstance(decision, str) and decision.lower() == 'yes'):

        return {
            'status': 'success',
            'message': f"Purchase order placed for {quantity} shares of {symbol}",
            "symbol": symbol,
            'quantity': quantity
        }
    else:
        return {
            'status': 'cancelled',
            'message': f"Purchase order placed for {quantity} shares of {symbol}",
            "symbol": symbol,
            'quantity': quantity
        }
    
@tool
def search_tool(query:str) ->str:
    """Search the web with the tool"""
    res = tavily.search(query,max_results=3)['results'][0]['content']
    return res
@tool
def rag_tool(query: str) -> str:
    """Retrieve relevant informaton from the PDF document
        Use this tool when user asks factual or conceptual questions
        that may be answered using stored PDF documents

    """
    retriever = get_retriever()
    documents = retriever.invoke(query)
    if not documents:
        return "No relevant information was found in the PDF"
    formatted_documents = []
    for doc in documents:
        formatted_documents.append(doc.page_content)
    return "\n\n".join(formatted_documents)

tools = [search_tool, get_stock_price, get_weather, calculator, rag_tool, purchase_stock]
llm = llm.bind_tools(tools)


class ChatState(TypedDict):
    messages:Annotated[list[BaseMessage], add_messages]

conn = sqlite3.connect("chatbot_conversions.db", check_same_thread=False) # if True it won't allow multiple chat threads formation


# graph nodes
def chat_node(state: ChatState):
    """LLM node that may answer or request tool call"""
    system = SystemMessage(content="""You are a helful Agentic chatbot with access to several tools
            Use RAG tool when uploaded pdf document
            Always retrieve document from rag before answer questions about documents
            use calculator for calculation
            similarly other tools as needed
    """)
    messages = [system, *state['messages']]

    response = llm.invoke(messages)
    return {'messages':[response]}

tool_node = ToolNode(tools) # Execute tool calls


graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node('tools', tool_node)

graph.add_edge(START, "chat_node")
# IF LLM asked for tool , go to toolnode  else finish
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge('tools', 'chat_node') # giving output of tools to LLM for better formatting 
checkpointer = SqliteSaver(conn)
chatbot = graph.compile(checkpointer=checkpointer)

# for ckpt in checkpointer.list(None):
#     print(ckpt.config)

def get_all_threads():
    all_threads = set()
    for ckpt in checkpointer.list(None):
        all_threads.add(ckpt.config['configurable']['thread_id'])
    return list(all_threads)


