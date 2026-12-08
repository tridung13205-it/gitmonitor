import re
from urllib.parse import urlsplit


def parse_github_repo_url(url: str) -> tuple[str, str]:
    """Tách URL GitHub thành (owner, repo), chỉ chấp nhận https://github.com/owner/repo."""
    parsed = urlsplit(url.strip())
    parts = parsed.path.strip("/").split("/")
    if (
        parsed.scheme != "https"
        or parsed.netloc.lower() != "github.com"
        or parsed.query
        or parsed.fragment
        or len(parts) != 2
        or not all(parts)
    ):
        raise ValueError(
            "URL repository không hợp lệ. Dùng dạng https://github.com/owner/repo"
        )
    owner, repo_name = parts
    repo_name = repo_name.removesuffix(".git")
    if not re.fullmatch(r"[A-Za-z0-9-]+", owner) or not re.fullmatch(r"[\w.-]+", repo_name, re.ASCII) or repo_name in {".", ".."}:
        raise ValueError(
            "URL repository không hợp lệ. Dùng dạng https://github.com/owner/repo"
        )
    return owner, repo_name
