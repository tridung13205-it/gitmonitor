from datetime import datetime, timedelta, timezone
from collections import defaultdict
from typing import Optional

from app.models import Commit
from sqlalchemy import select
from sqlalchemy.orm import selectinload
import logging

logger = logging.getLogger(__name__)


# Tệp sinh tự động / khóa phiên bản thường gây nhiễu đồ thị đồng sửa.
GENERATED_DIRS = (
    "node_modules/",
    "dist/",
    "build/",
    ".next/",
    "coverage/",
    "vendor/",
    "__pycache__/",
    ".venv/",
    "venv/",
)
GENERATED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Pipfile.lock",
    "composer.lock",
    "Gemfile.lock",
}


def is_generated_path(path: str) -> bool:
    """Có phải tệp sinh tự động hoặc tệp khóa phiên bản không nên tính vào đồ thị?"""
    if not path:
        return True
    normalized = path.replace("\\", "/")
    if normalized.startswith("./"):
        normalized = normalized[2:]
    elif normalized.startswith("/"):
        normalized = normalized[1:]
    if normalized in GENERATED_FILES:
        return True
    if normalized.endswith((".min.js", ".min.css", ".map", ".lock")):
        return True
    directories = {directory.strip("/") for directory in GENERATED_DIRS}
    return any(part in directories for part in normalized.split("/")[:-1])


async def get_commits_for_repository(
    db,
    repository_id: int,
    week_start: Optional[datetime] = None,
    week_end: Optional[datetime] = None,
):
    """Lấy commit của repository trong khoảng thời gian, kèm danh sách tệp."""
    query = (
        select(Commit)
        .options(selectinload(Commit.files))
        .where(Commit.repository_id == repository_id)
    )
    if week_start:
        query = query.where(Commit.commit_time >= week_start)
    if week_end:
        query = query.where(Commit.commit_time < week_end)
    result = await db.execute(query.order_by(Commit.commit_time))
    return result.scalars().all()


async def build_co_editing_data(
    db,
    repository_id: int,
    week_start: datetime,
    week_end: datetime,
    member_usernames: Optional[set[str]] = None,
):
    """
    Xây dựng dữ liệu đồng sửa tệp cho một tuần.

    Quy tắc:
    - Chỉ dùng tài khoản GitHub đã ánh xạ với thành viên nhóm làm đỉnh.
    - Hai thành viên có cạnh nếu cùng sửa ≥1 tệp trong tuần.
    - Mỗi đường dẫn tệp chỉ tính một lần cho mỗi cặp (trọng số = số tệp chung).
    - Bỏ qua tệp sinh tự động và tệp khóa phiên bản.

    Trả về:
    - members: {username_lower: tên hiển thị}
    - edges: [{member_a, member_b, weight, file_paths}]
    - all_commits, unmapped_commits
    """
    commits = await get_commits_for_repository(db, repository_id, week_start, week_end)

    allowed = {name.lower() for name in member_usernames} if member_usernames is not None else None
    member_files: dict[str, set[str]] = defaultdict(set)
    member_info: dict[str, str] = {}
    unmapped_commits = []

    for commit in commits:
        username = (commit.github_username or "").strip().lower()
        if not username or (allowed is not None and username not in allowed):
            unmapped_commits.append(commit)
            continue
        member_files[username] |= {
            file.file_path
            for file in commit.files
            if file.file_path and not is_generated_path(file.file_path)
        }
        if username not in member_info:
            member_info[username] = commit.author_name or username

    member_keys = sorted(member_files)
    edges_data: dict[tuple[str, str], set[str]] = defaultdict(set)

    for index, member_a in enumerate(member_keys):
        for member_b in member_keys[index + 1:]:
            common_files = member_files[member_a] & member_files[member_b]
            if common_files:
                edges_data[(member_a, member_b)] = common_files

    edges = [
        {
            "member_a": member_a,
            "member_b": member_b,
            "weight": len(file_paths),
            "file_paths": sorted(file_paths),
        }
        for (member_a, member_b), file_paths in edges_data.items()
    ]

    return {
        "members": member_info,
        "edges": edges,
        "all_commits": commits,
        "unmapped_commits": unmapped_commits,
    }
