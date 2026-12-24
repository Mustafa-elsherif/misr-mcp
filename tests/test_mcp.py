import io
import json
import subprocess
import sys

import pytest

from misr import mcp


def rpc(method, params=None, mid=1):
    m = {"jsonrpc": "2.0", "id": mid, "method": method}
    if params is not None:
        m["params"] = params
    return mcp.answer(m)


def tool(name, args):
    return rpc("tools/call", {"name": name, "arguments": args})["result"]


def test_handshake_and_listing():
    init = rpc("initialize", {"protocolVersion": mcp.PROTOCOL, "capabilities": {}})["result"]
    assert init["protocolVersion"] == mcp.PROTOCOL and "tools" in init["capabilities"]
    names = [t["name"] for t in rpc("tools/list")["result"]["tools"]]
    assert names == [
        "find_governorate",
        "rooftop_estimate",
        "compare_governorates",
        "heat_by_month",
        "about",
    ]
    assert all(t["annotations"]["readOnlyHint"] for t in rpc("tools/list")["result"]["tools"])
    assert rpc("ping")["result"] == {}
    assert mcp.answer({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_estimate_answers_with_structured_content_and_limits():
    r = tool("rooftop_estimate", {"governorate": "أسوان", "kwp": 3})
    assert not r["isError"]
    s = r["structuredContent"]
    assert s["governorate"] == "Aswan" and s["kwp"] == 3
    assert s["kwh_per_year_range"][0] <= s["kwh_per_year"] <= s["kwh_per_year_range"][1]
    assert abs(sum(s["kwh_by_month"].values()) - s["kwh_per_year"]) < 3 * 12
    assert "Not a quote" in s["limits"]
    assert json.loads(r["content"][0]["text"]) == s


def test_settings_change_the_estimate():
    best = tool("rooftop_estimate", {"governorate": "Cairo"})["structuredContent"]
    west = tool("rooftop_estimate", {"governorate": "Cairo", "facing": "west", "tilt": 25})[
        "structuredContent"
    ]
    flat = tool("rooftop_estimate", {"governorate": "Cairo", "tilt": 2})["structuredContent"]
    assert west["kwh_per_year"] < flat["kwh_per_year"] < best["kwh_per_year"]
    assert flat["facing"] == "flat" and flat["tilt"] == 0


@pytest.mark.parametrize("args", [
    {"governorate": "Atlantis"}, {"governorate": ""}, {"governorate": "x" * 81}, {"governorate": 5},
    {"governorate": "Aswan", "kwp": 0}, {"governorate": "Aswan", "kwp": 1e9}, {"governorate": "Aswan", "kwp": True},
    {"governorate": "Aswan", "kwp": float("nan")}, {"governorate": "Aswan", "tilt": 90},
    {"governorate": "Aswan", "facing": "north"}, {"governorate": "Aswan", "shell": "rm -rf /"}, {},
])  # fmt: skip
def test_bad_arguments_are_errors_the_agent_can_read(args):
    r = tool("rooftop_estimate", args)
    assert r["isError"] and r["structuredContent"]["error"]


def test_unknown_names_suggest_instead_of_guessing():
    r = tool("find_governorate", {"query": "Aswaan"})
    assert not r["isError"] and r["structuredContent"]["name"] == "Aswan"
    r = tool("find_governorate", {"query": "Narnia"})
    assert r["isError"] and "did you mean" in r["structuredContent"]["error"]


def test_compare_and_heat():
    rows = tool("compare_governorates", {"sort_by": "heat_loss"})["structuredContent"][
        "governorates"
    ]
    assert len(rows) == 27 and rows[0]["heat_loss_percent"] >= rows[-1]["heat_loss_percent"]
    two = tool("compare_governorates", {"governorates": ["Cairo", "القاهرة", "Aswan"]})[
        "structuredContent"
    ]
    assert [g["name"] for g in two["governorates"]] == ["Aswan", "Al Qahirah"]
    assert tool("compare_governorates", {"governorates": []})["isError"]
    assert tool("compare_governorates", {"governorates": ["Aswan"] * 28})["isError"]
    heat = tool("heat_by_month", {"governorate": "Aswan"})["structuredContent"]
    months = heat["heat_loss_percent_by_month"]
    assert max(months, key=months.get) in ("Jun", "Jul", "Aug") and min(months, key=months.get) in (
        "Dec",
        "Jan",
    )
    assert len(heat["heat_loss_percent_by_month"]) == 12


def test_unknown_tools_methods_and_resources():
    assert rpc("tools/call", {"name": "shell", "arguments": {}})["error"]["code"] == -32602
    assert rpc("sampling/createMessage")["error"]["code"] == -32601
    assert rpc("resources/read", {"uri": "file:///etc/passwd"})["error"]["code"] == -32002
    assert (
        "Not a quote"
        in rpc("resources/read", {"uri": "misr://limits"})["result"]["contents"][0]["text"]
    )


def test_serve_survives_garbage():
    lines = ["not json", "[1, 2]", "x" * (mcp.MAX_LINE + 10), "",
             json.dumps({"jsonrpc": "2.0", "id": 7, "method": "ping"})]  # fmt: skip
    out = io.StringIO()
    mcp.serve(io.StringIO("\n".join(lines) + "\n"), out)
    replies = [json.loads(x) for x in out.getvalue().splitlines()]
    assert [r.get("error", {}).get("code") for r in replies] == [-32700, -32600, -32600, None]
    assert replies[-1]["id"] == 7


def test_the_installed_command_speaks_mcp():
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": mcp.PROTOCOL}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "rooftop_estimate", "arguments": {"governorate": "Luxor"}}}]  # fmt: skip
    done = subprocess.run([sys.executable, "-m", "misr.cli", "serve"], input="\n".join(map(json.dumps, msgs)) + "\n",
                          capture_output=True, text=True, timeout=60, check=True)  # fmt: skip
    replies = [json.loads(x) for x in done.stdout.splitlines()]
    assert [r["id"] for r in replies] == [1, 2]
    assert replies[1]["result"]["structuredContent"]["governorate"] == "Luxor"
