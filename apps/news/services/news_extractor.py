from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx
import trafilatura

from .exceptions import EmptyNewsContentError, NewsExtractionError, UnsafeURLError
from .normalizer import normalize_text
from .url_safety import validate_public_url

MAX_RESPONSE_BYTES = 2_000_000
TIMEOUT = httpx.Timeout(10.0, connect=5.0)
MAX_REDIRECTS = 5
USER_AGENT = "ClasificadorBot/1.0 (+document-classification)"


@dataclass(slots=True)
class NewsExtractionResult:
    source_url: str
    title: str
    source_name: str
    published_at: datetime | None
    extracted_text: str
    normalized_text: str


def _parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
            try:
                parsed = datetime.strptime(value, fmt)
                break
            except ValueError:
                continue
        else:
            return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _read_response_text(response: httpx.Response) -> str:
    content_type = (response.headers.get("content-type") or "").lower()
    if content_type and not any(token in content_type for token in ("html", "xml", "text")):
        raise NewsExtractionError("La URL no devolvió contenido HTML/texto procesable.")

    content_length = response.headers.get("content-length")
    if content_length and content_length.isdigit() and int(content_length) > MAX_RESPONSE_BYTES:
        raise NewsExtractionError("La respuesta excede el tamaño máximo permitido.")

    chunks: list[bytes] = []
    total = 0
    for chunk in response.iter_bytes():
        total += len(chunk)
        if total > MAX_RESPONSE_BYTES:
            raise NewsExtractionError("La respuesta excede el tamaño máximo permitido.")
        chunks.append(chunk)
    encoding = response.encoding or "utf-8"
    return b"".join(chunks).decode(encoding, errors="replace")


def _fetch_html(url: str, client: httpx.Client | None = None) -> str:
    current_url = validate_public_url(url)
    close_client = client is None
    client = client or httpx.Client(follow_redirects=False, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})

    try:
        for _ in range(MAX_REDIRECTS + 1):
            with client.stream("GET", current_url) as response:
                if response.is_redirect:
                    location = response.headers.get("location")
                    if not location:
                        raise NewsExtractionError("La redirección no incluyó una ubicación válida.")
                    current_url = validate_public_url(str(response.url.join(location)))
                    continue

                if response.status_code >= 400:
                    raise NewsExtractionError(
                        f"No se pudo obtener la noticia (HTTP {response.status_code})."
                    )
                return _read_response_text(response)
        raise NewsExtractionError("Se excedió el número máximo de redirecciones permitidas.")
    except UnsafeURLError:
        raise
    except httpx.TimeoutException as exc:
        raise NewsExtractionError("La solicitud excedió el tiempo de espera.") from exc
    except httpx.RequestError as exc:
        raise NewsExtractionError(f"No se pudo acceder a la URL: {exc}") from exc
    finally:
        if close_client:
            client.close()


def extract_news_from_url(url: str, client: httpx.Client | None = None) -> NewsExtractionResult:
    html = _fetch_html(url, client=client)
    metadata = trafilatura.extract_metadata(html, default_url=url)
    extracted = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=False,
        favor_precision=True,
    )
    if not extracted or not extracted.strip():
        raise EmptyNewsContentError("No se pudo extraer contenido principal de la noticia.")

    title = (metadata.title if metadata and metadata.title else "").strip()
    source_name = (metadata.sitename if metadata and metadata.sitename else "").strip()
    if not source_name:
        source_name = urlparse(url).netloc
    published_at = _parse_date(metadata.date if metadata else None)

    return NewsExtractionResult(
        source_url=validate_public_url(url),
        title=title,
        source_name=source_name,
        published_at=published_at,
        extracted_text=extracted.strip(),
        normalized_text=normalize_text(extracted),
    )
