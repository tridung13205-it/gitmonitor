from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import case, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas import GroupCreate, GroupListItem, GroupOut
from app.crud import create_group, get_group_by_id, update_group, delete_group
from app.auth import get_current_user
from app.models import Commit, Group, GroupMember, Repository, User


router = APIRouter()


@router.post("/", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
async def create_group_endpoint(
    group_in: GroupCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await create_group(db, group_in, current_user.id)


@router.get("/", response_model=list[GroupListItem])
async def list_groups(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    member_count = select(func.count(GroupMember.id)).where(
        GroupMember.group_id == Group.id
    ).scalar_subquery()
    repo_count = select(func.count(Repository.id)).where(
        Repository.group_id == Group.id
    ).scalar_subquery()
    commit_count = (
        select(func.count(Commit.id))
        .join(Repository, Commit.repository_id == Repository.id)
        .where(Repository.group_id == Group.id)
        .scalar_subquery()
    )
    last_synced_at = select(func.max(Repository.last_synced_at)).where(
        Repository.group_id == Group.id
    ).scalar_subquery()
    repo_names = select(
        func.string_agg(
            func.coalesce(Repository.repo_name, Repository.repo_url), ", "
        )
    ).where(Repository.group_id == Group.id).scalar_subquery()
    sync_status = case(
        (exists().where(Repository.group_id == Group.id, Repository.sync_status == "running"), "running"),
        (exists().where(Repository.group_id == Group.id, Repository.sync_status == "failed"), "failed"),
        (exists().where(Repository.group_id == Group.id, Repository.sync_status == "success"), "success"),
        else_="pending",
    )
    result = await db.execute(
        select(
            Group.id,
            Group.name,
            Group.owner_user_id,
            Group.created_at,
            member_count.label("member_count"),
            repo_count.label("repo_count"),
            commit_count.label("commit_count"),
            last_synced_at.label("last_synced_at"),
            repo_names.label("repo_names"),
            sync_status.label("sync_status"),
        )
        .where(Group.owner_user_id == current_user.id)
        .order_by(Group.id)
    )
    return result.mappings().all()


@router.get("/{group_id}", response_model=GroupOut)
async def get_group(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    group = await get_group_by_id(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm")
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền truy cập nhóm này")
    return group


@router.put("/{group_id}", response_model=GroupOut)
async def update_group_endpoint(
    group_id: int,
    name: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    group = await get_group_by_id(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm")
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền sửa nhóm này")
    return await update_group(db, group, name)


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group_endpoint(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    group = await get_group_by_id(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm")
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xóa nhóm này")
    await delete_group(db, group)
    return None
