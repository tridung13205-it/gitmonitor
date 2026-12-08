from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date, datetime, timedelta

from sqlalchemy import and_, delete, select, func
from app.report_dates import local_midnight, week_start_of
from app.models import (
    User, Group, GroupMember, Repository, Commit, CommitFile,
    GraphEdge, MemberMetric, WeekSync,
)
from app.schemas import (
    UserRegister, UserLogin,
    GroupCreate,
    MemberCreate, MemberUpdate,
    RepositoryCreate,
)
from app.auth import hash_password


# ---------- User ----------
async def create_user(db: AsyncSession, user_in: UserRegister) -> User:
    db_user = User(
        email=user_in.email,
        password_hash=hash_password(user_in.password),
        full_name=user_in.full_name,
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


# ---------- Group ----------
async def create_group(db: AsyncSession, group_in: GroupCreate, owner_id: int) -> Group:
    db_group = Group(name=group_in.name, owner_user_id=owner_id)
    db.add(db_group)
    await db.commit()
    await db.refresh(db_group)
    return db_group


async def get_groups_by_owner(db: AsyncSession, owner_id: int) -> list[Group]:
    result = await db.execute(select(Group).where(Group.owner_user_id == owner_id))
    return result.scalars().all()


async def get_group_by_id(db: AsyncSession, group_id: int) -> Group | None:
    result = await db.execute(select(Group).where(Group.id == group_id))
    return result.scalar_one_or_none()


async def update_group(db: AsyncSession, group: Group, name: str) -> Group:
    group.name = name
    await db.commit()
    await db.refresh(group)
    return group


async def delete_group(db: AsyncSession, group: Group):
    await db.delete(group)
    await db.commit()


# ---------- Member ----------
async def create_member(db: AsyncSession, group_id: int, member_in: MemberCreate) -> GroupMember:
    await lock_group_analysis(db, group_id)
    db_member = GroupMember(
        group_id=group_id,
        full_name=member_in.full_name,
        mssv=member_in.mssv,
        class_name=member_in.class_name,
        github_username=(member_in.github_username or "").strip().lower() or None,
    )
    db.add(db_member)
    await invalidate_group_analysis(db, group_id)
    await db.commit()
    await db.refresh(db_member)
    return db_member


async def get_members_by_group(db: AsyncSession, group_id: int) -> list[GroupMember]:
    result = await db.execute(select(GroupMember).where(GroupMember.group_id == group_id))
    return result.scalars().all()


async def get_member_by_id(db: AsyncSession, member_id: int) -> GroupMember | None:
    result = await db.execute(select(GroupMember).where(GroupMember.id == member_id))
    return result.scalar_one_or_none()


async def update_member(db: AsyncSession, member: GroupMember, member_in: MemberUpdate) -> GroupMember:
    await lock_group_analysis(db, member.group_id)
    if member_in.full_name is not None:
        member.full_name = member_in.full_name
    if "mssv" in member_in.model_fields_set:
        member.mssv = member_in.mssv
    if "class_name" in member_in.model_fields_set:
        member.class_name = member_in.class_name
    if "github_username" in member_in.model_fields_set:
        member.github_username = (member_in.github_username or "").strip().lower() or None
    await invalidate_group_analysis(db, member.group_id)
    await db.commit()
    await db.refresh(member)
    return member


async def delete_member(db: AsyncSession, member: GroupMember):
    await lock_group_analysis(db, member.group_id)
    await invalidate_group_analysis(db, member.group_id)
    await db.delete(member)
    await db.commit()


# ---------- Repository ----------
async def create_repository(
    db: AsyncSession,
    repo_in: RepositoryCreate,
    group_id: int,
    repo_owner: str | None = None,
    repo_name: str | None = None,
) -> Repository:
    db_repo = Repository(
        group_id=group_id,
        repo_url=str(repo_in.repo_url),
        repo_owner=repo_owner,
        repo_name=repo_name,
        is_private=repo_in.is_private,
    )
    db.add(db_repo)
    await db.commit()
    await db.refresh(db_repo)
    return db_repo


async def get_repositories_by_group(db: AsyncSession, group_id: int) -> list[Repository]:
    result = await db.execute(select(Repository).where(Repository.group_id == group_id))
    return result.scalars().all()


async def get_repository_by_id(db: AsyncSession, repo_id: int) -> Repository | None:
    result = await db.execute(select(Repository).where(Repository.id == repo_id))
    return result.scalar_one_or_none()


async def update_repo_sync_status(
    db: AsyncSession,
    repo: Repository,
    status: str,
    error_message: str | None = None,
) -> Repository:
    repo.sync_status = status
    repo.sync_error = error_message
    if status == "success":
        from sqlalchemy.sql import func as sql_func
        repo.last_synced_at = sql_func.now()
    await db.commit()
    await db.refresh(repo)
    return repo


# ---------- Week sync status ----------
async def get_week_sync(
    db: AsyncSession, repository_id: int, week_start_date: date
) -> WeekSync | None:
    result = await db.execute(
        select(WeekSync).where(
            WeekSync.repository_id == repository_id,
            WeekSync.week_start == local_midnight(week_start_date),
        )
    )
    return result.scalar_one_or_none()


async def upsert_week_sync(
    db: AsyncSession,
    repository_id: int,
    week_start_date: date,
    *,
    status: str | None = None,
    commit_count: int | None = None,
    error_message: str | None = None,
    analysis_error: str | None = None,
    finished: bool = False,
) -> WeekSync:
    """Tạo hoặc cập nhật trạng thái đồng bộ của một tuần, không tạo bản ghi trùng."""
    week_start = local_midnight(week_start_date)
    row = await get_week_sync(db, repository_id, week_start_date)
    if row is None:
        row = WeekSync(
            repository_id=repository_id,
            week_start=week_start,
            status=status or "running",
            commit_count=commit_count or 0,
            error_message=error_message,
            analysis_error=analysis_error,
            started_at=func.now(),
            finished_at=func.now() if finished else None,
        )
        db.add(row)
    else:
        if status is not None:
            row.status = status
        if commit_count is not None:
            row.commit_count = commit_count
        if status is not None or error_message is not None:
            row.error_message = error_message
        if status is not None or analysis_error is not None:
            row.analysis_error = analysis_error
        if status == "running":
            row.started_at = func.now()
            row.finished_at = None
        elif finished:
            row.finished_at = func.now()
    await db.commit()
    await db.refresh(row)
    return row


async def get_week_sync_commit_count(
    db: AsyncSession, repository_id: int, week_start_date: date
) -> int:
    start = local_midnight(week_start_date)
    end = local_midnight(week_start_date + timedelta(days=7))
    result = await db.execute(
        select(func.count(Commit.id)).where(
            Commit.repository_id == repository_id,
            Commit.commit_time >= start,
            Commit.commit_time < end,
        )
    )
    return int(result.scalar_one() or 0)


async def get_week_starts_with_commits(
    db: AsyncSession, repository_id: int, limit: int = 104
) -> list[date]:
    """Danh sách các Thứ Hai có commit trong repo, mới nhất trước, có giới hạn."""
    result = await db.execute(
        select(Commit.commit_time)
        .where(Commit.repository_id == repository_id)
        .order_by(Commit.commit_time.desc())
        .limit(20000)
    )
    weeks: list[date] = []
    seen: set[date] = set()
    for commit_time in result.scalars():
        if commit_time.tzinfo is None:
            from datetime import timezone
            commit_time = commit_time.replace(tzinfo=timezone.utc)
        local_day = (commit_time + timedelta(hours=7)).date()
        week = week_start_of(local_day)
        if week not in seen:
            seen.add(week)
            weeks.append(week)
            if len(weeks) >= limit:
                break
    return weeks


async def clear_analysis_for_repository(
    db: AsyncSession, repository_id: int, week_start_date: date | None = None
) -> None:
    edge_filter = [GraphEdge.repository_id == repository_id]
    metric_filter = [MemberMetric.repository_id == repository_id]
    if week_start_date is not None:
        edge_filter.append(GraphEdge.week_start == local_midnight(week_start_date))
        metric_filter.append(MemberMetric.week_start == local_midnight(week_start_date))
    await db.execute(delete(GraphEdge).where(*edge_filter))
    await db.execute(delete(MemberMetric).where(*metric_filter))


async def invalidate_group_analysis(db: AsyncSession, group_id: int) -> None:
    """Xóa kết quả phân tích cũ khi danh sách/ánh xạ thành viên thay đổi."""
    repository_ids = select(Repository.id).where(Repository.group_id == group_id)
    await db.execute(delete(GraphEdge).where(GraphEdge.repository_id.in_(repository_ids)))
    await db.execute(delete(MemberMetric).where(MemberMetric.repository_id.in_(repository_ids)))


async def lock_group_analysis(db: AsyncSession, group_id: int) -> None:
    """Tuần tự hóa cập nhật thành viên và ghi báo cáo của cùng một nhóm."""
    await db.execute(select(Group.id).where(Group.id == group_id).with_for_update())


# ---------- Commit ----------
async def commit_exists(db: AsyncSession, repository_id: int, sha: str) -> bool:
    result = await db.execute(
        select(Commit).where(Commit.repository_id == repository_id, Commit.sha == sha)
    )
    return result.scalar_one_or_none() is not None


async def create_commit(
    db: AsyncSession,
    repository_id: int,
    sha: str,
    author_name: str | None,
    author_email: str | None,
    github_username: str | None,
    commit_time,
    message: str | None,
) -> Commit:
    db_commit = Commit(
        repository_id=repository_id,
        sha=sha,
        author_name=author_name,
        author_email=author_email,
        github_username=github_username,
        commit_time=commit_time,
        message=message,
    )
    db.add(db_commit)
    await db.flush()
    return db_commit


async def create_commit_file(
    db: AsyncSession,
    commit_id: int,
    file_path: str,
    status: str | None,
) -> CommitFile:
    db_file = CommitFile(
        commit_id=commit_id,
        file_path=file_path,
        status=status,
    )
    db.add(db_file)
    return db_file


# ---------- Stats ----------
async def get_commit_stats_by_week(
    db: AsyncSession,
    repository_id: int,
    group_id: int,
    week_start: date,
    week_end: date,
) -> list[dict]:
    result = await db.execute(
        select(
            GroupMember.id.label("member_id"),
            func.count(func.distinct(Commit.id)).label("commit_count"),
            func.count(func.distinct(CommitFile.file_path)).label("file_changed_count"),
        )
        .select_from(Commit)
        .join(CommitFile, Commit.id == CommitFile.commit_id, isouter=True)
        .outerjoin(
            GroupMember,
            and_(
                GroupMember.group_id == group_id,
                func.lower(func.trim(GroupMember.github_username)) == func.lower(func.trim(Commit.github_username)),
            ),
        )
        .where(
            Commit.repository_id == repository_id,
            Commit.commit_time >= local_midnight(week_start),
            Commit.commit_time < local_midnight(week_end + timedelta(days=1)),
        )
        .group_by(GroupMember.id)
    )
    counts = {row["member_id"]: dict(row) for row in result.mappings()}
    members = await get_members_by_group(db, group_id)
    rows = [
        {
            "member_id": member.id,
            "full_name": member.full_name,
            "commit_count": counts.get(member.id, {}).get("commit_count", 0),
            "file_changed_count": counts.get(member.id, {}).get("file_changed_count", 0),
        }
        for member in members
    ]
    if None in counts:
        rows.append({**counts[None], "full_name": "Không xác định"})
    return rows


# ---------- Graph ----------
async def get_graph_edges(
    db: AsyncSession,
    repository_id: int,
    week_start,
) -> list[GraphEdge]:
    result = await db.execute(
        select(GraphEdge).where(
            GraphEdge.repository_id == repository_id,
            GraphEdge.week_start == week_start,
        )
    )
    return result.scalars().all()


async def get_graph_nodes(
    db: AsyncSession,
    group_id: int,
) -> list[GroupMember]:
    result = await db.execute(select(GroupMember).where(GroupMember.group_id == group_id))
    return result.scalars().all()


# ---------- Metrics ----------
async def get_member_metrics(
    db: AsyncSession,
    repository_id: int,
    week_start,
) -> list[MemberMetric]:
    result = await db.execute(
        select(MemberMetric).where(
            MemberMetric.repository_id == repository_id,
            MemberMetric.week_start == week_start,
        )
    )
    return result.scalars().all()
