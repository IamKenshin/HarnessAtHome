import json
import os
from dotenv import load_dotenv
from datetime import datetime
from pathlib import Path
from calendar_tool import get_events, get_free_time

import httpx

load_dotenv()

LLM_URL = os.environ.get("LLM_URL")
# LLM_URL = "http://127.0.0.1:8080/v1/chat/completions"
WORKSPACE = Path(os.environ.get("WORKSPACE", "workspace")).resolve()
MAX_STEPS = 20
MAX_WRITE = 100_000

def get_time():
    return datetime.now().isoformat(timespec="minutes")

def list_files(path="."):
    base = (WORKSPACE / path).resolve()
    if not base.is_relative_to(WORKSPACE) or not base.is_dir():
        return "Error: not a folder in the workspace."
    names = sorted(str(p.relative_to(WORKSPACE)) for p in base.rglob("*")
                   if p.is_file() and ".venv" not in p.parts and "__pycache__" not in p.parts)
    return "\n".join(names[:200]) or "(empty)"


def read_file(name):
    path = (WORKSPACE / name).resolve()
    if not path.is_relative_to(WORKSPACE):
        return "Error: that file is outside the workspace."
    text = path.read_text()
    if len(text) > 20000:
        return text[:20000] + "\n[TRUNCATED: the file continues. Do not overwrite it from this.]"
    return text


def write_file(name, content, overwrite="false"):
    path = (WORKSPACE / name).resolve()
    if not path.is_relative_to(WORKSPACE) or path == WORKSPACE:
        return "Error: that path is outside the workspace."
    if len(content) > MAX_WRITE:
        return f"Error: content too large (limit {MAX_WRITE} characters)."
    if path.exists() and overwrite.lower() != "true":
        return "Error: file already exists. Call again with overwrite='true' to replace it."
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"Wrote {len(content)} characters to {path.relative_to(WORKSPACE)}"


def tool(fn, description, **params):
    return {"type": "function", "function": {
        "name": fn.__name__, "description": description,
        "parameters": {"type": "object",
                       "properties": {k: {"type": "string", "description": v}
                                      for k, v in params.items()},
                       "required": list(params)}}}


FUNCTIONS = {f.__name__: f for f in (get_time, read_file, list_files, get_events, get_free_time, write_file)}
TOOLS = [
    tool(get_time, "Get the current local date and time."),
    tool(list_files, "List files in the workspace.", path="Folder, '.' for the workspace root"),
    tool(read_file, "Read a text file from the workspace.", name="File name"),
    tool(write_file, "Write text or code to a file in the workspace. Use a relative path such as 'snake.py'.", name="File path", content="Full file contents", overwrite="'true' to replace an existing file, otherwise 'false'"),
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
