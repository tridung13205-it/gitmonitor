from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import csv
import io
from app.database import get_db
from app.crud import (
    get_commit_stats_by_week,
    get_group_by_id,
    get_member_metrics,
    get_repository_by_id,
)
from app.auth import get_current_user
from app.models import User
from app.report_dates import local_midnight
from datetime import date


router = APIRouter()


@router.get("/{repo_id}/export-csv")
async def export_csv(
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
        raise HTTPException(status_code=403, detail="Không có quyền xuất CSV")

    if week_end < week_start:
        raise HTTPException(status_code=400, detail="Ngày kết thúc phải từ ngày bắt đầu trở đi")
    stats = await get_commit_stats_by_week(db, repo_id, group.id, week_start, week_end)
    metrics = await get_member_metrics(db, repo_id, local_midnight(week_start))
    metrics_by_member = {metric.member_id: metric for metric in metrics}

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Tuần",
        "Nhóm",
        "Repository",
        "Thành viên",
        "Số commit",
        "Số tệp đã thay đổi",
        "Độ trung tâm bậc",
        "Độ trung tâm trung gian",
    ])

    for s in stats:
        metric = metrics_by_member.get(s.get("member_id"))
        degree = metric.degree_centrality if metric else None
        betweenness = metric.betweenness_centrality if metric else None
        writer.writerow([
            week_start,
            group.name,
            repo.repo_name or repo.repo_url,
            s["full_name"],
            s.get("commit_count", 0),
            s.get("file_changed_count", 0),
            "" if degree is None else round(degree, 4),
            "" if betweenness is None else round(betweenness, 4),
        ])

    output.seek(0)
    # Thêm UTF-8 BOM để Excel nhận diện đúng mã hóa và không hỏng font tiếng Việt
    csv_content = "\ufeff" + output.getvalue()
    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="thong_ke_{repo_id}_{week_start}_den_{week_end}.csv"'
        },
    )
