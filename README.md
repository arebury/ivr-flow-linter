# IVR Flow Linter

![Build Status](https://github.com/rafareses/ivr-flow-linter/actions/workflows/ci.yml/badge.svg)
![Python Version](https://img.shields.io/badge/python-3.11-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

**Deterministic IVR Flow Linter via MCP + ChatGPT Skybridge Widget**

A Model Context Protocol (MCP) server that validates IVR flows (JSON) providing a score, error detection (unreachable nodes, dead ends), and suggested fixes. Includes a Skybridge-pattern HTML widget for visualizing results directly in ChatGPT.

[Demo Video](https://github.com/rafareses/ivr-flow-linter/raw/main/demo_video.mp4) *(Placeholder link)*

## Features

- **Strict Validations**: Unreachable nodes, dead ends, missing fallbacks, undefined variables.
- **Best Practices**: Warning on long prompts, multiple questions, and irreversible actions without confirmation.
- **Idempotency**: Consistent results via flow hashing.
- **Skybridge Widget**: Interactive HTML/JS visualization with zero external dependencies.
- **MCP Compatible**: Works with both ChatGPT Actions and Claude Desktop.

## Architecture

- **Server**: FastAPI with JSON-RPC 2.0 (`/mcp`)
- **Linter**: Pure Python deterministic engine
- **Widget**: Inline HTML injection (text/html+skybridge)

## Local Development

### Prerequisites
- Python 3.9+
- git

### Setup
```bash
# Clone
git clone https://github.com/rafareses/ivr-flow-linter.git
cd ivr-flow-linter

# Virtual Environment
python -m venv venv
source venv/bin/activate

# Install
pip install -r requirements.txt

# Run Server
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```
Visit `http://localhost:8000/demo` for an interactive simulator.

### Running Tests
```bash
pytest tests/
```

## Deployment (Render)

This project includes a `render.yaml` for 1-click deployment on Render.

1. Create a new **Web Service** on [Render](https://render.com).
2. Connect your GitHub repository.
3. Select "Python 3" runtime.
4. **Build Command**: `pip install -r requirements.txt`
5. **Start Command**: `uvicorn src.main:app --host 0.0.0.0 --port $PORT`

## Connecting to ChatGPT

You can use this as a Custom Action (GPT).

1. Deploy the service to a public URL (e.g., `https://your-app.onrender.com`).
2. Create a new GPT in ChatGPT.
3. In **Configure** -> **Actions**, import from URL -> `https://your-app.onrender.com/openapi.yaml`.
4. Test by providing an example JSON flow.

## Connecting to Claude (Desktop)

Add the server to your Claude Desktop configuration (`claude_desktop_config.json`):

**Local:**
```json
{
  "mcpServers": {
    "ivr-linter": {
      "command": "uvicorn",
      "args": ["src.main:app", "--port", "8000"],
      "cwd": "/absolute/path/to/ivr-flow-linter"
    }
  }
}
```

**Remote (via Stdio Wrapper - Advanced):**
(Typically Claude Desktop connects to local processes. For remote MCP, use a local bridge or simple local-proxy).

## Examples

See `/examples` directory for 10 sample flows (5 valid, 5 invalid) including:
- `valid_basic.json`: Simple greeting
- `valid_payment.json`: Transaction flow
- `invalid_unreachable.json`: Disconnected nodes
- `invalid_dead_end.json`: Stuck user path
