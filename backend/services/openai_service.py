"""
OpenAI API wrapper service.
"""
from __future__ import annotations
import asyncio
import base64
import json
import mimetypes
from pathlib import Path
from typing import Optional

from openai import AsyncOpenAI
from config import settings


_client: Optional[AsyncOpenAI] = None


def get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    return _client


async def call_gpt4o(
    system_prompt: str,
    user_prompt: str,
    json_mode: bool = True,
    max_retries: int = 2,
) -> dict:
    """
    Call GPT-4o with system + user prompt.
    If json_mode=True, uses json_object response format and returns parsed dict.
    If json_mode=False, returns raw parsed content (dict or list).
    """
    client = get_client()
    last_error: Optional[Exception] = None

    for attempt in range(max_retries + 1):
        try:
            kwargs: dict = {
                "model": settings.OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            response = await client.chat.completions.create(**kwargs)
            content = response.choices[0].message.content or "{}"
            parsed = json.loads(content)
            return parsed

        except Exception as e:
            last_error = e
            if attempt < max_retries:
                await asyncio.sleep(1.0)

    raise RuntimeError(f"OpenAI call failed after {max_retries + 1} attempts: {last_error}")


async def call_gpt4o_multimodal_json(
    system_prompt: str,
    user_prompt: str,
    image_paths: list[str],
    max_retries: int = 2,
) -> dict:
    """
    Call GPT-4o with text + local image files and return parsed JSON.
    Images are sent as data URLs and capped to keep requests bounded.
    """
    client = get_client()
    last_error: Optional[Exception] = None

    # Keep payload bounded for reliability and latency.
    max_images = 3
    max_bytes_per_image = 3 * 1024 * 1024

    content_parts: list[dict] = [{"type": "text", "text": user_prompt}]
    used = 0
    for raw_path in image_paths:
        if used >= max_images:
            break
        p = Path(raw_path)
        if not p.exists() or not p.is_file():
            continue
        size = p.stat().st_size
        if size <= 0 or size > max_bytes_per_image:
            continue

        mime, _ = mimetypes.guess_type(str(p))
        if not mime:
            mime = "image/png"
        if not mime.startswith("image/"):
            continue

        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        content_parts.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime};base64,{b64}"},
            }
        )
        used += 1

    for attempt in range(max_retries + 1):
        try:
            response = await client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": content_parts},
                ],
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            return json.loads(content)
        except Exception as e:
            last_error = e
            if attempt < max_retries:
                await asyncio.sleep(1.0)

    raise RuntimeError(f"OpenAI multimodal call failed after {max_retries + 1} attempts: {last_error}")


async def generate_tts(
    text: str,
    output_path: str | Path,
    voice: str = "alloy",
    model: str = "tts-1",
) -> Path:
    """
    Generate speech from text using OpenAI TTS API.
    Saves an MP3 file to output_path and returns the Path.
    """
    client = get_client()
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    response = await client.audio.speech.create(
        model=model,
        voice=voice,
        input=text,
    )
    response.stream_to_file(str(out))
    return out
