import yaml
import json
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional, Union

from .linter.engine import lint_flow
from .linter.schemas import FlowInput, MCPResponse
from .widget.renderer import render_widget_html

app = FastAPI(title="IVR Flow Linter")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Schemas ---

class JSONRPCRequest(BaseModel):
    jsonrpc: str = "2.0"
    method: str
    params: Optional[Dict[str, Any]] = None
    id: Optional[Union[str, int]] = None

class JSONRPCResponse(BaseModel):
    jsonrpc: str = "2.0"
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None
    id: Optional[Union[str, int]] = None

# --- Endpoints ---

@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.post("/mcp")
async def handle_mcp(request: JSONRPCRequest):
    if request.method == "tools/list":
        return JSONRPCResponse(
            id=request.id,
            result={
                "tools": [{
                    "name": "lint_flow",
                    "description": "Lint an IVR flow JSON for errors, warnings, and best practices.",
                    "inputSchema": FlowInput.model_json_schema()
                }]
            }
        )
    
    elif request.method == "tools/call":
        if not request.params or "arguments" not in request.params:
             return JSONRPCResponse(
                id=request.id,
                error={"code": -32602, "message": "Missing arguments"}
            )
        
        args = request.params["arguments"]
        
        try:
            # Pydantic validation
            flow_input = FlowInput(**args)
            result = lint_flow(flow_input)
            
            # Generate Widget HTML
            html = render_widget_html(result)
            
            # Construct Response
            # The MCP tool response expects a specific content structure typically,
            # but for OpenAI Apps SDK custom actions, we often return JSON.
            # The requirement is: "lint_flow debe devolver DATA + UI"
            
            response_data = MCPResponse(
                data=result,
                ui={
                    "type": "text/html+skybridge",
                    "html": html
                }
            )
            
            return JSONRPCResponse(
                id=request.id,
                result=response_data.model_dump()
            )

        except Exception as e:
            return JSONRPCResponse(
                id=request.id,
                error={"code": -32603, "message": str(e)}
            )
            
    else:
        return JSONRPCResponse(
            id=request.id,
            error={"code": -32601, "message": "Method not found"}
        )

# --- OpenAI / Plugin Metadata ---

@app.get("/.well-known/ai-plugin.json")
async def plugin_manifest():
    return {
        "schema_version": "v1",
        "name_for_human": "IVR Flow Linter",
        "name_for_model": "ivr_flow_linter",
        "description_for_human": "Lint and validate IVR flows.",
        "description_for_model": "Analyze IVR flow JSON structures for errors and best practices.",
        "auth": {"type": "none"},
        "api": {
            "type": "openapi",
            "url": "https://ivr-flow-linter.onrender.com/openapi.yaml" 
            # Note: The above URL will need to be dynamically determined or hardcoded for Prod
        },
        "logo_url": "https://via.placeholder.com/150",
        "contact_email": "support@example.com",
        "legal_info_url": "http://example.com/legal"
    }

@app.get("/openapi.yaml", include_in_schema=False)
async def openapi_yaml(request: Request):
    # Dynamically generate OpenAPI spec based on the FastAPI app
    # Or serve a static one. For now, generate basic wrapper.
    openapi_schema = app.openapi()
    
    # Customize for OpenAI Actions if needed
    openapi_schema["servers"] = [{"url": str(request.base_url)}]
    
    return Response(content=yaml.dump(openapi_schema), media_type="text/yaml")

# --- Widget Test Endpoint ---
@app.get("/widget")
async def widget_test():
    """Returns the widget with a mock empty result for testing HTML rendering"""
    from .linter.schemas import LintResult, FlowMeta
    mock_result = LintResult(
        flow_hash="mock",
        score=100,
        errors=[],
        warnings=[],
        quick_fixes=[],
        flow_meta=FlowMeta(
            nodes=0,
            edges=0,
            unreachable_count=0,
            dead_end_count=0,
            created_at='now'
        )
    )
    html = render_widget_html(mock_result)
    return HTMLResponse(content=html)

