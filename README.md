# MCP Registration Assistant

A local, fictional-data portfolio prototype that demonstrates how an AI assistant turns natural-language requests into validated registration workflows. Built with Python, FastAPI, FastMCP, Streamlit, OpenAI function calling and CSV storage.

## What it demonstrates

- Register a fictional user with a name, email and date of birth; reject invalid inputs and duplicate emails.
- Retrieve existing registrations through a REST API or MCP tools.
- Use the interactive Streamlit form without an API key, or enable natural-language chat with your own OpenAI key.
- Keep validation and persistence reusable across REST and MCP entry points.

```mermaid
flowchart LR
    U[Streamlit demo or chat] --> A[FastAPI REST API]
    U -. optional .-> L[OpenAI function calling]
    L -. tool selection .-> U
    C[MCP-compatible client] --> M[FastMCP server]
    A --> B[RegistrationManager]
    M --> B
    B --> V[Input validation]
    B --> D[Local CSV storage]
```

The Streamlit app uses REST endpoints, not the MCP wire protocol. An MCP client can use the separate FastMCP server to access the same registration operations independently.

## Quick start

Requires Python 3.10–3.12. The keyless mode and API do not need external model credentials.

```bash
git clone https://github.com/AdvayParab/mcp-registration-assistant.git
cd mcp-registration-assistant
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python api.py
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1` and use `Copy-Item .env.example .env`.

In a second terminal, activate the same virtual environment and run:

```bash
streamlit run app.py --server.address 127.0.0.1
```

- UI: http://127.0.0.1:8501 (choose **Demo (no API key)**).
- REST API docs: http://127.0.0.1:8000/docs.
- Health: http://127.0.0.1:8000/health.

### 60-second keyless demo

1. Register `Demo User`, `demo@example.com`, `1990-01-15`. The UI should confirm success.
2. Submit the same email again; the backend should reject the duplicate.
3. Try an invalid email or a future date of birth; validation should reject the request.
4. Select **List registrations** to confirm the saved fictional record.

### Optional AI chat

Set `OPENAI_API_KEY` in your local `.env` (never commit it). The default model is `gpt-4o-mini`; change `OPENAI_MODEL` if needed. Choose **AI chat** from the sidebar. Example: "Register Demo User with email demo@example.com, DOB 1990-01-15"; then "Show all registrations." Model usage may incur API charges.

### REST API examples

```bash
curl -X POST http://127.0.0.1:8000/add_registration \
  -H 'Content-Type: application/json' \
  -d '{"name":"Demo User","email":"demo@example.com","dob":"1990-01-15"}'
curl http://127.0.0.1:8000/get_all_registrations
```

The API returns a structured JSON result. Success returns HTTP 201; invalid data returns 400; duplicate emails return 409; missing or non-string fields return 422.

### Native MCP endpoint

Stop the REST server first (both entry points default to port 8000), then run `python main.py`. Connect an MCP client via streamable HTTP at `http://127.0.0.1:8000/mcp`. Tools: `add_registration(name, email, dob)` and `get_all_registration()`.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests use disposable synthetic registrations, not any existing CSV or OpenAI key.

## Project structure

- `app.py` – Streamlit keyless demo and optional model tool calling
- `api.py` – FastAPI routes
- `main.py` – Native FastMCP server
- `manager.py`, `validator.py` – Shared persistence and validation logic
- `tools/` – MCP tool handlers
- `tests/` – Automated registration and API tests

## Scope and data handling

This is a local proof of concept, not a production identity system. Use fictional data only. There is no authentication or multi-user isolation; the CSV storage is not suitable for concurrent production writes. Bind the servers to localhost only. `user_registrations.csv` is created locally and ignored by Git; `REGISTRATION_FILE` can point to a different local file. Never submit real personal information or commit data/API keys.
