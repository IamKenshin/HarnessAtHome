import sqlite3

import httpx
from fastapi import FastAPI
from pydantic import BaseModel
from harness import agent, trim

LLM_URL = "http://127.0.0.1:8080/v1/chat/completions"  # llama-server
SYSTEM = "You are a helpful, concise assistant."


def reply(session: str, text: str) -> str:
    con = sqlite3.connect("chat.db")
    con.execute("CREATE TABLE IF NOT EXISTS messages "
                "(id INTEGER PRIMARY KEY, session TEXT, role TEXT, content TEXT)")
    rows = con.execute("SELECT role, content FROM messages WHERE session = ? "
                       "ORDER BY id DESC LIMIT 20", (session,)).fetchall()
    history = [{"role": r, "content": c} for r, c in reversed(rows)]
    while history and sum(len(m["content"]) for m in history) > 8000:
        history.pop(0)  # drop the oldest message
    messages = [{"role": "system", "content": SYSTEM}, *history,
                {"role": "user", "content": text}]
    messages = trim(messages)
    answer = agent(messages)
    with con:  # commits both rows together
        con.executemany("INSERT INTO messages (session, role, content) VALUES (?, ?, ?)",
                        [(session, "user", text), (session, "assistant", answer)])
    con.close()
    return answer


app = FastAPI()


class Message(BaseModel):
    message: str
    session: str = "default"


@app.post("/chat")
def chat_endpoint(m: Message):
    return {"reply": reply(m.session, m.message)}
