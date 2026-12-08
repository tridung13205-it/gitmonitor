-- ============================================
-- SCHEMA CƠ SỞ DỮ LIỆU (PostgreSQL)
-- Dự án: Hệ thống giám sát nhóm sinh viên GitHub
-- ============================================

-- 1. Bảng người dùng (giảng viên)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. Bảng nhóm sinh viên
CREATE TABLE groups (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    owner_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 3. Bảng thành viên nhóm
CREATE TABLE group_members (
    id SERIAL PRIMARY KEY,
    group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    full_name VARCHAR(255) NOT NULL,
    mssv VARCHAR(50),
    class VARCHAR(50),
    github_username VARCHAR(100),
    UNIQUE(group_id, github_username)
);

-- 4. Bảng repository được theo dõi
CREATE TABLE repositories (
    id SERIAL PRIMARY KEY,
    group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    repo_url VARCHAR(500) NOT NULL,
    repo_owner VARCHAR(255),
    repo_name VARCHAR(255),
    access_token_encrypted TEXT,          -- mã hóa, không lưu dạng text thuần
    is_private BOOLEAN DEFAULT FALSE,
    sync_status VARCHAR(50) DEFAULT 'pending', -- pending, success, failed
    last_synced_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(group_id, repo_url)
);

-- 5. Bảng commit thu thập từ GitHub
CREATE TABLE commits (
    id SERIAL PRIMARY KEY,
    repository_id INTEGER NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    sha VARCHAR(100) NOT NULL,
    author_name VARCHAR(255),
    author_email VARCHAR(255),
    github_username VARCHAR(100),
    commit_time TIMESTAMP WITH TIME ZONE,
    message TEXT,
    UNIQUE(repository_id, sha)
);

-- 6. Bảng tệp thay đổi trong mỗi commit
CREATE TABLE commit_files (
    id SERIAL PRIMARY KEY,
    commit_id INTEGER NOT NULL REFERENCES commits(id) ON DELETE CASCADE,
    file_path VARCHAR(500) NOT NULL,
    status VARCHAR(50),                   -- added, modified, removed, renamed
    UNIQUE(commit_id, file_path)
);

-- 7. Bảng cạnh đồ thị đồng sửa (theo tuần)
CREATE TABLE graph_edges (
    id SERIAL PRIMARY KEY,
    repository_id INTEGER NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    week_start DATE NOT NULL,             -- Thứ Hai của tuần
    member_a_id INTEGER NOT NULL REFERENCES group_members(id),
    member_b_id INTEGER NOT NULL REFERENCES group_members(id),
    weight INTEGER DEFAULT 1,             -- số tệp khác nhau
    UNIQUE(repository_id, week_start, member_a_id, member_b_id),
    CHECK (member_a_id <> member_b_id)
);

-- 8. Bảng chỉ số mạng (tính toán theo tuần)
CREATE TABLE member_metrics (
    id SERIAL PRIMARY KEY,
    repository_id INTEGER NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    week_start DATE NOT NULL,
    member_id INTEGER NOT NULL REFERENCES group_members(id),
    degree_centrality FLOAT,
    betweenness_centrality FLOAT,
    commit_count INTEGER DEFAULT 0,
    file_changed_count INTEGER DEFAULT 0,
    UNIQUE(repository_id, week_start, member_id)
);

-- ============================================
-- CHỈ MỤC (INDEX) ĐỂ TỐI ƯU TRUY VẤN
-- ============================================

CREATE INDEX idx_commits_repo_time ON commits(repository_id, commit_time);
CREATE INDEX idx_commit_files_commit ON commit_files(commit_id);
CREATE INDEX idx_graph_edges_repo_week ON graph_edges(repository_id, week_start);
CREATE INDEX idx_member_metrics_repo_week ON member_metrics(repository_id, week_start);
CREATE INDEX idx_repositories_group ON repositories(group_id);
CREATE INDEX idx_group_members_group ON group_members(group_id);