@app.get("/demo")
async def demo_page():
    """Interactive demo page"""
    html = """
<!DOCTYPE html>
<html>
<head>
    <title>IVR Linter Demo (Simulator)</title>
    <style>
        body { font-family: sans-serif; display: flex; height: 100vh; margin: 0; }
        .editor { width: 35%; padding: 20px; border-right: 1px solid #ccc; display: flex; flex-direction: column; }
        .preview { width: 65%; padding: 0; background: #fff; }
        textarea { flex: 1; font-family: monospace; padding: 10px; border: 1px solid #ddd; margin-bottom: 10px; }
        button { padding: 10px; background: #007aff; color: white; border: none; cursor: pointer; border-radius: 4px; }
        h3 { margin-top: 0; }
        .controls { display: flex; gap: 10px; margin-bottom: 10px; }
        iframe { width: 100%; height: 100%; border: none; }
    </style>
</head>
<body>
    <div class="editor">
        <h3>IVR Flow JSON</h3>
        <div class="controls">
            <button onclick="loadBad()">Load Bad Flow</button>
            <button onclick="loadFixed()">Load Fixed Flow</button>
        </div>
        <textarea id="jsonInput"></textarea>
        <button onclick="lint()">Lint & Render</button>
    </div>
    <div class="preview">
        <iframe id="resultFrame"></iframe>
    </div>

    <script>
        const badFlow = {
          "nodes": [
            {"id": "start", "type": "Start"},
            {"id": "welcome", "type": "Speak", "prompt": "Welcome to the broken flow."},
            {"id": "ask_account", "type": "Ask", "prompt": "Please enter your account number."},
            {"id": "check_balance", "type": "SetVar", "vars_used": ["account_num"], "vars_defined": ["balance"]},
            {"id": "dead_end", "type": "Speak", "prompt": "This is a dead end."},
            {"id": "orphan_node", "type": "Speak", "prompt": "I cannot be reached."}
          ],
          "edges": [
            {"from": "start", "to": "welcome"},
            {"from": "welcome", "to": "ask_account"},
            {"from": "ask_account", "to": "check_balance", "label": "success"},
            {"from": "check_balance", "to": "dead_end"}
          ]
        };

        const fixedFlow = {
          "nodes": [
            {"id": "start", "type": "Start"},
            {"id": "welcome", "type": "Speak", "prompt": "Welcome to the fixed flow."},
            {"id": "get_account", "type": "Ask", "prompt": "Please enter your account number.", "vars_defined": ["account_num"]},
            {"id": "check_balance", "type": "SetVar", "vars_used": ["account_num"], "vars_defined": ["balance"]},
            {"id": "goodbye", "type": "Speak", "prompt": "Goodbye."},
            {"id": "end", "type": "End"}
          ],
          "edges": [
            {"from": "start", "to": "welcome"},
            {"from": "welcome", "to": "get_account"},
            {"from": "get_account", "to": "check_balance", "label": "success"},
            {"from": "get_account", "to": "goodbye", "is_fallback": true},
            {"from": "check_balance", "to": "goodbye"},
            {"from": "goodbye", "to": "end"}
          ]
        };

        function loadBad() {
            document.getElementById('jsonInput').value = JSON.stringify(badFlow, null, 2);
        }
        function loadFixed() {
            document.getElementById('jsonInput').value = JSON.stringify(fixedFlow, null, 2);
        }

        async function lint() {
            const json = JSON.parse(document.getElementById('jsonInput').value);
            const res = await fetch('/mcp', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    jsonrpc: '2.0',
                    method: 'tools/call',
                    params: { arguments: json },
                    id: 1
                })
            });
            const data = await res.json();
            const html = data.result.ui.html;
            
            const frame = document.getElementById('resultFrame');
            frame.contentWindow.document.open();
            frame.contentWindow.document.write(html);
            frame.contentWindow.document.close();
        }
        
        loadBad();
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html)
