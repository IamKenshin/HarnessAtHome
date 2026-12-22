import httpx, json

tools = [{"type": "function", "function": {
    "name": "get_time", "description": "Get the current local date and time.",
    "parameters": {"type": "object", "properties": {}}}}]
r = httpx.post("http://127.0.0.1:8080/v1/chat/completions", timeout=None, json={
    "messages": [
        {"role": "system", "content": "For the current date or time, always call get_time. Never guess it."},
        {"role": "user", "content": "What time is it?"}],
    "tools": tools})
print(json.dumps(r.json()["choices"][0]["message"], indent=2))