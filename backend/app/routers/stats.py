from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.crud import get_commit_stats_by_week, get_group_by_id, get_members_by_group, get_repository_by_id
from app.auth import get_current_user
from app.models import Commit, User
from app.report_dates import local_midnight, week_start_of


router = APIRouter()


@router.get("/{repo_id}/stats")
async def get_stats(
    repo_id: int,
    week_start: date,
    week_end: date,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = await get_repository_by_id(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Không tìm thấy repository")
    group = await get_group_by_id(db, repo.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xem thống kê")

    if week_end < week_start:
        raise HTTPException(status_code=400, detail="Ngày kết thúc phải từ ngày bắt đầu trở đi")
    return await get_commit_stats_by_week(db, repo_id, group.id, week_start, week_end)


@router.get("/{repo_id}/daily")
async def get_daily_activity(
    repo_id: int,
    week_start: date,
    week_end: date,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Số commit/số tệp theo từng ngày trong tuần, theo múi giờ Việt Nam."""
    repo = await get_repository_by_id(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Không tìm thấy repository")
    group = await get_group_by_id(db, repo.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xem hoạt động")
    if week_end < week_start:
        raise HTTPException(status_code=400, detail="Ngày kết thúc phải từ ngày bắt đầu trở đi")

    start_date = week_start_of(week_start)
    commits = (await db.scalars(
        select(Commit)
        .options(selectinload(Commit.files))
        .where(
            Commit.repository_id == repo_id,
            Commit.commit_time >= local_midnight(start_date),
            Commit.commit_time < local_midnight(start_date + timedelta(days=7)),
        )
    )).all()

    days = [start_date + timedelta(days=offset) for offset in range(7)]
    buckets = {
        day: {"date": day, "commit_count": 0, "file_changed_count": 0, "members": set()}
        for day in days
    }
    for commit in commits:
        committed_at = commit.commit_time
        if committed_at.tzinfo is None:
            from datetime import timezone
            committed_at = committed_at.replace(tzinfo=timezone.utc)
        local_day = committed_at.astimezone(local_midnight(start_date).tzinfo).date()
        bucket = buckets.get(local_day)
        if bucket is None:
            continue
        bucket["commit_count"] += 1
        bucket["file_changed_count"] += len(
            {file.file_path for file in commit.files if file.file_path}
        )
        username = (commit.github_username or "").strip().lower()
        if username:
            bucket["members"].add(username)

    return [
        {
            "date": bucket["date"],
            "commit_count": bucket["commit_count"],
            "file_changed_count": bucket["file_changed_count"],
            "member_count": len(bucket["members"]),
        }
        for bucket in buckets.values()
    ]


@router.get("/{repo_id}/contributions")
async def get_contributions(
    repo_id: int,
    week_start: date,
    week_end: date,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = await get_repository_by_id(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Không tìm thấy repository")
    group = await get_group_by_id(db, repo.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xem đóng góp")
    if week_end < week_start:
        raise HTTPException(status_code=400, detail="Ngày kết thúc phải từ ngày bắt đầu trở đi")

    members = await get_members_by_group(db, group.id)
    members_by_login = {
        member.github_username.strip().lower(): member
        for member in members
        if member.github_username and member.github_username.strip()
    }
    commits = (await db.scalars(
        select(Commit)
        .options(selectinload(Commit.files))
        .where(
            Commit.repository_id == repo_id,
            Commit.commit_time >= local_midnight(week_start),
            Commit.commit_time < local_midnight(week_end + timedelta(days=1)),
        )
        .order_by(Commit.commit_time.desc(), Commit.sha)
    )).all()
    contributions = []
    for commit in commits:
        member = members_by_login.get((commit.github_username or "").strip().lower())
        contributions.append({
            "member_id": member.id if member else None,
            "github_username": commit.github_username,
            "sha": commit.sha,
            "summary": (commit.message or "").partition("\n")[0].strip(),
            "committed_at": commit.commit_time,
            "files": [
                {"path": file.file_path, "status": file.status}
                for file in sorted(commit.files, key=lambda file: file.file_path)
            ],
        })
    return contributions
