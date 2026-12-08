from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.crud import get_member_metrics, get_repository_by_id
from app.schemas import MemberMetricOut
from app.auth import get_current_user
from app.models import User
from datetime import date
from app.report_dates import local_midnight


router = APIRouter()


@router.get("/{repo_id}/metrics")
async def get_metrics(
    repo_id: int,
    week_start: date,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = await get_repository_by_id(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Không tìm thấy repository")
    from app.crud import get_group_by_id
    group = await get_group_by_id(db, repo.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xem chỉ số")

    metrics = await get_member_metrics(db, repo_id, local_midnight(week_start))

    # Lấy danh sách thành viên để hiển thị tên
    from app.crud import get_members_by_group
    members = await get_members_by_group(db, group.id)
    member_map = {m.id: m for m in members}

    results = []
    for m in metrics:
        member = member_map.get(m.member_id)
        results.append({
            "member_id": m.member_id,
            "full_name": member.full_name if member else "Không xác định",
            "degree_centrality": m.degree_centrality,
            "betweenness_centrality": m.betweenness_centrality,
            "commit_count": m.commit_count,
            "file_changed_count": m.file_changed_count,
        })
    return results
