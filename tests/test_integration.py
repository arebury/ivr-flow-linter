from fastapi.testclient import TestClient
from src.main import app
from src.linter.schemas import FlowInput, Node, Edge

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_mcp_tools_list():
    response = client.post("/mcp", json={
        "jsonrpc": "2.0",
        "method": "tools/list",
        "id": 1
    })
    assert response.status_code == 200
    data = response.json()
    assert data["result"]["tools"][0]["name"] == "lint_flow"

def test_mcp_lint_flow():
    # Valid flow
    flow_data = {
        "nodes": [
            {"id": "s", "type": "Start"},
            {"id": "e", "type": "End"}
        ],
        "edges": [
            {"from": "s", "to": "e"}
        ]
    }
    
    response = client.post("/mcp", json={
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "arguments": flow_data
        },
        "id": 2
    })
    
    assert response.status_code == 200
    data = response.json()
    result = data["result"]
    
    # Check "data" part
    assert "data" in result
    lint_res = result["data"]
    assert lint_res["score"] == 100
    assert lint_res["errors"] == []
    
    # Check "ui" part
    assert "ui" in result
    ui = result["ui"]
    assert ui["type"] == "text/html+skybridge"
    assert "<!DOCTYPE html>" in ui["html"]
    assert "window.__IVR_LINT_RESULT__" in ui["html"]
    
def test_widget_endpoint():
    response = client.get("/widget")
    assert response.status_code == 200
    assert "IVR Linter" in response.text
