
"""
SkincareAI - AI Skincare Assistant.

A RAG-based conversational interface powered by:
- Sentence Transformers
- ChromaDB
- Ollama
- Local skincare knowledge documents
"""

import streamlit as st

from auth.guards import require_login, get_current_user_id
from rag.assistant import generate_answer


# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="AI Assistant - SkincareAI",
    page_icon="🤖",
    layout="wide",
)


# ---------------------------------------------------------
# AUTHENTICATION
# ---------------------------------------------------------

require_login()

user_id = get_current_user_id()


# ---------------------------------------------------------
# PAGE HEADER
# ---------------------------------------------------------

st.title("🤖 AI Skincare Assistant")

st.write(
    "Ask questions about skincare routines, skin types, "
    "skin barriers, ingredients, and general skincare education."
)

st.caption(
    "Powered by Retrieval-Augmented Generation (RAG), "
    "ChromaDB, Sentence Transformers and Ollama."
)

st.divider()


# ---------------------------------------------------------
# SESSION STATE
# ---------------------------------------------------------

if "assistant_messages" not in st.session_state:
    st.session_state.assistant_messages = []


# ---------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------

with st.sidebar:

    st.subheader("AI Assistant")

    st.write("Your educational skincare companion.")

    if st.button("🗑️ Clear conversation", use_container_width=True):

        st.session_state.assistant_messages = []

        st.rerun()

    st.divider()

    st.subheader("Example Questions")

    example_questions = [
        "What is the skin barrier?",
        "What are the basic morning skincare steps?",
        "What is combination skin?",
        "Why is moisturizing important?",
        "What is patch testing?",
    ]

    for example in example_questions:

        if st.button(
            example,
            key=f"example_{example}",
            use_container_width=True,
        ):
            st.session_state.pending_question = example
            st.rerun()


# ---------------------------------------------------------
# DISPLAY CONVERSATION HISTORY
# ---------------------------------------------------------

for message in st.session_state.assistant_messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant" and message.get("sources"):

            with st.expander("📚 Sources used"):

                for source in message["sources"]:
                    st.write(f"- {source}")


# ---------------------------------------------------------
# CHAT INPUT
# ---------------------------------------------------------

pending_question = st.session_state.pop(
    "pending_question",
    None,
)

user_question = st.chat_input(
    "Ask your skincare question..."
)

question = user_question or pending_question


# ---------------------------------------------------------
# GENERATE RESPONSE
# ---------------------------------------------------------

if question:

    # Display and save user message.
    st.session_state.assistant_messages.append(
        {
            "role": "user",
            "content": question,
        }
    )

    with st.chat_message("user"):
        st.markdown(question)

    # Generate assistant response.
    with st.chat_message("assistant"):

        with st.spinner("Searching skincare knowledge and generating answer..."):

            try:

                result = generate_answer(question)

                answer = result["answer"]
                sources = result["sources"]

                st.markdown(answer)

                if sources:

                    with st.expander("📚 Sources used"):

                        for source in sources:
                            st.write(f"- {source}")

                # Save assistant response.
                st.session_state.assistant_messages.append(
                    {
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                    }
                )

            except Exception as exc:

                error_message = (
                    "The AI assistant could not generate a response. "
                    "Please check that Ollama is running and try again."
                )

                st.error(error_message)

                # Keep detailed error available for debugging.
                with st.expander("Technical details"):

                    st.exception(exc)

                st.session_state.assistant_messages.append(
                    {
                        "role": "assistant",
                        "content": error_message,
                        "sources": [],
                    }
                )


# ---------------------------------------------------------
# DISCLAIMER
# ---------------------------------------------------------

st.divider()

st.caption(
    "Disclaimer: SkincareAI provides educational information only. "
    "It does not diagnose skin conditions, prescribe medication, "
    "or replace advice from a qualified dermatologist. "
    "Recommendations and answers may be incomplete."
)
