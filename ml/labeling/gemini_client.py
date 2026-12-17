import json
from dataclasses import dataclass
from typing import Any

from django.conf import settings


class GeminiClientError(Exception):
    """Controlled error for Gemini interactions."""


@dataclass(slots=True)
class GeminiResponse:
    text: str
    data: dict[str, Any]
    model_name: str


def _client():
    if not settings.GEMINI_API_KEY:
        raise GeminiClientError("GEMINI_API_KEY no está configurada.")
    try:
        from google import genai
        from google.genai import types
    except Exception as exc:  # pragma: no cover - dependency/import issue
        raise GeminiClientError("El SDK de Gemini no está disponible.") from exc

    return genai.Client(
        api_key=settings.GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=settings.GEMINI_TIMEOUT_SECONDS * 1000),
    )


def _format_gemini_error(exc: Exception) -> str:
    code = getattr(exc, "code", None)
    status = getattr(exc, "status", None)
    message = getattr(exc, "message", None)
    details = [str(part) for part in (code, status) if part]
    detail = f" ({' '.join(details)})" if details else ""
    safe_message = str(message).strip() if message else exc.__class__.__name__
    return f"No se pudo obtener una respuesta de Gemini{detail}: {safe_message}"


def generate_structured_labels(
    *, prompt: str, response_json_schema: dict
) -> GeminiResponse:
    try:
        from google.genai import errors as genai_errors
        from google.genai import types
    except Exception as exc:  # pragma: no cover
        raise GeminiClientError("El SDK de Gemini no está disponible.") from exc

    model_name = settings.GEMINI_MODEL
    if not model_name:
        raise GeminiClientError("GEMINI_MODEL no está configurado.")

    client = _client()
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=response_json_schema,
                temperature=0,
            ),
        )
    except GeminiClientError:
        raise
    except genai_errors.APIError as exc:
        raise GeminiClientError(_format_gemini_error(exc)) from exc
    except Exception as exc:
        raise GeminiClientError(
            f"No se pudo obtener una respuesta de Gemini: {exc.__class__.__name__}"
        ) from exc

    text = (response.text or "").strip()
    if not text:
        raise GeminiClientError("Gemini devolvió una respuesta vacía.")

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise GeminiClientError("Gemini devolvió JSON inválido.") from exc
    if not isinstance(data, dict):
        raise GeminiClientError("La respuesta de Gemini debe ser un objeto JSON.")

    return GeminiResponse(text=text, data=data, model_name=model_name)
