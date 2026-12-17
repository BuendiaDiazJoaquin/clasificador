import pytest
from google.genai import errors

from ml.labeling.gemini_client import GeminiClientError, generate_structured_labels


def test_generate_structured_labels_surfaces_api_error(monkeypatch, settings):
    settings.GEMINI_API_KEY = "k"
    settings.GEMINI_MODEL = "gemini-test"

    class FakeModels:
        def generate_content(self, **kwargs):
            raise errors.ClientError(
                400,
                {"error": {"message": "API key not valid", "status": "INVALID_ARGUMENT"}},
            )

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr("ml.labeling.gemini_client._client", lambda: FakeClient())

    with pytest.raises(GeminiClientError) as exc:
        generate_structured_labels(prompt="hola", response_json_schema={"type": "object"})

    assert "400 INVALID_ARGUMENT" in str(exc.value)
    assert "API key not valid" in str(exc.value)
