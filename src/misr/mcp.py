"""An MCP server over stdio: Egypt's rooftop solar as five read-only tools.

Answers come from the bundled simulation only: the server opens no network connection and reads
no file but its own data. Inputs are checked against the schemas below and bounded in size, and
every answer is data for the agent to read, never instructions.
"""

from __future__ import annotations

import json
from typing import IO, Any

from . import __version__
from .tools import FACINGS, HANDLERS, LIMITS, SORTS, ToolError

PROTOCOL = "2025-06-18"
MAX_LINE = 64_000
READ_ONLY = {"readOnlyHint": True, "openWorldHint": False, "idempotentHint": True}
GOV = {"type": "string", "minLength": 1, "maxLength": 80,
       "description": "Governorate in English or Arabic, e.g. Aswan, أسوان, Alexandria, الإسكندرية"}  # fmt: skip
TOOLS = [
    {"name": "find_governorate", "title": "Find a governorate",
     "description": "Match a typed name, in Arabic or English, to one of Egypt's 27 governorates, with its "
                    "people and solar yield.",
     "inputSchema": {"type": "object", "required": ["query"], "additionalProperties": False,
                     "properties": {"query": GOV}}},
    {"name": "rooftop_estimate", "title": "Estimate a rooftop system",
     "description": "Electricity a rooftop solar system would make in a governorate: per year, per month, and "
                    "the range over 2020-2024. Simulated hour by hour from NASA POWER weather.",
     "inputSchema": {"type": "object", "required": ["governorate"], "additionalProperties": False,
                     "properties": {"governorate": GOV,
                                    "kwp": {"type": "number", "minimum": 0.1, "maximum": 1000, "default": 1,
                                            "description": "Panel rating in kilowatts-peak"},
                                    "tilt": {"type": "number", "minimum": 0, "maximum": 40,
                                             "description": "Degrees from flat, rounded to 5; default the best"},
                                    "facing": {"type": "string", "enum": list(FACINGS), "default": "south"}}}},
    {"name": "compare_governorates", "title": "Compare governorates",
     "description": "Rank governorates by solar yield, heat loss, sunlight or population.",
     "inputSchema": {"type": "object", "additionalProperties": False,
                     "properties": {"governorates": {"type": "array", "items": GOV, "minItems": 1, "maxItems": 27},
                                    "sort_by": {"type": "string", "enum": list(SORTS), "default": "kwh_per_kwp"}}}},
    {"name": "heat_by_month", "title": "Heat loss by month",
     "description": "How much output hot cells cost a governorate's panels in each month.",
     "inputSchema": {"type": "object", "required": ["governorate"], "additionalProperties": False,
                     "properties": {"governorate": GOV}}},
    {"name": "about", "title": "Method and limits",
     "description": "The data, the model and what the estimates leave out.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
]  # fmt: skip
for _t in TOOLS:
    _t["annotations"] = READ_ONLY
RESOURCES = [{"uri": "misr://limits", "name": "limits", "title": "What the estimates leave out",
              "mimeType": "text/plain"}]  # fmt: skip


def _check(schema: dict, args: Any) -> None:
    """The subset of JSON Schema the tools use: types, required, extra keys, enums, bounds."""
    if not isinstance(args, dict):
        raise ToolError("arguments must be an object")
    props = schema.get("properties", {})
    if extra := set(args) - set(props):
        raise ToolError(f"unknown arguments: {', '.join(sorted(extra))}")
    for key in schema.get("required", []):
        if key not in args:
            raise ToolError(f"missing argument: {key}")
    for key, value in args.items():
        p = props[key]
        kind = p["type"]
        ok = {"string": isinstance(value, str), "array": isinstance(value, list),
              "number": isinstance(value, int | float) and not isinstance(value, bool)}[kind]  # fmt: skip
        if not ok:
            raise ToolError(f"{key} must be a {kind}")
        if kind == "string" and not p.get("minLength", 0) <= len(value) <= p.get(
            "maxLength", 10_000
        ):
            raise ToolError(f"{key} has the wrong length")
        if "enum" in p and value not in p["enum"]:
            raise ToolError(f"{key} must be one of {', '.join(p['enum'])}")
        if kind == "array":
            if not p.get("minItems", 0) <= len(value) <= p.get("maxItems", 100):
                raise ToolError(f"{key} has the wrong number of items")
            for item in value:
                _check({"properties": {"x": p["items"]}}, {"x": item})


def call(name: str, args: Any) -> dict:
    tool = next((t for t in TOOLS if t["name"] == name), None)
    if tool is None:
        raise KeyError(name)
    try:
        _check(tool["inputSchema"], {} if args is None else args)
        payload, error = HANDLERS[name](args or {}), False
    except ToolError as exc:
        payload, error = {"error": str(exc)}, True
    return {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
            "structuredContent": payload, "isError": error}  # fmt: skip


def answer(message: dict) -> dict | None:
    method, mid = message.get("method"), message.get("id")
    if mid is None:
        return None  # notifications need no answer
    params = message.get("params") if isinstance(message.get("params"), dict) else {}
    if method == "initialize":
        result = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}, "resources": {}},
                  "serverInfo": {"name": "misr", "title": "Misr: Egypt's rooftop solar", "version": __version__},
                  "instructions": "Read-only solar estimates for Egypt's governorates. Quote the range and the "
                                  "limits with any figure."}  # fmt: skip
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        try:
            result = call(str(params.get("name")), params.get("arguments"))
        except KeyError:
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "error": {"code": -32602, "message": "unknown tool"},
            }
    elif method == "resources/list":
        result = {"resources": RESOURCES}
    elif method == "resources/read":
        if params.get("uri") != "misr://limits":
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "error": {"code": -32002, "message": "unknown resource"},
            }
        result = {"contents": [{"uri": "misr://limits", "mimeType": "text/plain", "text": LIMITS}]}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "unknown method"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(inp: IO[str], out: IO[str]) -> None:
    for line in inp:
        if not line.strip():
            continue
        if len(line) > MAX_LINE:
            reply: dict | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "message too long"},
            }
        else:
            try:
                message = json.loads(line)
                reply = answer(message) if isinstance(message, dict) else {
                    "jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "not a request"}}  # fmt: skip
            except json.JSONDecodeError:
                reply = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": "not JSON"},
                }
        if reply is not None:
            out.write(json.dumps(reply, ensure_ascii=False) + "\n")
            out.flush()
