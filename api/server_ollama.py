import os
import json
import requests
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

# Load .env (if present)
load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY")  # optional, if your Ollama requires auth
MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3.2:latest")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next dev origin
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


def call_ollama_stream(prompt: str, model: str = MODEL_NAME):
    """
    Call Ollama /api/generate with streaming enabled and yield SSE chunks.
    This generator yields SSE-formatted text: 'data: <text>\\n\\n'
    It tries to handle common Ollama streaming formats; falls back to raw lines.
    """
    url = f"{OLLAMA_URL}/api/generate?stream=true"
    headers = {"Content-Type": "application/json"}
    if OLLAMA_API_KEY:
        headers["Authorization"] = f"Bearer {OLLAMA_API_KEY}"

    payload = {
        "model": model,
        "prompt": prompt,
        # optional generation params
        "max_tokens": 512,
        "temperature": 0.7,
    }

    with requests.post(url, headers=headers, json=payload, stream=True) as resp:
        resp.raise_for_status()
        # iterate over byte chunks / lines
        for raw_line in resp.iter_lines(decode_unicode=True):
            if not raw_line:
                continue
            line = raw_line.strip()
            # Ollama often sends JSON objects per line when streaming; try to parse
            try:
                obj = json.loads(line)
                # Try a few common shapes to extract generated text
                text = None

                # --- NEW: prefer Ollama's "response" field ---
                if isinstance(obj, dict) and "response" in obj:
                    text = obj.get("response")
                # --- fallback to other known formats ---
                if not text and isinstance(obj, dict):
                    # shape: { "text": "..." }
                    text = obj.get("text")
                    # shape: {"choices":[{"delta":{"content":"..."}}]}
                    if not text and "choices" in obj:
                        try:
                            ch = obj["choices"][0]
                            if isinstance(ch, dict):
                                # new delta format
                                delta = ch.get("delta") or {}
                                text = delta.get("content") or text
                                # older shape message -> content
                                if not text and "message" in ch:
                                    msg = ch["message"]
                                    if isinstance(msg, dict):
                                        text = msg.get("content")
                        except Exception:
                            text = None

                # Emit SSE events for non-empty text chunks
                if text:
                    # Preserve newlines as separate SSE data events
                    for part in text.split("\n"):
                        if part != "":
                            yield f"data: {part}\n"
                    yield "\n"

                # If the Ollama JSON signals completion, break the stream
                if isinstance(obj, dict) and obj.get("done") is True:
                    break

                # fallback: send raw JSON line if we couldn't extract text
                if not text:
                    yield f"data: {line}\n\n"

            except json.JSONDecodeError:
                # Not JSON — send raw text
                # Some servers send raw text chunks
                yield f"data: {line}\n\n"


@app.get("/api")
def idea():
    """
    Returns an SSE stream with a generated business idea for AI Agents.
    """
    prompt = (
        "Reply with a new business idea for AI Agents, formatted with headings, "
        "sub-headings and bullet points."
    )
    return StreamingResponse(call_ollama_stream(prompt), media_type="text/event-stream")