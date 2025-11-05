# Not used
import os
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
app = FastAPI()

# Read config from .env (with sensible defaults)
BASE_URL = os.getenv("OLLAMA_BASE_URL", os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1"))
API_KEY  = os.getenv("OPENAI_API_KEY", "not-needed")  # OpenAI SDK requires a non-empty key
MODEL    = os.getenv("OLLAMA_MODEL", "llama3.2:latest")

@app.get("/api")
def idea():
    client = OpenAI(base_url=BASE_URL, api_key=API_KEY)

    prompt = [{
        "role": "user",
        "content": (
            "Reply with a new business idea for AI Agents, "
            "formatted with headings, sub-headings and bullet points"
        )
    }]

    stream = client.chat.completions.create(
        model=MODEL,
        messages=prompt,
        stream=True,
    )

    def event_stream():
        for chunk in stream:
            text = getattr(chunk.choices[0].delta, "content", None)
            if text:
                # SSE format: "data: ...\n\n"
                for line in text.split("\n"):
                    yield f"data: {line}\n"
                yield "\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
