"""Streamlit page: AI Voice Receptionist, using existing Gemini and Fish services."""
import os
import csv
import io
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from services.receptionist_service import handle_receptionist_query
from services.fish_service import text_to_speech
from services.utils import clean_text

load_dotenv()
st.set_page_config(page_title="AI Voice Receptionist", page_icon="☎️", layout="wide")

st.markdown("""
<style>
.stApp { background: #0b1020; color: #eef2ff; }
[data-testid="stSidebar"] { background: #111a30; }
.reception-hero { padding: 1.4rem 1.6rem; border: 1px solid #263654;
  border-radius: 18px; background: linear-gradient(120deg,#152544,#111a30); margin-bottom: 1rem; }
.reception-hero h1 { color: #f4f7ff; margin: 0; }
.reception-hero p { color: #b7c5df; margin-bottom: 0; }
</style>
""", unsafe_allow_html=True)

for key, default in {
    "reception_messages": [],
    "reception_latest": None,
    "reception_audio": None,
    "reception_logs": [],
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

st.markdown("""
<div class="reception-hero">
  <h1>☎️ AI Voice Receptionist</h1>
  <p>Welcomes visitors, understands their requests, recommends the right department,
  and speaks the response using Fish Audio.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.subheader("Receptionist configuration")
    company = st.text_input("Company name", "Fortiv Solutions", key="rec_company")
    description = st.text_area(
        "Verified business description",
        "Fortiv Solutions provides technology and AI solutions for businesses.",
        key="rec_description",
    )
    hours = st.text_input("Support hours", "Monday to Saturday, 9 AM to 6 PM", key="rec_hours")
    email = st.text_input("Support email", "support@fortivsolutions.in", key="rec_email")
    st.caption("Replace demo details with information approved by your company.")
    st.divider()
    st.write("Gemini:", "🟢 Ready" if os.getenv("GEMINI_API_KEY") else "🟠 API key missing")
    st.write("Fish Audio:", "🟢 Ready" if os.getenv("FISH_API_KEY") else "🟠 API key missing")
    if st.button("Clear receptionist session", use_container_width=True):
        st.session_state.reception_messages = []
        st.session_state.reception_latest = None
        st.session_state.reception_audio = None
        st.session_state.reception_logs = []
        st.rerun()

metrics = st.columns(3)
metrics[0].metric("Interactions", len(st.session_state.reception_logs))
metrics[1].metric("Routing engine", "Gemini")
metrics[2].metric("Voice engine", "Fish Audio")

chat_col, route_col = st.columns([1.35, 0.85], gap="large")
with chat_col:
    st.subheader("Visitor conversation")
    if not st.session_state.reception_messages:
        st.info("Try: ‘I want to know about your AI services’ or ‘I need technical support.’")

    for msg in st.session_state.reception_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    query = st.chat_input("What can we help you with?")
    if query:
        query = clean_text(query)
        previous_history = list(st.session_state.reception_messages)
        st.session_state.reception_messages.append({"role": "user", "content": query})
        try:
            with st.spinner("Receptionist is understanding the request..."):
                result = handle_receptionist_query(
                    question=query,
                    history=previous_history,
                    company_name=company,
                    business_description=description,
                    support_hours=hours,
                    support_email=email,
                )
            st.session_state.reception_messages.append(
                {"role": "assistant", "content": result["reply"]}
            )
            st.session_state.reception_latest = result
            st.session_state.reception_audio = None
            st.session_state.reception_logs.append({
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "visitor_message": query,
                "intent": result["intent"],
                "department": result["department"],
                "priority": result["priority"],
                "needs_human": result["needs_human"],
                "assistant_reply": result["reply"],
            })
            st.rerun()
        except Exception as exc:
            st.error(f"Could not process this request: {exc}")
            st.caption("Check GEMINI_API_KEY and your Gemini model configuration in .env.")

with route_col:
    st.subheader("Response & routing")
    latest = st.session_state.reception_latest
    if latest:
        st.markdown("**Receptionist response**")
        st.info(latest["reply"])
        a, b = st.columns(2)
        a.metric("Department", latest["department"])
        b.metric("Priority", latest["priority"])
        st.caption(f"Detected intent: {latest['intent']}")
        if latest["needs_human"] or latest["department"] == "Human Agent":
            st.warning("Human follow-up recommended. This prototype does not transfer live calls.")
        elif latest["department"]:
            st.success(f"Suggested route: {latest['department']}")
        if latest.get("follow_up_question"):
            st.caption("Suggested follow-up: " + latest["follow_up_question"])

        if st.button("🔊 Generate spoken response", type="primary", use_container_width=True):
            if not os.getenv("FISH_API_KEY"):
                st.error("Add FISH_API_KEY to your .env file.")
            else:
                try:
                    with st.spinner("Generating voice with Fish Audio..."):
                        st.session_state.reception_audio = text_to_speech(latest["reply"])
                except Exception as exc:
                    st.error(f"Fish Audio error: {exc}")
        if st.session_state.reception_audio:
            st.audio(st.session_state.reception_audio, format="audio/mp3")
            st.download_button(
                "Download receptionist reply (MP3)",
                data=st.session_state.reception_audio,
                file_name="receptionist_reply.mp3",
                mime="audio/mpeg",
                use_container_width=True,
            )
    else:
        st.info("The latest AI reply and routing recommendation will appear here.")

st.divider()
st.subheader("Reception activity log")
if st.session_state.reception_logs:
    st.dataframe(st.session_state.reception_logs, use_container_width=True, hide_index=True)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(st.session_state.reception_logs[0].keys()))
    writer.writeheader()
    writer.writerows(st.session_state.reception_logs)
    st.download_button(
        "Download activity log (CSV)",
        data=buffer.getvalue(),
        file_name="receptionist_activity.csv",
        mime="text/csv",
    )
else:
    st.caption("No visitor requests have been processed in this session.")

st.caption("Prototype mode: this page simulates reception and department routing. It does not answer a real phone line or transfer calls.")
