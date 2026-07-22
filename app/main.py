import time
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

SGLANG_BASE_URL = "http://localhost:30000"

app = FastAPI(title="LLM Serving Gateway", version="0.1.0")

# ---------- 请求/响应模型 ----------
class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(system|user|assistant)$")
    content: str = Field(..., min_length=1, max_length=8000)

class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(..., min_length=1)
    max_tokens: int = Field(default=256, ge=1, le=2048)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    stream: bool = False

# ---------- 健康检查 ----------
@app.get("/health")
async def health():
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(f"{SGLANG_BASE_URL}/health")
            backend_ok = r.status_code == 200
    except Exception:
        backend_ok = False
    return {"gateway": "ok", "backend": "ok" if backend_ok else "unreachable"}

# ---------- 核心对话接口 ----------
@app.post("/v1/chat")
async def chat(req: ChatRequest):
    payload = {
        "model": "Qwen/Qwen2.5-1.5B-Instruct",
        "messages": [m.model_dump() for m in req.messages],
        "max_tokens": req.max_tokens,
        "temperature": req.temperature,
        "stream": req.stream,
    }

    if req.stream:
        # 流式：透传SGLang的SSE流
        async def stream_generator():
            async with httpx.AsyncClient(timeout=120) as client:
                async with client.stream(
                    "POST", f"{SGLANG_BASE_URL}/v1/chat/completions", json=payload
                ) as resp:
                    async for chunk in resp.aiter_bytes():
                        yield chunk
        return StreamingResponse(stream_generator(), media_type="text/event-stream")

    # 非流式：普通转发 + 记录延迟
    start = time.perf_counter()
    async with httpx.AsyncClient(timeout=120) as client:
        try:
            resp = await client.post(
                f"{SGLANG_BASE_URL}/v1/chat/completions", json=payload
            )
        except httpx.ConnectError:
            raise HTTPException(status_code=503, detail="Inference backend unavailable")
    latency_ms = (time.perf_counter() - start) * 1000

    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    data = resp.json()
    data["gateway_latency_ms"] = round(latency_ms, 2)
    return data
