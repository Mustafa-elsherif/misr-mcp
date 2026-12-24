"""Record a real conversation with the server for the page: docs/site/session.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from misr import mcp  # noqa: E402

STEPS = [
    ("The agent connects", "initialize", {"protocolVersion": mcp.PROTOCOL, "capabilities": {}, "clientInfo": {"name": "any-agent", "version": "1"}}),
    ("A question in Arabic: three kilowatts in Aswan", "tools/call", {"name": "rooftop_estimate", "arguments": {"governorate": "أسوان", "kwp": 3}}),
    ("A misspelt name still finds its governorate", "tools/call", {"name": "find_governorate", "arguments": {"query": "Alexandrya"}}),
    ("A roof facing west, in Cairo", "tools/call", {"name": "rooftop_estimate", "arguments": {"governorate": "Cairo", "facing": "west", "tilt": 15}}),
    ("A bad argument comes back as an error the agent can read", "tools/call", {"name": "rooftop_estimate", "arguments": {"governorate": "Giza", "kwp": -5}}),
    ("A place that is not a governorate gets suggestions, not a guess", "tools/call", {"name": "heat_by_month", "arguments": {"governorate": "Atlantis"}}),
]  # fmt: skip


def main() -> None:
    out = []
    for i, (title, method, params) in enumerate(STEPS, 1):
        request = {"jsonrpc": "2.0", "id": i, "method": method, "params": params}
        reply = mcp.answer(request)
        if reply and "result" in reply and "content" in reply["result"]:
            reply = {
                **reply,
                "result": {k: v for k, v in reply["result"].items() if k != "content"},
            }
        out.append({"title": title, "request": request, "reply": reply})
    (ROOT / "docs/site/session.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1) + "\n"
    )
    print(len(out), "steps")


if __name__ == "__main__":
    main()
