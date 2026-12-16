import asyncio
import json
import sys
from pathlib import Path
import uvicorn

# Ensure the project root is on the import path so `src` can be resolved
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi import FastAPI, Request, Depends, Header, HTTPException, BackgroundTasks

from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from src.streaming_api.config import settings
from src.streaming_api.services.llm_service import streaming_llm_service, llm_with_retry
from src.streaming_api.security import verify_api_key
from src.streaming_api.rate_limiter import rate_limiter
from src.streaming_api.models import ChatRequest, ChatResponse

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
)

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

idempotency_store: dict[str, ChatResponse] = {}


def save_chat_response(message: str, answer: str):
    """Save chat response.
    Stores the chat response in the idempotency store keyed by the message.
    """
    with open(BASE_DIR / "chat_responses.txt", "a") as f:
        f.write(
            json.dumps({"message": message, "answer": answer}, ensure_ascii=False)
            + "\n"
        )


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"app_name": settings.app_name, "environment": settings.environment},
    )


@app.get("/health")
async def health():
    """Health check endpoint.

    Returns:
        dict: A dictionary containing the health status, environment, and model information.
    """
    return {
        "status": "healthy",
        "environment": settings.environment,
        "model": settings.llm_model,
    }


# --------------------------------------------------
# NORMAL CHAT API
# --------------------------------------------------


@app.post("/v1/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    # Authentication happens before our main logic.
    api_key: str = Depends(verify_api_key),
    # Optional idempotency key.
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    """
    Normal non-streaming AI endpoint.
    """

    # Protect the API from too many requests.
    rate_limiter(api_key)

    # --------------------------------------------------
    # IDEMPOTENCY
    # --------------------------------------------------

    # If we already processed this request,
    # return the old result instead of doing the work again.
    if idempotency_key and idempotency_key in idempotency_store:
        stored = idempotency_store[idempotency_key]

        return ChatResponse(answer=stored.answer, model=stored.model, cached=True)

    # --------------------------------------------------
    # RETRY + TIMEOUT
    # --------------------------------------------------

    try:

        # Allow maximum 8 seconds for the LLM operation.
        answer = await asyncio.wait_for(
            llm_with_retry(message=request.message, temperature=request.temperature),
            timeout=8,
        )

    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="LLM request timed out")

    except Exception as error:
        raise HTTPException(status_code=503, detail=f"LLM service failed: {error}")

    # Build our typed response.
    response = ChatResponse(answer=answer, model=settings.llm_model, cached=False)

    # Save result if an idempotency key was supplied.
    if idempotency_key:
        idempotency_store[idempotency_key] = response

    # Save logs after sending the response.
    background_tasks.add_task(save_chat_response, request.message, answer)

    return response


# --------------------------------------------------
# STREAMING CHAT API
# --------------------------------------------------


@app.post("/v1/chat/stream")
async def stream_chat(request: ChatRequest, api_key: str = Depends(verify_api_key)):
    """
    Stream AI output using Server-Sent Events (SSE).
    """

    # Apply the same simple rate limiting.
    rate_limiter(api_key)

    return StreamingResponse(
        streaming_llm_service(request.message),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8001, reload=True)
