from fastapi import HTTPException, Depends
from fastapi.security import APIKeyHeader

from .config import settings

api_key_header = APIKeyHeader(name="X-API-KEY", auto_error=False)


def verify_api_key(api_key: str = Depends(api_key_header)):
    """Verify the provided API key.

    Args:
        api_key (str, optional): The API key provided in the request header. Defaults to Depends(api_key_header).

    Raises:
        HTTPException: Raised if the API key is invalid.

    Returns:
        str: The verified API key.
    """
    if api_key != settings.api_key:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return api_key
