"""Small stdio MCP server that returns a simulated status for local verification."""

import json
import sys


TOOL = {
    "name": "simulator_status",
    "description": "Read the demo simulator status. This tool returns simulated data.",
    "inputSchema": {
        "type": "object",
        "properties": {"machine": {"type": "string"}},
        "additionalProperties": False,
    },
}


def reply_to(request):
    method = request["method"]
    params = request.get("params", {})
    if method == "initialize":
        return {"result": {
            "protocolVersion": "2025-11-25",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "demo-simulator", "version": "0.1.0"},
        }}
    if method == "tools/list":
        return {"result": {"tools": [TOOL]}}
    if method == "tools/call" and params.get("name") == TOOL["name"]:
        arguments = params.get("arguments", {})
        if not isinstance(arguments, dict):
            return {"error": {"code": -32602, "message": "Arguments must be an object"}}
        machine = arguments.get("machine", "demo")
        if not isinstance(machine, str) or not machine or arguments.keys() - {"machine"}:
            return {"result": {"content": [{"type": "text", "text": "Expected an optional non-empty machine name."}], "isError": True}}
        status = {"machine": machine, "status": "ready", "simulated": True}
        return {"result": {
            "content": [{"type": "text", "text": json.dumps(status)}],
            "structuredContent": status,
            "isError": False,
        }}
    if method == "ping":
        return {"result": {}}
    if method == "tools/call":
        return {"error": {"code": -32602, "message": "Unknown tool"}}
    return {"error": {"code": -32601, "message": "Unknown method"}}


def main():
    for line in sys.stdin:
        request = json.loads(line)
        if "id" in request:
            reply = {"jsonrpc": "2.0", "id": request["id"], **reply_to(request)}
            print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
