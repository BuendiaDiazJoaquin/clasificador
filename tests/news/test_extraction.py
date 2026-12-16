from datetime import datetime

import httpx
import pytest

from apps.news.services import EmptyNewsContentError, NewsExtractionError, UnsafeURLError, extract_news_from_url
from apps.news.services.url_safety import validate_public_url


SAMPLE_HTML = """
<html>
  <head>
    <title>Noticia de prueba</title>
    <meta property="og:site_name" content="Diario Ejemplo" />
    <meta property="article:published_time" content="2024-05-10T10:30:00Z" />
  </head>
  <body>
    <nav>Menu</nav>
    <article>
      <h1>Noticia de prueba</h1>
      <p>Este es el párrafo principal de la noticia.</p>
      <p>Segundo párrafo con más detalle.</p>
    </article>
    <footer>Publicidad</footer>
  </body>
</html>
"""


def test_extract_news_from_html():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=SAMPLE_HTML, headers={"content-type": "text/html"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    result = extract_news_from_url("https://example.com/noticia", client=client)

    assert result.title == "Noticia de prueba"
    assert result.source_name == "Diario Ejemplo"
    assert isinstance(result.published_at, datetime)
    assert "párrafo principal" in result.normalized_text


def test_invalid_url_rejected():
    with pytest.raises(UnsafeURLError):
        validate_public_url("ftp://example.com/file")


def test_localhost_url_rejected():
    with pytest.raises(UnsafeURLError):
        validate_public_url("http://localhost:8000/noticia")


def test_private_ip_url_rejected():
    with pytest.raises(UnsafeURLError):
        validate_public_url("http://127.0.0.1/noticia")


def test_empty_content_raises():
    html = "<html><head></head><body><nav><ul><li>Inicio</li></ul></nav><script>var x=1;</script></body></html>"

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html, headers={"content-type": "text/html"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(EmptyNewsContentError):
        extract_news_from_url("https://example.com/vacio", client=client)


def test_http_error_raises():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, text="not found", headers={"content-type": "text/html"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(NewsExtractionError):
        extract_news_from_url("https://example.com/nope", client=client)


def test_non_html_content_type_rejected():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"%PDF-1.4", headers={"content-type": "application/pdf"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(NewsExtractionError):
        extract_news_from_url("https://example.com/file.pdf", client=client)
