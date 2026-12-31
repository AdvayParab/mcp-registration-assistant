import json
import os

import httpx
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

API_BASE_URL = os.getenv("REGISTRATION_API_URL", "http://127.0.0.1:8000").rstrip("/")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
SYSTEM_PROMPT = (
    "You are a registration assistant for a local demonstration. Use only fictional "
    "data. Ask for name, email and date of birth (YYYY-MM-DD) before registering. "
    "Use the tools to register or list users. Never invent registrations or claim "
    "success if a tool reports an error."
)
TOOLS = [
    {"type": "function", "function": {
        "name": "add_registration",
        "description": "Register a fictional user.",
        "parameters": {"type": "object", "properties": {
            "name": {"type": "string"},
            "email": {"type": "string"},
            "dob": {"type": "string", "description": "YYYY-MM-DD"}
        }, "required": ["name", "email", "dob"], "additionalProperties": False}
    }},
    {"type": "function", "function": {
        "name": "get_all_registration",
        "description": "List all fictional registrations.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False}
    }},
]


def call_tool_http(tool_name, arguments):
    """Translate the assistant's function calls into the documented REST routes."""
    try:
        with httpx.Client(timeout=10.0, trust_env=False) as http:
            if tool_name == "add_registration":
                response = http.post(f"{API_BASE_URL}/add_registration", json=arguments)
            elif tool_name == "get_all_registration":
                response = http.get(f"{API_BASE_URL}/get_all_registrations")
            else:
                return {"success": False, "error": f"Unknown tool: {tool_name}"}
            data = response.json()
            if not response.is_success:
                return {"success": False, "error": str(data.get("error", data.get("detail", response.reason_phrase))), "details": data.get("details", [])}
            return data
    except (httpx.HTTPError, ValueError):
        return {"success": False, "error": "Could not reach a valid API response. Start python api.py."}


def show_result(result):
    if not result.get("success"):
        st.error(result.get("error", "Request failed."))
        for detail in result.get("details", []):
            st.write(detail)
    elif isinstance(result.get("data"), list):
        if result["data"]:
            st.dataframe(result["data"], hide_index=True)
        else:
            st.info("No registrations yet.")
    else:
        st.success(result.get("message", "Registration saved."))


def demo():
    st.subheader("Try the registration workflow")
    st.caption("No API key required. Use fictional details only.")
    with st.form("registration"):
        name = st.text_input("Name", value="Demo User")
        email = st.text_input("Email", value="demo@example.com")
        dob = st.text_input("Date of birth (YYYY-MM-DD)", value="1990-01-15")
        if st.form_submit_button("Register"):
            show_result(call_tool_http("add_registration", {"name": name, "email": email, "dob": dob}))
    if st.button("List registrations"):
        show_result(call_tool_http("get_all_registration", {}))


def chat():
    key = os.getenv("OPENAI_API_KEY", "")
    if not key or key == "your_openai_api_key_here":
        st.info("Set OPENAI_API_KEY in .env for chat, or try Demo mode without a key.")
        return
    if "conversation" not in st.session_state:
        st.session_state.conversation = [{"role": "system", "content": SYSTEM_PROMPT}]
    history = st.session_state.conversation
    for message in history:
        if message["role"] in {"user", "assistant"} and message.get("content"):
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
    prompt = st.chat_input("Register Demo User with email demo@example.com, DOB 1990-01-15")
    if not prompt:
        return
    # Keep history consistent: commit a turn only after every tool call and follow-up.
    pending = [*history, {"role": "user", "content": prompt}]
    with st.chat_message("user"):
        st.markdown(prompt)
    try:
        with st.spinner("Processing request..."), OpenAI(api_key=key, timeout=30) as client:
            response = client.chat.completions.create(model=MODEL, messages=pending, tools=TOOLS)
            message = response.choices[0].message
            assistant = {"role": "assistant", "content": message.content}
            if message.tool_calls:
                assistant["tool_calls"] = [
                    {"id": t.id, "type": "function", "function": {
                        "name": t.function.name, "arguments": t.function.arguments
                    }} for t in message.tool_calls
                ]
            pending.append(assistant)
            if message.tool_calls:
                for tool in message.tool_calls:
                    try:
                        arguments = json.loads(tool.function.arguments)
                        if not isinstance(arguments, dict):
                            raise ValueError("Expected an object")
                        result = call_tool_http(tool.function.name, arguments)
                    except (ValueError, TypeError):
                        result = {"success": False, "error": "Invalid tool arguments"}
                    pending.append({"role": "tool", "tool_call_id": tool.id,
                                    "content": json.dumps(result, ensure_ascii=False)})
                    with st.chat_message("assistant"):
                        st.caption(f"Tool: {tool.function.name}")
                        show_result(result)
                # Preserve the tool results even if the optional final model response fails.
                st.session_state.conversation = pending
                final = client.chat.completions.create(model=MODEL, messages=pending)
                pending.append({"role": "assistant", "content": final.choices[0].message.content or ""})
            st.session_state.conversation = pending
            if pending[-1].get("content"):
                with st.chat_message("assistant"):
                    st.markdown(pending[-1]["content"])
    except Exception:
        st.error("The model request failed. Check your API key/model and try again. A completed registration may already have been saved.")


def main():
    st.set_page_config(page_title="Registration Assistant", page_icon="📋")
    st.title("Registration Assistant")
    st.caption("Local portfolio prototype • fictional data only • no authentication")
    mode = st.sidebar.radio("Mode", ["Demo (no API key)", "AI chat"])
    if st.sidebar.button("Check backend"):
        try:
            response = httpx.get(f"{API_BASE_URL}/health", timeout=5, trust_env=False)
            response.raise_for_status()
            st.sidebar.success("Backend is healthy")
        except httpx.HTTPError:
            st.sidebar.error("Backend unavailable. Run python api.py.")
    if mode == "Demo (no API key)":
        demo()
    else:
        chat()


if __name__ == "__main__":
    main()
