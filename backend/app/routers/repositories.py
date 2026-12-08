from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas import (
    RepositoryCreate,
    RepositoryOut,
    SyncRequest,
    SyncResponse,
    SyncStatusOut,
    WeekStatusOut,
)
from app.crud import (
    create_repository,
    get_group_by_id,
    get_members_by_group,
    get_repositories_by_group,
    get_repository_by_id,
    get_week_sync,
    get_week_sync_commit_count,
    upsert_week_sync,
)
from app.github_client import GitHubClient
from app.repo_url import parse_github_repo_url
from app.sync_service import sync_repository
from app.auth import get_current_user
from app.models import GraphEdge, MemberMetric, User, Repository
from app.report_dates import local_midnight, week_start_of
from analysis.weekly_analysis import run_weekly_analysis
from sqlalchemy.exc import IntegrityError
import uuid


router = APIRouter()


@router.post("/", response_model=RepositoryOut, status_code=status.HTTP_201_CREATED)
async def create_repository_endpoint(
    repo_in: RepositoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    group = await get_group_by_id(db, repo_in.group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm")
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền thêm repository")

    try:
        owner, repo_name = parse_github_repo_url(str(repo_in.repo_url))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if repo_in.is_private:
        raise HTTPException(
            status_code=400,
            detail="Phiên bản này chỉ hỗ trợ repo GitHub công khai",
        )

    try:
        await GitHubClient().check_access(owner, repo_name)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"Không thể kiểm tra repository: {exc}"
        ) from exc

    try:
        return await create_repository(
            db, repo_in, repo_in.group_id, repo_owner=owner, repo_name=repo_name
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=409, detail="Repository này đã được thêm vào nhóm"
        ) from exc


@router.get("/", response_model=list[RepositoryOut])
async def list_repositories(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Xác thực quyền sở hữu nhóm qua group_id được truyền query param
    group = await get_group_by_id(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm")
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xem repository của nhóm này")
    return await get_repositories_by_group(db, group_id)


@router.get("/{repo_id}", response_model=RepositoryOut)
async def get_repository(
    repo_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = await get_repository_by_id(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Không tìm thấy repository")
    group = await get_group_by_id(db, repo.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền truy cập repository này")
    return repo


@router.post("/{repo_id}/sync", response_model=SyncResponse)
async def sync_repository_endpoint(
    repo_id: int,
    background_tasks: BackgroundTasks,
    sync_request: SyncRequest | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = await get_repository_by_id(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Không tìm thấy repository")
    group = await get_group_by_id(db, repo.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền đồng bộ repository này")

    if repo.is_private:
        raise HTTPException(
            status_code=400,
            detail="Phiên bản này chỉ hỗ trợ repo GitHub công khai",
        )

    week_start_date = week_start_of(sync_request.week_date) if sync_request and sync_request.week_date else None

    result = await db.execute(
        update(Repository)
        .where(Repository.id == repo_id, Repository.sync_status.is_distinct_from("running"))
        .values(sync_status="running", sync_error=None)
        .returning(Repository.id)
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=409, detail="Repository đang được đồng bộ")
    if week_start_date is not None:
        await upsert_week_sync(db, repo_id, week_start_date, status="running")
    await db.commit()
    background_tasks.add_task(
        sync_repository,
        repo_id,
        week_date=week_start_date,
    )
    return {"job_id": str(uuid.uuid4()), "status": "started"}


@router.get("/{repo_id}/sync-status", response_model=SyncStatusOut)
async def get_sync_status(
    repo_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = await get_repository_by_id(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Không tìm thấy repository")
    group = await get_group_by_id(db, repo.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xem trạng thái đồng bộ")
    return {
        "status": repo.sync_status,
        "last_synced_at": repo.last_synced_at,
        "error_message": repo.sync_error,
    }


@router.get("/{repo_id}/week-status", response_model=WeekStatusOut)
async def get_week_status(
    repo_id: int,
    week_start: date,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trạng thái đồng bộ/phân tích của một repo trong một tuần."""
    repo = await get_repository_by_id(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Không tìm thấy repository")
    group = await get_group_by_id(db, repo.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xem trạng thái")

    week_start_date = week_start_of(week_start)
    week_start_dt = local_midnight(week_start_date)

    row = await get_week_sync(db, repo_id, week_start_date)
    commit_count = await get_week_sync_commit_count(db, repo_id, week_start_date)
    members = await get_members_by_group(db, group.id)
    node_count = int(
        (
            await db.execute(
                select(func.count(MemberMetric.id)).where(
                    MemberMetric.repository_id == repo_id,
                    MemberMetric.week_start == week_start_dt,
                )
            )
        ).scalar_one()
        or 0
    )
    edge_count = int(
        (
            await db.execute(
                select(func.count(GraphEdge.id)).where(
                    GraphEdge.repository_id == repo_id,
                    GraphEdge.week_start == week_start_dt,
                )
            )
        ).scalar_one()
        or 0
    )

    if row is not None and row.status == "running":
        status_value = "running"
    elif row is not None and row.status == "failed":
        status_value = "failed"
    elif commit_count == 0:
        status_value = "not_synced" if row is None else "empty"
    elif (row is not None and row.analysis_error) or node_count == 0:
        status_value = "needs_analysis"
    elif edge_count == 0:
        status_value = "no_edges"
    else:
        status_value = "ready"

    return {
        "week_start": week_start_date,
        "week_end": week_start_date + timedelta(days=6),
        "status": status_value,
        "commit_count": commit_count,
        "member_count": len(members),
        "node_count": node_count,
        "edge_count": edge_count,
        "last_synced_at": repo.last_synced_at,
        "error_message": row.error_message if row else None,
        "analysis_error": row.analysis_error if row else None,
    }


@router.post("/{repo_id}/analyze")
async def analyze_week(
    repo_id: int,
    week_start: date,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Chạy lại phân tích NetworkX cho một tuần đã có dữ liệu commit."""
    repo = await get_repository_by_id(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Không tìm thấy repository")
    group = await get_group_by_id(db, repo.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền phân tích repository này")
    if repo.sync_status == "running":
        raise HTTPException(status_code=409, detail="Repository đang đồng bộ, vui lòng chờ")

    week_start_date = week_start_of(week_start)
    try:
        result = await run_weekly_analysis(repo_id, week_start_date=week_start_date)
    except Exception as exc:
        await upsert_week_sync(
            db,
            repo_id,
            week_start_date,
            status="failed",
            error_message="Phân tích thất bại",
            analysis_error=str(exc),
            finished=True,
        )
        raise HTTPException(status_code=500, detail=f"Không thể phân tích tuần: {exc}") from exc

    commit_count = await get_week_sync_commit_count(db, repo_id, week_start_date)
    await upsert_week_sync(
        db,
        repo_id,
        week_start_date,
        status="success",
        commit_count=commit_count,
        finished=True,
    )
    return result
