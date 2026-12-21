import httpx

while True:
    text = input("you> ").strip()
    if text in {"quit", "exit"}:
        break
    if not text:
        continue
    r = httpx.post("http://127.0.0.1:8000/chat", json={"message": text}, timeout=None)
    r.raise_for_status()
    print("bot>", r.json()["reply"])
