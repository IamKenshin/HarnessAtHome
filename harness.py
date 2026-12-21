import json
from datetime import datetime
from pathlib import Path
from calendar_tool import get_events, get_free_time

import httpx

LLM_URL = "http://127.0.0.1:8080/v1/chat/completions"
WORKSPACE = Path("workspace").resolve()
MAX_STEPS = 8


def get_time():
    return datetime.now().isoformat(timespec="minutes")

def list_files():
    names = sorted(p.name for p in WORKSPACE.iterdir()
                   if p.is_file() and not p.name.startswith('.'))
    return "\n".join(names) or "The workspace is empty."


def read_file(name):
    path = (WORKSPACE / name).resolve()
    if not path.is_relative_to(WORKSPACE):
        return "Error: that file is outside the workspace."
    return path.read_text()[:4000]


def tool(fn, description, **params):
    return {"type": "function", "function": {
        "name": fn.__name__, "description": description,
        "parameters": {"type": "object",
                       "properties": {k: {"type": "string", "description": v}
                                      for k, v in params.items()},
                       "required": list(params)}}}


FUNCTIONS = {f.__name__: f for f in (get_time, read_file, list_files, get_events, get_free_time)}
TOOLS = [
    tool(get_time, "Get the current local date and time."),
    tool(list_files, "Get all files in the workspace"),
    tool(read_file, "Read a text file from the workspace.", name="File name"),
    tool(get_events, "Get calendar events for one day. Call get_time first if you need to know the current date.", day="Date as YYYY-MM-DD"),
    tool(get_free_time, "Get free time slots between 9:00 and 17:00 on one day.", day="Date as YYYY-MM-DD"),
]


def run_tool(call):
    name = call["function"]["name"]
    try:
        args = json.loads(call["function"]["arguments"] or "{}")
        print(f"  [tool] {name}({args})")
        return str(FUNCTIONS[name](**args))
    except Exception as e:  # the model sees the error and can retry
        return f"Error: {type(e).__name__}: {e}"

def trim(messages, max_chars=16000):
    system, rest = messages[:1], messages[1:]
    starts = [i for i, m in enumerate(rest) if m["role"] == "user"]
    if not starts:
        return messages
    for i in starts:  # oldest first
        if len(json.dumps(rest[i:])) <= max_chars:
            return system + rest[i:]
    return system + rest[starts[-1]:]  # always keep the latest exchange

def agent(messages):
    for _ in range(MAX_STEPS):
        r = httpx.post(LLM_URL, json={"messages": messages, "tools": TOOLS},
                       timeout=None)
        r.raise_for_status()
        msg = r.json()["choices"][0]["message"]
        messages.append(msg)
        if not msg.get("tool_calls"):
            return msg["content"]
        for call in msg["tool_calls"]:
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": run_tool(call)})
    return "Stopped: too many steps."


if __name__ == "__main__":
    WORKSPACE.mkdir(exist_ok=True)
    history = [{"role": "system", "content": "You are a helpful, concise assistant."}]
    while True:
        text = input("you> ").strip()
        if text in {"quit", "exit"}:
            break
        if text:
            history.append({"role": "user", "content": text})
            history = trim(history)
            print("bot>", agent(history))
