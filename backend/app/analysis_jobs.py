import logging

from app.crud import get_repositories_by_group, get_week_starts_with_commits
from app.database import AsyncSessionLocal
from analysis.weekly_analysis import run_weekly_analysis


logger = logging.getLogger(__name__)


async def recompute_group_analysis(group_id: int) -> None:
    """Tính lại phân tích cho các tuần đã có commit sau khi thành viên thay đổi."""
    async with AsyncSessionLocal() as db:
        repositories = await get_repositories_by_group(db, group_id)
        jobs = [
            (repo.id, await get_week_starts_with_commits(db, repo.id))
            for repo in repositories
        ]

    for repository_id, weeks in jobs:
        for week in weeks:
            try:
                await run_weekly_analysis(repository_id, week_start_date=week)
            except Exception:
                logger.exception(
                    "Không thể tính lại phân tích repo %s tuần %s", repository_id, week
                )
