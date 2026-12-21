import httpx

call = {"id": "abc", "type": "function",
        "function": {"name": "read_file", "arguments": '{"name": "todo.txt"}'}}
messages = [
    {"role": "user", "content": "What's on my todo list?"},
    {"role": "assistant", "content": "", "tool_calls": [call]},
    {"role": "tool", "tool_call_id": "abc", "content": "BANANA-123"},
]
tools = [{"type": "function", "function": {
    "name": "read_file", "description": "Read a file.",
    "parameters": {"type": "object",
                   "properties": {"name": {"type": "string"}}}}}]

r = httpx.post("http://127.0.0.1:8080/apply-template",
               json={"messages": messages, "tools": tools})
print(r.text)