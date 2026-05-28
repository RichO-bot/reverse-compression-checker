"""Minimal stdio MCP server for agent-driven reverse-compression review."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from .checker import scan


PROTOCOL_VERSION = "2025-03-26"
TOOL_NAME = "scan_candidates"


def tool_definition() -> dict[str, object]:
    return {
        "name": TOOL_NAME,
        "description": (
            "Find deterministic reverse-compression review candidates in Traditional "
            "Chinese prose. Treat findings as leads; the calling model must decide "
            "whether each passage is bloated or information-dense."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to review."},
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    }


def review_contract() -> dict[str, object]:
    return {
        "purpose": "Candidates are not automatic quality judgments.",
        "classifications": [
            "compression_needed",
            "information_dense_keep",
            "readability_only",
            "insufficient_context",
        ],
        "required_reasoning": [
            "Identify what information would be lost if the passage were shortened.",
            "Distinguish abstract padding from necessary evidence, causality, or calculation.",
            "Propose an edit only when it preserves the material information.",
        ],
    }


def handle_request(request: object, initialized: bool) -> tuple[dict[str, Any] | None, bool]:
    if not isinstance(request, dict):
        return error(None, -32600, "Invalid Request"), initialized
    request_id = request.get("id")
    method = request.get("method")

    if request.get("jsonrpc") != "2.0" or not isinstance(method, str):
        return error(request_id, -32600, "Invalid Request"), initialized

    if method == "initialize":
        if initialized:
            return error(request_id, -32600, "Server already initialized"), initialized
        return result(
            request_id,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "reverse-compression-checker", "version": "0.2.0"},
                "instructions": "Call scan_candidates, then make a semantic judgment for each candidate.",
            },
        ), True

    if method == "notifications/initialized":
        return None, initialized

    if method == "ping":
        return result(request_id, {}), initialized

    if not initialized:
        return error(request_id, -32002, "Server not initialized"), initialized

    if method == "tools/list":
        return result(request_id, {"tools": [tool_definition()]}), initialized

    if method == "tools/call":
        return call_tool(request_id, request.get("params")), initialized

    return error(request_id, -32601, "Method not found"), initialized


def call_tool(request_id: object, params: object) -> dict[str, Any]:
    if not isinstance(params, dict) or params.get("name") != TOOL_NAME:
        return error(request_id, -32602, "Unknown tool")
    arguments = params.get("arguments")
    if not isinstance(arguments, dict) or not isinstance(arguments.get("text"), str):
        return error(request_id, -32602, "scan_candidates requires string argument: text")

    payload = {
        "scan_result": scan(arguments["text"]).to_dict(),
        "review_contract": review_contract(),
    }
    return result(
        request_id,
        {
            "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
            "structuredContent": payload,
        },
    )


def result(request_id: object, value: object) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": value}


def error(request_id: object, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def serve(stdin: TextIO, stdout: TextIO) -> None:
    initialized = False
    for line in stdin:
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            response = error(None, -32700, "Parse error")
        else:
            response, initialized = handle_request(request, initialized)
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()


def main() -> int:
    serve(sys.stdin, sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
