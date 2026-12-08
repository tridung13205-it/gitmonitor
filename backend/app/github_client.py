import httpx
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List
from app.config import settings


class GitHubClient:
    BASE_URL = "https://api.github.com"

    def __init__(self, token: Optional[str] = None):
        self.token = token or settings.GITHUB_TOKEN
        self.headers: Dict[str, str] = {"Accept": "application/vnd.github+json"}
        if self.token:
            self.headers["Authorization"] = f"Bearer {self.token}"

    def _check_response(self, resp: httpx.Response, action: str) -> None:
        """Chuyển lỗi HTTP của GitHub thành thông báo tiếng Việt dễ hiểu."""
        if resp.status_code < 400:
            return
        if resp.status_code == 401:
            raise PermissionError("GitHub token không hợp lệ hoặc đã hết hạn")
        if resp.status_code in (403, 429):
            if resp.headers.get("x-ratelimit-remaining") == "0":
                reset = resp.headers.get("x-ratelimit-reset")
                reset_text = ""
                if reset and reset.isdigit():
                    reset_at = datetime.fromtimestamp(int(reset), tz=timezone.utc)
                    reset_text = (
                        " Thử lại sau "
                        + reset_at.astimezone(timezone(timedelta(hours=7))).strftime(
                            "%H:%M ngày %d/%m/%Y"
                        )
                        + " (giờ Việt Nam)."
                    )
                raise PermissionError(
                    "GitHub API đã hết hạn mức truy cập."
                    + reset_text
                    + " Có thể cấu hình GITHUB_TOKEN ở phía máy chủ để tăng hạn mức."
                )
            raise PermissionError(
                "GitHub từ chối truy cập (403). Kiểm tra quyền của token hoặc thử lại sau."
            )
        if resp.status_code == 404:
            raise FileNotFoundError(
                f"Không tìm thấy dữ liệu GitHub khi {action} (404). "
                "Repository có thể không tồn tại, đã bị đổi tên hoặc là repo riêng tư."
            )
        if resp.status_code == 409:
            raise RuntimeError("Repository GitHub đang trống nên chưa có commit để đồng bộ")
        raise RuntimeError(f"GitHub API lỗi {resp.status_code} khi {action}: {resp.text[:300]}")

    async def get_commits(
        self,
        owner: str,
        repo: str,
        since: Optional[str] = None,
        until: Optional[str] = None,
        page: int = 1,
        per_page: int = 100,
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """
        Lấy danh sách commit của repository.
        Trả về (danh sách commit, URL trang tiếp theo hoặc None).
        """
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/commits"
        params: Dict[str, Any] = {
            "page": page,
            "per_page": per_page,
        }
        if since:
            params["since"] = since
        if until:
            params["until"] = until

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=self.headers, params=params)

        if resp.status_code == 409 and resp.json().get("message") == "Git Repository is empty.":
            return [], None
        self._check_response(resp, f"đọc commit của {owner}/{repo}")

        commits = resp.json()

        next_url = resp.links.get("next", {}).get("url")
        return commits, next_url

    async def get_commit_files(
        self,
        owner: str,
        repo: str,
        sha: str,
    ) -> List[Dict[str, Any]]:
        """
        Lấy danh sách tệp thay đổi của một commit.
        """
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/commits/{sha}"

        files = []
        page = 1
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            while True:
                resp = await client.get(
                    url, headers=self.headers, params={"per_page": 100, "page": page}
                )
                self._check_response(resp, f"đọc tệp của commit {sha[:7]}")
                files.extend(resp.json().get("files", []))
                if "next" not in resp.links:
                    return files
                page += 1

    async def check_access(self, owner: str, repo: str) -> bool:
        """
        Kiểm tra quyền truy cập repository bằng một request nhẹ.

        Trả về True nếu truy cập được; ném lỗi có thông báo rõ ràng nếu không.
        """
        url = f"{self.BASE_URL}/repos/{owner}/{repo}"
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=self.headers)
        self._check_response(resp, f"kiểm tra {owner}/{repo}")
        if resp.json().get("private"):
            raise PermissionError("Phiên bản này chỉ hỗ trợ repo GitHub công khai.")
        return True
