from backend import chatbot, get_all_threads, ingest_rag_document
import streamlit as st
from langgraph.types import Command
from langchain.messages import HumanMessage, AIMessage, SystemMessage
import uuid
from langsmith.wrappers import wrap_openai
from langsmith import traceable
def generate_thread_id():
    return str(uuid.uuid4())


def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)

def reset_chat():
    st.session_state['thread_id'] = generate_thread_id()
    st.session_state['message_history'] = []
    add_thread(st.session_state['thread_id'])

def load_conversion(thread_id):
    state = chatbot.get_state(
        config={'configurable':{'thread_id':thread_id}}
    )

    return state.values.get('messages', [])




if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = get_all_threads()

if 'thread_id' not in st.session_state:
    if st.session_state['chat_threads']:
        st.session_state['thread_id'] = st.session_state['chat_threads'][-1]
    else:
        st.session_state['thread_id'] = generate_thread_id()
    add_thread(st.session_state['thread_id'])

st.title("Agentic Chatbot with LangGraph")

st.sidebar.title("Recent Conversions")

if st.sidebar.button("New Chat"):
    reset_chat()
    st.rerun() # to update the interface

for thread_id in st.session_state['chat_threads'][::-1]:
    if st.sidebar.button(str(thread_id), key=f"thread_{thread_id}", use_container_width=True):
        st.session_state['thread_id'] = thread_id
        messages = load_conversion(thread_id)
        temp_message = []
        for msg in messages:
            if isinstance(msg, HumanMessage):
                role = 'user'
            elif isinstance(msg, AIMessage):
                role = 'assistant'
            else:
                continue
            temp_message.append({'role': role, 'content':msg.content})
        st.session_state['message_history'] = temp_message
        st.rerun()
st.session_state['message_history'] = [
    m for m in st.session_state['message_history'] if m['content']
]
for message in st.session_state["message_history"]:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ---------------- HUMAN IN THE LOOP ----------------
hitl_config = {'configurable': {'thread_id': st.session_state['thread_id']}}
state = chatbot.get_state(config=hitl_config)
pending = [intr for task in state.tasks for intr in task.interrupts]

if pending:
    request = pending[0]
    decision = None
    approval_box = st.empty()

    with approval_box.container():
        st.warning(request.value)
        col1, col2 = st.columns(2)
        if col1.button("✅ Approve", key=f"yes_{request.id}", use_container_width=True):
            decision = "yes"
        if col2.button("❌ Reject", key=f"no_{request.id}", use_container_width=True):
            decision = "no"

    if decision is None:
        st.stop()   # wait for the human; chat input stays hidden

    approval_box.empty()

    with st.chat_message('ai'):
        reply = st.write_stream(
            chunk.content
            for chunk, metadata in chatbot.stream(
                Command(resume={request.id: decision}),
                config=hitl_config,
                stream_mode='messages'
            )
            if isinstance(chunk, AIMessage)
        )

    st.session_state['message_history'].append({'role': 'assistant', 'content': reply})
    st.rerun()


user_input = st.chat_input()

st.sidebar.subheader("📄 Upload PDF for RAG")

uploaded_file = st.sidebar.file_uploader(
    "Choose a PDF file",
    type=["pdf"],
    accept_multiple_files=False
)

if uploaded_file is not None:

    if st.sidebar.button("Upload & Ingest PDF"):

        with st.spinner("Processing PDF and adding to knowledge base..."):

            try:
                # Save uploaded PDF temporarily
                # with open(uploaded_file.name, "wb") as f:
                #     f.write(uploaded_file.getbuffer())

                # Ingest PDF into RAG
                ingest_rag_document(uploaded_file.name)

                st.sidebar.success(
                    f"Successfully ingested: {uploaded_file.name}"
                )

            except Exception as e:
                st.sidebar.error(f"PDF ingestion failed: {str(e)}")

            finally:
                import os
                if os.path.exists(uploaded_file.name):
                    os.remove(uploaded_file.name)

if user_input:
    with st.chat_message("human"):
        st.text(user_input)
        st.session_state['message_history'].append({'role':'user', 'content': user_input})
    config = {'configurable': {'thread_id': st.session_state['thread_id']}
            #   ,'metadata':{
            #       'thread_id': st.session_state['thread_id']
            #   },'run_name':"chat_trace"
              }

    with st.chat_message('ai'):
        ai_message = st.write_stream(message_chunk.content for message_chunk, metadata in chatbot.stream({'messages': [HumanMessage(content=user_input)]}, config=config, 
                                                                                                         stream_mode='messages') if isinstance(message_chunk, AIMessage))

        
        st.session_state['message_history'].append({'role': 'assistant', 'content': ai_message})

    st.rerun()
