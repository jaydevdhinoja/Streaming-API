import asyncio


async def dummy_llm_service(message: str, temperature: float = 0.7):
    """A dummy LLM service function that simulates asynchronous processing."""
    await asyncio.sleep(2)
    print(f"Processing message: {message} with temperature: {temperature}")
    return f"Dummy response from LLM service for message: {message} with temperature: {temperature}"


async def llm_with_retry(message: str, temperature: float = 0.7, retries: int = 3):
    """A wrapper around the LLM service that retries on failure."""
    for attempt in range(retries):
        try:
            return await dummy_llm_service(message, temperature)
        except Exception as e:
            if attempt == retries - 1:
                raise e
            await asyncio.sleep(2**attempt)  # Exponential backoff


async def streaming_llm_service(message: str):
    """A streaming LLM service function that yields partial responses asynchronously."""
    print(f"Streaming response for message: {message}")
    answer = (
        f"You asked: {message} with "
        "This is a demonstration of streaming response."
        "here's how it works."
    )
    for word in answer.split():
        await asyncio.sleep(0.1)
        yield f"data: {word}\n\n"

    yield "data: End of streaming response.\n\n"
