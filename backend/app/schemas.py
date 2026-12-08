from pydantic import BaseModel, EmailStr, HttpUrl
from typing import Optional, List
from datetime import date, datetime


# ---------- Auth ----------
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Optional[UserOut] = None


# ---------- Group ----------
class GroupCreate(BaseModel):
    name: str


class GroupOut(BaseModel):
    id: int
    name: str
    owner_user_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Member ----------
class GroupListItem(GroupOut):
    member_count: int
    repo_count: int = 0
    repo_names: Optional[str] = None
    commit_count: int = 0
    last_synced_at: Optional[datetime] = None
    sync_status: str = "pending"


class MemberCreate(BaseModel):
    full_name: str
    mssv: Optional[str] = None
    class_name: Optional[str] = None
    github_username: Optional[str] = None


class MemberUpdate(BaseModel):
    full_name: Optional[str] = None
    mssv: Optional[str] = None
    class_name: Optional[str] = None
    github_username: Optional[str] = None


class MemberOut(BaseModel):
    id: int
    group_id: int
    full_name: str
    mssv: Optional[str] = None
    class_name: Optional[str] = None
    github_username: Optional[str] = None

    class Config:
        from_attributes = True


# ---------- Repository ----------
class RepositoryCreate(BaseModel):
    group_id: int
    repo_url: HttpUrl
    is_private: bool = False


class RepositoryOut(BaseModel):
    id: int
    group_id: int
    repo_url: str
    repo_owner: Optional[str] = None
    repo_name: Optional[str] = None
    is_private: bool
    sync_status: str
    sync_error: Optional[str] = None
    last_synced_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SyncRequest(BaseModel):
    week_date: date | None = None


class SyncResponse(BaseModel):
    job_id: str
    status: str


class SyncStatusOut(BaseModel):
    status: str
    last_synced_at: Optional[datetime] = None
    error_message: Optional[str] = None


# ---------- Stats ----------
class MemberStatOut(BaseModel):
    member_id: int
    full_name: str
    commit_count: int
    file_changed_count: int


# ---------- Graph ----------
class GraphNodeOut(BaseModel):
    id: int
    label: str
    github_username: Optional[str] = None


class GraphEdgeOut(BaseModel):
    source: int
    target: int
    weight: int
    shared_files: List[str] = []


class GraphOut(BaseModel):
    nodes: List[GraphNodeOut]
    edges: List[GraphEdgeOut]


class WeekStatusOut(BaseModel):
    week_start: date
    week_end: date
    status: str
    commit_count: int = 0
    member_count: int = 0
    node_count: int = 0
    edge_count: int = 0
    last_synced_at: Optional[datetime] = None
    error_message: Optional[str] = None
    analysis_error: Optional[str] = None


class DailyActivityOut(BaseModel):
    date: date
    commit_count: int = 0
    file_changed_count: int = 0
    member_count: int = 0


# ---------- Metrics ----------
class MemberMetricOut(BaseModel):
    member_id: int
    full_name: str
    degree_centrality: Optional[float] = None
    betweenness_centrality: Optional[float] = None
    commit_count: int
    file_changed_count: int


# ---------- Error ----------
class ErrorOut(BaseModel):
    detail: str
