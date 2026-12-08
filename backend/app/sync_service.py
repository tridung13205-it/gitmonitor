from datetime import date, datetime, timedelta, timezone
from dateutil import parser as dateutil_parser
from app.database import AsyncSessionLocal
from app.github_client import GitHubClient
from app.repo_url import parse_github_repo_url
from app.report_dates import VIETNAM_TIME, local_midnight, week_start_of
from app.crud import (
    clear_analysis_for_repository,
    commit_exists,
    create_commit,
    create_commit_file,
    get_repository_by_id,
    get_week_starts_with_commits,
    get_week_sync_commit_count,
    lock_group_analysis,
    update_repo_sync_status,
    upsert_week_sync,
)
from analysis.weekly_analysis import run_weekly_analysis
import logging

logger = logging.getLogger(__name__)


def _parse_github_time(time_str: str) -> datetime:
    """Chuyển chuỗi thời gian GitHub ISO8601 thành datetime UTC."""
    if not time_str:
        return datetime.now(timezone.utc)
    dt = dateutil_parser.isoparse(time_str)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _is_merge_commit(commit_data: dict) -> bool:
    return len(commit_data.get("parents") or []) > 1


def _is_bot_commit(commit_data: dict) -> bool:
    author = commit_data.get("author") or {}
    login = (author.get("login") or "").lower()
    return author.get("type") == "Bot" or login.endswith("[bot]") or login.endswith("-bot")


async def _mark_failed(repository_id: int, message: str, week_start_date: date | None) -> None:
    async with AsyncSessionLocal() as db:
        repo = await get_repository_by_id(db, repository_id)
        if repo is not None:
            await update_repo_sync_status(db, repo, "failed", error_message=message)
        if week_start_date is not None:
            await upsert_week_sync(
                db,
                repository_id,
                week_start_date,
                status="failed",
                error_message=message,
                finished=True,
            )


