import pytest

from app.ai import service
from app.ai.service import (
    AIProviderError,
    AIProviderQuotaExceeded,
    AIProviderUnavailable,
)


@pytest.mark.parametrize(
    ("status_code", "expected_error"),
    [
        (429, AIProviderQuotaExceeded),
        (408, AIProviderUnavailable),
        (500, AIProviderUnavailable),
        (502, AIProviderUnavailable),
        (503, AIProviderUnavailable),
        (504, AIProviderUnavailable),
        (400, AIProviderError),
        (401, AIProviderError),
        (403, AIProviderError),
    ],
)
def test_nvidia_http_status_mapping(monkeypatch, status_code, expected_error):
    monkeypatch.setattr(service.settings, "nvidia_api_key", "test-key")
    monkeypatch.setattr(
        service.httpx,
        "post",
        lambda *args, **kwargs: type("FakeResponse", (), {"status_code": status_code})(),
    )

    with pytest.raises(expected_error):
        service.analyze_with_nvidia("security_review", "Test evidence")

def test_nvidia_success_parses_result_and_enforces_review_flags(monkeypatch):
    monkeypatch.setattr(service.settings, "nvidia_api_key", "test-key")

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {
                "choices": [
                    {
                        "message": {
                            "content": (
                                '{"summary":"Mock defensive analysis result.",'
                                '"findings":[],"limitations":[] ,'
                                '"requires_human_review":false,"advisory_only":true}'
                            )
                        }
                    }
                ]
            }

    monkeypatch.setattr(
        service.httpx,
        "post",
        lambda *args, **kwargs: FakeResponse(),
    )

    result = service.analyze_with_nvidia(
        "security_review",
        "Mock evidence for a successful provider response.",
    )

    assert result.summary == "Mock defensive analysis result."
    assert result.requires_human_review is True
    assert result.advisory_only is True
