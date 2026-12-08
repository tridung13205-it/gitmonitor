from datetime import date, datetime, timedelta, timezone
from typing import Optional
import logging

from app.database import AsyncSessionLocal
from app.models import Repository, GraphEdge, MemberMetric
from app.crud import get_members_by_group, lock_group_analysis
from app.report_dates import VIETNAM_TIME, local_midnight, week_start_of
from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload
from app.models import Commit
from analysis.graph_builder import build_co_editing_data, is_generated_path
from analysis.metrics import analyze_weekly_graph, summarize_graph

logger = logging.getLogger(__name__)


def _resolve_week_start(
    reference_date: Optional[datetime] = None, week_start_date: Optional[date] = None
) -> date:
    if week_start_date is not None:
        return week_start_of(week_start_date)
    if reference_date is None:
        reference_date = datetime.now(timezone.utc)
    if reference_date.tzinfo is None:
        reference_date = reference_date.replace(tzinfo=timezone.utc)
    return week_start_of(reference_date.astimezone(VIETNAM_TIME).date())


async def _member_activity(
    db, repository_id: int, week_start: datetime, week_end: datetime
) -> dict[str, dict[str, int]]:
    """Đếm commit và số tệp khác nhau theo từng username trong tuần."""
    result = await db.execute(
        select(Commit)
        .options(selectinload(Commit.files))
        .where(
            Commit.repository_id == repository_id,
            Commit.commit_time >= week_start,
            Commit.commit_time < week_end,
        )
    )
    activity: dict[str, dict[str, int]] = {}
    for commit in result.scalars():
        username = (commit.github_username or "").strip().lower()
        if not username:
            continue
        row = activity.setdefault(username, {"commit_count": 0, "files": set()})
        row["commit_count"] += 1
        row["files"].update(
            file.file_path
            for file in commit.files
            if file.file_path and not is_generated_path(file.file_path)
        )
    return {
        username: {
            "commit_count": row["commit_count"],
            "file_changed_count": len(row["files"]),
        }
        for username, row in activity.items()
    }


async def run_weekly_analysis(
    repository_id: int,
    reference_date: Optional[datetime] = None,
    week_start_date: Optional[date] = None,
) -> dict:
    """
    Chạy phân tích đồ thị cho một repository trong một tuần.

    - Xây dựng đồ thị đồng sửa tệp từ các tài khoản đã ánh xạ.
    - Tính Degree Centrality, Betweenness Centrality trên đồ thị vô hướng,
      không trọng số.
    - Lưu kết quả vào graph_edges và member_metrics.
    - Chạy lại được: dữ liệu cũ của đúng tuần đó bị xóa trước khi ghi mới.
    """
    week_start_date = _resolve_week_start(reference_date, week_start_date)
    week_start = local_midnight(week_start_date)
    week_end = local_midnight(week_start_date + timedelta(days=7))

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Repository).where(Repository.id == repository_id))
        repo = result.scalar_one_or_none()
        if not repo:
            raise ValueError(f"Repository {repository_id} không tồn tại")

        await lock_group_analysis(db, repo.group_id)
        await db.execute(
            delete(GraphEdge).where(
                GraphEdge.repository_id == repository_id,
                GraphEdge.week_start == week_start,
            )
        )
        await db.execute(
            delete(MemberMetric).where(
                MemberMetric.repository_id == repository_id,
                MemberMetric.week_start == week_start,
            )
        )
        members_db = await get_members_by_group(db, repo.group_id)
        username_to_member = {
            member.github_username.strip().lower(): member
            for member in members_db
            if member.github_username and member.github_username.strip()
        }

        co_editing = await build_co_editing_data(
            db,
            repository_id,
            week_start,
            week_end,
            member_usernames=set(username_to_member),
        )
        edges = co_editing["edges"]

        # Tập đỉnh = toàn bộ thành viên đã khai báo, kể cả người không có commit.
        members_info: dict[str, str] = {}
        key_to_member = {}
        for member in members_db:
            key = (
                member.github_username.strip().lower()
                if member.github_username and member.github_username.strip()
                else f"member_{member.id}"
            )
            members_info[key] = member.full_name
            key_to_member[key] = member

        G, metrics = analyze_weekly_graph(members_info, edges)
        activity = await _member_activity(db, repository_id, week_start, week_end)

        for edge in edges:
            member_a = username_to_member.get(edge["member_a"])
            member_b = username_to_member.get(edge["member_b"])
            if member_a is None or member_b is None:
                continue
            db.add(
                GraphEdge(
                    repository_id=repository_id,
                    week_start=week_start,
                    member_a_id=member_a.id,
                    member_b_id=member_b.id,
                    weight=edge["weight"],
                )
            )

        for key, member in key_to_member.items():
            node_metrics = metrics.get(
                key, {"degree_centrality": 0.0, "betweenness_centrality": 0.0}
            )
            member_activity = activity.get(key, {"commit_count": 0, "file_changed_count": 0})
            db.add(
                MemberMetric(
                    repository_id=repository_id,
                    week_start=week_start,
                    member_id=member.id,
                    degree_centrality=node_metrics["degree_centrality"],
                    betweenness_centrality=node_metrics["betweenness_centrality"],
                    commit_count=member_activity["commit_count"],
                    file_changed_count=member_activity["file_changed_count"],
                )
            )

        await db.commit()

    summary = summarize_graph(G)
    logger.info(
        "Phân tích tuần %s repo %s: %s", week_start_date, repository_id, summary
    )

    return {
        "repository_id": repository_id,
        "week_start": week_start_date.isoformat(),
        "week_end": (week_start_date + timedelta(days=6)).isoformat(),
        "summary": summary,
        "metrics": metrics,
    }
