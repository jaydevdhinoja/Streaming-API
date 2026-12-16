import time
from fastapi import HTTPException, Depends

from .config import settings

request_history: dict[str, list[float]] = {}

RATE_LIMIT = settings.rate_limit
TIME_WINDOW = settings.rate_window_seconds


def rate_limiter(client_id: str):
    """Rate limiter function to control the number of requests per client."""

    now = time.time()
    if client_id not in request_history:
        request_history[client_id] = []
    request_history[client_id] = [
        timestamp
        for timestamp in request_history[client_id]
        if now - timestamp < TIME_WINDOW
    ]
    if len(request_history[client_id]) >= RATE_LIMIT:
        raise HTTPException(
            status_code=429, detail="Too many requests. Please try again later."
        )
    request_history[client_id].append(now)
