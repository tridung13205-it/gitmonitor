from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.config import settings
from app.database import engine, Base
from app.routers import auth, groups, members, repositories, stats, graph, metrics, export_csv


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Nâng cấp cột đã tồn tại ở volume cũ mà không xóa dữ liệu.
        await conn.execute(text("""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM pg_attribute
                    WHERE attrelid = 'member_metrics'::regclass
                      AND attname IN ('degree_centrality', 'betweenness_centrality')
                      AND atttypid <> 'double precision'::regtype
                ) THEN
                    ALTER TABLE member_metrics
                        ALTER COLUMN degree_centrality TYPE double precision,
                        ALTER COLUMN betweenness_centrality TYPE double precision;
                END IF;
            END $$;
        """))
        await conn.execute(text(
            "ALTER TABLE repositories ADD COLUMN IF NOT EXISTS sync_error TEXT"
        ))
        # Đồng bộ chạy trong tiến trình API, nên tác vụ đang chạy bị dừng khi API khởi động lại.
        reason = "Đồng bộ bị gián đoạn khi API khởi động lại. Hãy thử lại."
        await conn.execute(text(
            "UPDATE week_sync SET status = 'failed', error_message = :reason, finished_at = now() "
            "WHERE status = 'running'"
        ), {"reason": reason})
        await conn.execute(text(
            "UPDATE repositories SET sync_status = 'failed', sync_error = :reason "
            "WHERE sync_status = 'running'"
        ), {"reason": reason})


app = FastAPI(
    title="GitHub Group Monitor API",
    description="Hệ thống giám sát và phân tích hoạt động nhóm sinh viên trên GitHub",
    version="0.1.0",
)

# Chỉ cho phép frontend đã khai báo; localhost chỉ dùng khi chạy môi trường phát triển/test.
allowed_origins = [
    origin.strip().rstrip("/")
    for origin in settings.CORS_ORIGINS.split(",")
    if origin.strip() and origin.strip() != "*"
]
if settings.ENV != "production":
    allowed_origins.extend(["http://localhost:3000", "http://127.0.0.1:3000"])

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    await init_db()


# Đăng ký routers
app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(groups.router, prefix="/groups", tags=["Groups"])
app.include_router(members.router, tags=["Members"])
app.include_router(repositories.router, prefix="/repositories", tags=["Repositories"])
app.include_router(stats.router, prefix="/repositories", tags=["Stats"])
app.include_router(graph.router, prefix="/repositories", tags=["Graph"])
app.include_router(metrics.router, prefix="/repositories", tags=["Metrics"])
app.include_router(export_csv.router, prefix="/repositories", tags=["Export"])


@app.get("/")
async def root():
    return {"message": "GitHub Group Monitor API is running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