async def sync_repository(
    repository_id: int, github_token: str | None = None, *, week_date: date | None = None
) -> dict:
    """
    Đồng bộ dữ liệu GitHub cho một repository, sau đó tự động phân tích tuần.

    - Chạy ở mức 1 tiến trình, lưu trạng thái vào DB, có thể chạy lại khi lỗi.
    - Nếu truyền `week_date`, chỉ đồng bộ tuần chứa ngày đó và phân tích đúng tuần.
    - Nếu không truyền, đồng bộ toàn bộ lịch sử rồi phân tích các tuần có commit
      (giới hạn 104 tuần gần nhất để tránh xử lý quá lâu).
    """
    week_start_date = week_start_of(week_date) if week_date is not None else None
    weeks: list[date] = [week_start_date] if week_start_date else []
    commit_counts: dict[date, int] = {}
    total_commits = 0

    try:
        async with AsyncSessionLocal() as db:
            repo = await get_repository_by_id(db, repository_id)
            if not repo:
                logger.error("Repository %s không tồn tại", repository_id)
                return {"status": "failed", "error": "Repository không tồn tại"}

            await update_repo_sync_status(db, repo, "running")
            if week_start_date is not None:
                await upsert_week_sync(db, repository_id, week_start_date, status="running")

            client = GitHubClient(token=github_token)

            owner, repo_name = parse_github_repo_url(repo.repo_url)

            since = until = None
            if week_start_date is not None:
                since = local_midnight(week_start_date).astimezone(timezone.utc)
                until = local_midnight(week_start_date + timedelta(days=7)).astimezone(timezone.utc)

            await client.check_access(owner, repo_name)

            page = 1
            while True:
                commits, next_url = await client.get_commits(
                    owner=owner,
                    repo=repo_name,
                    since=since.isoformat() if since else None,
                    until=until.isoformat() if until else None,
                    page=page,
                    per_page=100,
                )
                if not commits:
                    break

                for commit_data in commits:
                    sha = commit_data.get("sha")
                    if not sha:
                        continue

                    # Bỏ qua commit merge và tài khoản bot để không làm sai lệch thống kê.
                    if _is_merge_commit(commit_data) or _is_bot_commit(commit_data):
                        continue

                    if await commit_exists(db, repository_id, sha):
                        continue

                    commit_info = commit_data.get("commit", {})
                    author_info = commit_info.get("author", {})
                    commit_time_str = author_info.get("date")
                    commit_time = (
                        _parse_github_time(commit_time_str)
                        if commit_time_str
                        else datetime.now(timezone.utc)
                    )
                    if since is not None and until is not None and not since <= commit_time < until:
                        continue

                    files = await client.get_commit_files(owner, repo_name, sha)
                    commit_week = week_start_of(commit_time.astimezone(VIETNAM_TIME).date())
                    await lock_group_analysis(db, repo.group_id)
                    await clear_analysis_for_repository(db, repository_id, commit_week)
                    db_commit = await create_commit(
                        db=db,
                        repository_id=repository_id,
                        sha=sha,
                        author_name=author_info.get("name"),
                        author_email=author_info.get("email"),
                        github_username=(commit_data.get("author") or {}).get("login"),
                        commit_time=commit_time,
                        message=commit_info.get("message"),
                    )

                    for file_info in files:
                        await create_commit_file(
                            db=db,
                            commit_id=db_commit.id,
                            file_path=file_info.get("filename", ""),
                            status=file_info.get("status"),
                        )
                    await db.commit()
                    total_commits += 1

                if not next_url:
                    break
                page += 1
                if page > 100:
                    raise RuntimeError("Phạm vi đồng bộ quá lớn. Hãy chọn từng tuần để thử lại.")

            if week_start_date is None:
                weeks = await get_week_starts_with_commits(db, repository_id)
            for week in weeks:
                commit_counts[week] = await get_week_sync_commit_count(
                    db, repository_id, week
                )

    except PermissionError as e:
        await _mark_failed(repository_id, str(e), week_start_date)
        logger.error("Lỗi quyền truy cập GitHub repo %s: %s", repository_id, e)
        return {"status": "failed", "error": str(e)}
    except FileNotFoundError as e:
        await _mark_failed(repository_id, str(e), week_start_date)
        logger.error("Không tìm thấy repo/commit %s: %s", repository_id, e)
        return {"status": "failed", "error": str(e)}
    except Exception as e:
        logger.exception("Lỗi không xác định khi sync repo %s: %s", repository_id, e)
        await _mark_failed(repository_id, str(e), week_start_date)
        return {"status": "failed", "error": str(e)}

    # Phân tích từng tuần bằng session riêng để không giữ giao dịch khi gọi NetworkX.
    analysis_errors: dict[date, str] = {}
    for week in weeks:
        try:
            await run_weekly_analysis(repository_id, week_start_date=week)
        except Exception as e:  # pragma: no cover - phụ thuộc dữ liệu thật
            analysis_errors[week] = str(e)
            logger.exception("Phân tích tuần %s repo %s thất bại", week, repository_id)

    async with AsyncSessionLocal() as db:
        for week in weeks:
            await upsert_week_sync(
                db,
                repository_id,
                week,
                status="success",
                commit_count=commit_counts.get(week, 0),
                analysis_error=analysis_errors.get(week),
                finished=True,
            )
        repo = await get_repository_by_id(db, repository_id)
        if repo is not None:
            warning = None
            if analysis_errors:
                warning = (
                    "Đồng bộ thành công nhưng phân tích lỗi ở "
                    + ", ".join(sorted(week.isoformat() for week in analysis_errors))
                )
            await update_repo_sync_status(db, repo, "success", error_message=warning)

    logger.info(
        "Đồng bộ repository %s: %s commit mới, phân tích %s tuần",
        repository_id,
        total_commits,
        len(weeks),
    )
    return {
        "status": "success",
        "commits_synced": total_commits,
        "weeks_analyzed": [week.isoformat() for week in weeks],
        "analysis_warnings": {
            week.isoformat(): message for week, message in analysis_errors.items()
        },
    }
