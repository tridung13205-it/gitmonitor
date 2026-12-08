import httpx
import pytest

from app.github_client import GitHubClient


def _response(status_code: int, headers: dict | None = None) -> httpx.Response:
    request = httpx.Request("GET", "https://api.github.com/repos/pypa/sampleproject")
    return httpx.Response(status_code, request=request, headers=headers or {}, json={})


def test_rate_limit_error_is_explained_in_vietnamese():
    client = GitHubClient(token="test-token")
    response = _response(
        403,
        {
            "x-ratelimit-remaining": "0",
            "x-ratelimit-reset": "1796643388",
        },
    )

    with pytest.raises(PermissionError) as exc_info:
        client._check_response(response, "kiểm tra repo")

    message = str(exc_info.value)
    assert "hết hạn mức" in message
    assert "GITHUB_TOKEN" in message


def test_not_found_error_mentions_repository():
    client = GitHubClient(token="test-token")

    with pytest.raises(FileNotFoundError) as exc_info:
        client._check_response(_response(404), "kiểm tra pypa/sampleproject")

    assert "Không tìm thấy" in str(exc_info.value)


def test_successful_response_does_not_raise():
    client = GitHubClient(token="test-token")
    client._check_response(_response(200), "kiểm tra repo")
