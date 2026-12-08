import pytest

from app.repo_url import parse_github_repo_url


def test_parse_https_github_url():
    assert parse_github_repo_url("https://github.com/pypa/sampleproject") == (
        "pypa",
        "sampleproject",
    )
    assert parse_github_repo_url("https://github.com/pypa/sampleproject.git") == (
        "pypa",
        "sampleproject",
    )


def test_reject_non_github_or_invalid_urls():
    for url in [
        "http://github.com/pypa/sampleproject",
        "https://gitlab.com/pypa/sampleproject",
        "https://github.com/pypa",
        "https://github.com/pypa/sampleproject/tree/main",
        "not-a-url",
    ]:
        with pytest.raises(ValueError):
            parse_github_repo_url(url)
