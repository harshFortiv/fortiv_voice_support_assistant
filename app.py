import os
import streamlit as st
from dotenv import load_dotenv

from services.gemini_service import generate_support_reply
from services.fish_service import text_to_speech
from services.utils import clean_text, make_transcript

load_dotenv()

st.set_page_config(
    page_title="Fortiv Voice Support",
    page_icon="🎧",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .stApp { background: #0b1020; color: #eef2ff; }
    [data-testid="stSidebar"] { background: #111a30; }
    .hero {
        padding: 1.5rem 1.7rem; border: 1px solid #263654;
        border-radius: 18px; background: linear-gradient(120deg,#152544,#111a30);
        margin-bottom: 1.2rem;
    }
    .hero h1 { margin: 0; color: #f4f7ff; font-size: 2rem; }
    .hero p { color: #b7c5df; margin: .45rem 0 0 0; }
    .answer {
        background: #14233d; border: 1px solid #2b4267; border-radius: 14px;
        padding: 1rem 1.2rem; color: #edf4ff; line-height: 1.6;
    }
    .muted { color: #aab8d0; font-size: .9rem; }
    div.stButton > button { border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "latest_audio" not in st.session_state:
    st.session_state.latest_audio = None
if "latest_answer" not in st.session_state:
    st.session_state.latest_answer = ""

with st.sidebar:
    st.title("🎧 Voice Support")
    st.caption("AI-powered customer support demo")
    st.divider()
    st.subheader("Configuration")
    company_name = st.text_input("Company name", value="Fortiv Solutions")
    support_hours = st.text_input(
        "Support hours", value="Monday to Saturday, 9 AM to 6 PM"
    )
    support_email = st.text_input("Support email", value="support@fortivsolutions.in")
    st.caption("These details are injected into the assistant's support context.")
    st.divider()
    st.markdown("**API status**")
    gemini_ready = bool(os.getenv("GEMINI_API_KEY"))
    fish_ready = bool(os.getenv("FISH_API_KEY"))
    st.write("🟢 Gemini configured" if gemini_ready else "🟠 Gemini API key missing")
    st.write("🟢 Fish Audio configured" if fish_ready else "🟠 Fish Audio API key missing")
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.latest_audio = None
        st.session_state.latest_answer = ""
        st.rerun()

st.markdown("""
<div class="hero">
  <h1>Customer Support Voice Assistant</h1>
  <p>Ask a question, get an AI-generated answer, and listen to it with natural Fish Audio speech.</p>
</div>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)
col1.metric("Assistant", "Gemini")
col2.metric("Voice engine", "Fish Audio")
col3.metric("Session messages", len(st.session_state.messages))

left, right = st.columns([1.35, 0.85], gap="large")

with left:
    st.subheader("Conversation")
    if not st.session_state.messages:
        st.info("Start by asking a support question below. Try: “What are your working hours?”")
    for item in st.session_state.messages:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])

    question = st.chat_input("Type your customer support question...")
    if question:
        question = clean_text(question)
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        context = (
            f"Company: {company_name}\n"
            f"Support hours: {support_hours}\n"
            f"Support email: {support_email}\n"
            "If the user asks for information not present in this context, "
            "do not invent company policies, prices, phone numbers, or guarantees. "
            "Say that the team can confirm the detail and direct them to the support email."
        )
        history = st.session_state.messages[:-1]
        with st.chat_message("assistant"):
            with st.spinner("Preparing a helpful response..."):
                try:
                    answer = generate_support_reply(
                        question=question,
                        history=history,
                        business_context=context,
                    )
                    st.markdown(answer)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer}
                    )
                    st.session_state.latest_answer = answer
                    st.session_state.latest_audio = None
                except Exception as exc:
                    st.error(f"Could not generate a response: {exc}")
                    st.caption("Check your Gemini API key and model access in the .env file.")

with right:
    st.subheader("Voice response")
    st.markdown('<p class="muted">Generate an audio version of the latest assistant reply.</p>', unsafe_allow_html=True)
    if st.session_state.latest_answer:
        st.markdown(
            f'<div class="answer">{st.session_state.latest_answer}</div>',
            unsafe_allow_html=True,
        )
        if st.button("🔊 Generate voice", type="primary", use_container_width=True):
            if not os.getenv("FISH_API_KEY"):
                st.error("Add FISH_API_KEY to your .env file first.")
            else:
                with st.spinner("Generating speech with Fish Audio..."):
                    try:
                        st.session_state.latest_audio = text_to_speech(
                            st.session_state.latest_answer
                        )
                    except Exception as exc:
                        st.error(f"Fish Audio could not generate speech: {exc}")
        if st.session_state.latest_audio:
            st.audio(st.session_state.latest_audio, format="audio/mp3")
            st.download_button(
                "⬇️ Download MP3",
                data=st.session_state.latest_audio,
                file_name="support_response.mp3",
                mime="audio/mpeg",
                use_container_width=True,
            )
    else:
        st.info("Your generated voice response will appear here.")

    st.divider()
    st.subheader("Quick test prompts")
    prompts = [
        "What are your working hours?",
        "How can I contact customer support?",
        "Can you tell me about your services?",
        "I need help with an existing project.",
    ]
    for prompt in prompts:
        st.caption(f"• {prompt}")

st.divider()
with st.expander("View / download conversation transcript"):
    if st.session_state.messages:
        transcript = make_transcript(st.session_state.messages)
        st.text(transcript)
        st.download_button(
            "Download transcript (.txt)",
            transcript,
            file_name="support_conversation.txt",
            mime="text/plain",
        )
    else:
        st.caption("No messages yet.")

st.caption("Prototype demo • Do not enter passwords, payment details, or sensitive personal information.")
