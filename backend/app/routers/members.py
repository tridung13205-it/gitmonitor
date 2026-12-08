from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas import MemberCreate, MemberUpdate, MemberOut
from app.analysis_jobs import recompute_group_analysis
from app.crud import (
    create_member,
    get_members_by_group,
    get_member_by_id,
    update_member,
    delete_member,
    get_group_by_id,
)
from app.auth import get_current_user
from app.models import User


router = APIRouter()


@router.post("/groups/{group_id}/members", response_model=MemberOut, status_code=status.HTTP_201_CREATED)
async def create_member_endpoint(
    group_id: int,
    member_in: MemberCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    group = await get_group_by_id(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm")
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền thêm thành viên")
    member = await create_member(db, group_id, member_in)
    background_tasks.add_task(recompute_group_analysis, group_id)
    return member


@router.get("/groups/{group_id}/members", response_model=list[MemberOut])
async def list_members(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    group = await get_group_by_id(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm")
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xem thành viên")
    return await get_members_by_group(db, group_id)


@router.put("/members/{member_id}", response_model=MemberOut)
async def update_member_endpoint(
    member_id: int,
    member_in: MemberUpdate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    member = await get_member_by_id(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Không tìm thấy thành viên")
    group = await get_group_by_id(db, member.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền sửa thành viên")
    updated = await update_member(db, member, member_in)
    background_tasks.add_task(recompute_group_analysis, member.group_id)
    return updated


@router.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member_endpoint(
    member_id: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    member = await get_member_by_id(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Không tìm thấy thành viên")
    group = await get_group_by_id(db, member.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xóa thành viên")
    group_id = member.group_id
    await delete_member(db, member)
    background_tasks.add_task(recompute_group_analysis, group_id)
    return None
