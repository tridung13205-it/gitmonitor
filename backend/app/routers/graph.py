from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.crud import get_graph_edges, get_graph_nodes, get_group_by_id, get_repository_by_id
from app.schemas import GraphOut, GraphNodeOut, GraphEdgeOut
from app.auth import get_current_user
from app.models import Commit, User
from app.report_dates import local_midnight
from analysis.graph_builder import is_generated_path


router = APIRouter()


@router.get("/{repo_id}/graph", response_model=GraphOut)
async def get_graph(
    repo_id: int,
    week_start: date,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = await get_repository_by_id(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Không tìm thấy repository")
    group = await get_group_by_id(db, repo.group_id)
    if group.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Không có quyền xem đồ thị")

    week_start_date = week_start - timedelta(days=week_start.weekday())
    week_start_dt = local_midnight(week_start_date)
    week_end_dt = local_midnight(week_start_date + timedelta(days=7))

    edges = await get_graph_edges(db, repo_id, week_start_dt)
    nodes = await get_graph_nodes(db, group.id)
    nodes_by_id = {node.id: node for node in nodes}

    # Tính lại tệp chung cho từng cạnh để giao diện giải thích được vì sao có cạnh.
    result = await db.execute(
        select(Commit)
        .options(selectinload(Commit.files))
        .where(
            Commit.repository_id == repo_id,
            Commit.commit_time >= week_start_dt,
            Commit.commit_time < week_end_dt,
        )
    )
    files_by_username: dict[str, set[str]] = {}
    for commit in result.scalars():
        username = (commit.github_username or "").strip().lower()
        if not username:
            continue
        files_by_username.setdefault(username, set()).update(
            file.file_path
            for file in commit.files
            if file.file_path and not is_generated_path(file.file_path)
        )

    edge_rows = []
    for edge in edges:
        member_a = nodes_by_id.get(edge.member_a_id)
        member_b = nodes_by_id.get(edge.member_b_id)
        if member_a is None or member_b is None:
            continue
        username_a = (member_a.github_username or "").strip().lower()
        username_b = (member_b.github_username or "").strip().lower()
        shared_files = sorted(
            files_by_username.get(username_a, set()) & files_by_username.get(username_b, set())
        )
        edge_rows.append(
            GraphEdgeOut(
                source=edge.member_a_id,
                target=edge.member_b_id,
                weight=edge.weight,
                shared_files=shared_files,
            )
        )

    return GraphOut(
        nodes=[
            GraphNodeOut(
                id=node.id,
                label=node.full_name,
                github_username=node.github_username,
            )
            for node in nodes
        ],
        edges=edge_rows,
    )
