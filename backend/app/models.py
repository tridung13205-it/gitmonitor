from sqlalchemy import (
    Column,
    Float,
    Integer,
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    groups = relationship("Group", back_populates="owner")


class Group(Base):
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    owner_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="groups")
    members = relationship("GroupMember", back_populates="group", cascade="all, delete-orphan")
    repositories = relationship("Repository", back_populates="group", cascade="all, delete-orphan")


class GroupMember(Base):
    __tablename__ = "group_members"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("groups.id", ondelete="CASCADE"), nullable=False)
    full_name = Column(String(255), nullable=False)
    mssv = Column(String(50), nullable=True)
    class_name = Column("class", String(50), nullable=True)
    github_username = Column(String(100), nullable=True)

    __table_args__ = (
        UniqueConstraint("group_id", "github_username", name="uq_group_github_username"),
    )

    group = relationship("Group", back_populates="members")


class Repository(Base):
    __tablename__ = "repositories"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("groups.id", ondelete="CASCADE"), nullable=False)
    repo_url = Column(String(500), nullable=False)
    repo_owner = Column(String(255), nullable=True)
    repo_name = Column(String(255), nullable=True)
    access_token_encrypted = Column(Text, nullable=True)
    is_private = Column(Boolean, default=False)
    sync_status = Column(String(50), default="pending")  # pending, running, success, failed
    sync_error = Column(Text, nullable=True)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("group_id", "repo_url", name="uq_group_repo_url"),
    )

    group = relationship("Group", back_populates="repositories")
    commits = relationship("Commit", back_populates="repository", cascade="all, delete-orphan")
    graph_edges = relationship("GraphEdge", back_populates="repository", cascade="all, delete-orphan")
    member_metrics = relationship("MemberMetric", back_populates="repository", cascade="all, delete-orphan")


class Commit(Base):
    __tablename__ = "commits"

    id = Column(Integer, primary_key=True, index=True)
    repository_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    sha = Column(String(100), nullable=False, index=True)
    author_name = Column(String(255), nullable=True)
    author_email = Column(String(255), nullable=True)
    github_username = Column(String(100), nullable=True)
    commit_time = Column(DateTime(timezone=True), nullable=False, index=True)
    message = Column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("repository_id", "sha", name="uq_repo_sha"),
    )

    repository = relationship("Repository", back_populates="commits")
    files = relationship("CommitFile", back_populates="commit", cascade="all, delete-orphan")


class CommitFile(Base):
    __tablename__ = "commit_files"

    id = Column(Integer, primary_key=True, index=True)
    commit_id = Column(Integer, ForeignKey("commits.id", ondelete="CASCADE"), nullable=False)
    file_path = Column(String(500), nullable=False)
    status = Column(String(50), nullable=True)  # added, modified, removed, renamed

    __table_args__ = (
        UniqueConstraint("commit_id", "file_path", name="uq_commit_file_path"),
    )

    commit = relationship("Commit", back_populates="files")


class GraphEdge(Base):
    __tablename__ = "graph_edges"

    id = Column(Integer, primary_key=True, index=True)
    repository_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    week_start = Column(DateTime(timezone=True), nullable=False, index=True)
    member_a_id = Column(Integer, ForeignKey("group_members.id", ondelete="CASCADE"), nullable=False)
    member_b_id = Column(Integer, ForeignKey("group_members.id", ondelete="CASCADE"), nullable=False)
    weight = Column(Integer, default=1)

    __table_args__ = (
        UniqueConstraint(
            "repository_id", "week_start", "member_a_id", "member_b_id",
            name="uq_repo_week_member_pair",
        ),
        CheckConstraint("member_a_id <> member_b_id", name="ck_members_different"),
    )

    repository = relationship("Repository", back_populates="graph_edges")
    member_a = relationship("GroupMember", foreign_keys=[member_a_id])
    member_b = relationship("GroupMember", foreign_keys=[member_b_id])


class MemberMetric(Base):
    __tablename__ = "member_metrics"

    id = Column(Integer, primary_key=True, index=True)
    repository_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    week_start = Column(DateTime(timezone=True), nullable=False, index=True)
    member_id = Column(Integer, ForeignKey("group_members.id", ondelete="CASCADE"), nullable=False)
    degree_centrality = Column(Float, nullable=True)
    betweenness_centrality = Column(Float, nullable=True)
    commit_count = Column(Integer, default=0)
    file_changed_count = Column(Integer, default=0)

    __table_args__ = (
        UniqueConstraint(
            "repository_id", "week_start", "member_id",
            name="uq_repo_week_member_metric",
        ),
    )

    repository = relationship("Repository", back_populates="member_metrics")
    member = relationship("GroupMember")


class WeekSync(Base):
    """Trạng thái đồng bộ và phân tích theo từng repo/tuần."""

    __tablename__ = "week_sync"

    id = Column(Integer, primary_key=True, index=True)
    repository_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    week_start = Column(DateTime(timezone=True), nullable=False, index=True)
    status = Column(String(50), default="pending")  # running, success, failed
    commit_count = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    analysis_error = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("repository_id", "week_start", name="uq_repo_week_sync"),
    )

    repository = relationship("Repository")
