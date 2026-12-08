'use client'

import Link from 'next/link'
import { useSearchParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { apiClient, apiErrorMessage } from '@/lib/api'
import GraphVisualization from '@/components/GraphVisualization'

interface Group {
  id: number
  name: string
  member_count?: number
}

interface Repository {
  id: number
  group_id: number
  repo_url: string
  repo_owner?: string | null
  repo_name?: string | null
  is_private: boolean
  sync_status: string
  sync_error?: string | null
  last_synced_at?: string | null
}

interface MemberStat {
  member_id: number | null
  full_name: string
  commit_count: number
  file_changed_count: number
}

interface Contribution {
  member_id: number | null
  github_username: string | null
  sha: string
  summary: string
  committed_at: string
  files: { path: string; status: string | null }[]
}

interface GraphNode {
  id: number
  label: string
  github_username?: string | null
}

interface GraphEdge {
  source: number
  target: number
  weight: number
  shared_files?: string[]
}

interface MemberMetric {
  member_id: number
  full_name: string
  degree_centrality?: number
  betweenness_centrality?: number
  commit_count: number
  file_changed_count: number
}

interface DailyActivity {
  date: string
  commit_count: number
  file_changed_count: number
  member_count: number
}

interface WeekStatus {
  week_start: string
  week_end: string
  status: string
  commit_count: number
  member_count: number
  node_count: number
  edge_count: number
  last_synced_at?: string | null
  error_message?: string | null
  analysis_error?: string | null
}

const WEEKDAY_LABELS = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN']

const fileStatusLabels: Record<string, string> = {
  added: 'Thêm mới',
  modified: 'Chỉnh sửa',
  removed: 'Xóa',
  renamed: 'Đổi tên',
  copied: 'Sao chép',
}

const dateTimeFormatter = new Intl.DateTimeFormat('vi-VN', {
  dateStyle: 'short',
  timeStyle: 'short',
  timeZone: 'Asia/Ho_Chi_Minh',
})

const dayFormatter = new Intl.DateTimeFormat('vi-VN', {
  day: '2-digit',
  month: '2-digit',
  timeZone: 'UTC',
})

const statusInfo: Record<string, { label: string; tone: string }> = {
  loading: {
    label: 'Đang tải dữ liệu của tuần…',
    tone: 'bg-gray-50 border-gray-200 text-gray-700',
  },
  not_synced: {
    label: 'Tuần này chưa được đồng bộ',
    tone: 'bg-gray-50 border-gray-200 text-gray-700',
  },
  running: {
    label: 'Đang đồng bộ và phân tích dữ liệu…',
    tone: 'bg-amber-50 border-amber-200 text-amber-800',
  },
  failed: {
    label: 'Đồng bộ thất bại',
    tone: 'bg-red-50 border-red-200 text-red-700',
  },
  empty: {
    label: 'Đã đồng bộ nhưng tuần này không có commit',
    tone: 'bg-gray-50 border-gray-200 text-gray-700',
  },
  needs_analysis: {
    label: 'Có commit nhưng chưa có kết quả phân tích đồ thị',
    tone: 'bg-blue-50 border-blue-200 text-blue-800',
  },
  no_edges: {
    label: 'Có commit nhưng chưa có hai thành viên nào sửa chung tệp',
    tone: 'bg-amber-50 border-amber-200 text-amber-800',
  },
  ready: {
    label: 'Đã đồng bộ và phân tích xong',
    tone: 'bg-emerald-50 border-emerald-200 text-emerald-800',
  },
}

function getWeekStart(day: string): string {
  const date = new Date(`${day}T00:00:00Z`)
  if (Number.isNaN(date.getTime())) return day
  date.setUTCDate(date.getUTCDate() - ((date.getUTCDay() + 6) % 7))
  return date.toISOString().slice(0, 10)
}

function addDays(day: string, amount: number): string {
  const date = new Date(`${day}T00:00:00Z`)
  date.setUTCDate(date.getUTCDate() + amount)
  return date.toISOString().slice(0, 10)
}

function githubBase(repoUrl?: string | null): string | null {
  if (!repoUrl) return null
  const match = repoUrl.match(/^https:\/\/github\.com\/[\w.-]+\/[\w.-]+/i)
  return match ? match[0].replace(/\.git$/i, '').replace(/\/$/, '') : null
}

function repoLabel(repo: Repository): string {
  if (repo.repo_owner && repo.repo_name) return `${repo.repo_owner}/${repo.repo_name}`
  const match = repo.repo_url.match(/github\.com\/([^/]+)\/([^/]+?)(?:\.git)?\/?$/i)
  return match ? `${match[1]}/${match[2]}` : repo.repo_url
}

function emptyWeekStatus(weekStart: string): WeekStatus {
  return {
    week_start: weekStart,
    week_end: addDays(weekStart, 6),
    status: 'running',
    commit_count: 0,
    member_count: 0,
    node_count: 0,
    edge_count: 0,
  }
}

export default function GroupDashboardPage({
  params,
}: {
  params: { groupId: string }
}) {
  const groupId = parseInt(params.groupId)
  const searchParams = useSearchParams()
  const requestedRepoId = Number(searchParams.get('repo_id'))
  const requestedWeek = searchParams.get('week_start') ?? ''
  const today = new Date(Date.now() + 7 * 60 * 60 * 1000).toISOString().slice(0, 10)
  const validWeek = /^\d{4}-\d{2}-\d{2}$/.test(requestedWeek) &&
    !Number.isNaN(Date.parse(`${requestedWeek}T00:00:00Z`))
  const weekStart = getWeekStart(validWeek ? requestedWeek : today)
  const weekEnd = addDays(weekStart, 6)

  const [group, setGroup] = useState<Group | null>(null)
  const [repositories, setRepositories] = useState<Repository[]>([])
  const selectedRepo = group?.id === groupId
    ? repositories.find((repo) => repo.id === requestedRepoId) ?? repositories[0]
    : undefined
  const selectedRepoId = selectedRepo?.id ?? null
  const [stats, setStats] = useState<MemberStat[]>([])
  const [contributions, setContributions] = useState<Contribution[]>([])
  const [graph, setGraph] = useState<{ nodes: GraphNode[]; edges: GraphEdge[] } | null>(null)
  const [metrics, setMetrics] = useState<MemberMetric[]>([])
  const [daily, setDaily] = useState<DailyActivity[]>([])
  const [weekStatus, setWeekStatus] = useState<WeekStatus | null>(null)

  const [loadingGroup, setLoadingGroup] = useState(true)
  const [loadingReport, setLoadingReport] = useState(true)
  const [syncing, setSyncing] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    setLoadingGroup(true)
    setError('')
    setGroup(null)

    async function loadGroup() {
      try {
        const [groupResponse, repoResponse] = await Promise.all([
          apiClient.get<Group>(`/groups/${groupId}`, { signal }),
          apiClient.get<Repository[]>('/repositories/', { signal, params: { group_id: groupId } }),
        ])
        if (signal.aborted) return
        setGroup(groupResponse.data)
        setRepositories(repoResponse.data)
      } catch (err) {
        if (!signal.aborted) setError(apiErrorMessage(err, 'Không thể tải thông tin nhóm hoặc repo'))
      } finally {
        if (!signal.aborted) setLoadingGroup(false)
      }
    }

    loadGroup()
    return () => controller.abort()
  }, [groupId])

  useEffect(() => {
    if (selectedRepoId === null) return
    const controller = new AbortController()
    const { signal } = controller
    const base = `/repositories/${selectedRepoId}`
    const params = { week_start: weekStart }

    setLoadingReport(true)
    setError('')
    setStats([])
    setContributions([])
    setGraph(null)
    setMetrics([])
    setDaily([])
    setWeekStatus(null)

    async function loadReport() {
      try {
        const [statusResponse, statsResponse, graphResponse, metricsResponse, contributionsResponse, dailyResponse] =
          await Promise.all([
            apiClient.get<WeekStatus>(`${base}/week-status`, { signal, params }),
            apiClient.get<MemberStat[]>(`${base}/stats`, { signal, params: { ...params, week_end: weekEnd } }),
            apiClient.get<{ nodes: GraphNode[]; edges: GraphEdge[] }>(`${base}/graph`, { signal, params }),
            apiClient.get<MemberMetric[]>(`${base}/metrics`, { signal, params }),
            apiClient.get<Contribution[]>(`${base}/contributions`, { signal, params: { ...params, week_end: weekEnd } }),
            apiClient.get<DailyActivity[]>(`${base}/daily`, { signal, params: { ...params, week_end: weekEnd } }),
          ])
        if (signal.aborted) return
        setWeekStatus(statusResponse.data)
        setStats(statsResponse.data)
        setGraph(graphResponse.data)
        setMetrics(metricsResponse.data)
        setContributions(contributionsResponse.data)
        setDaily(dailyResponse.data)
      } catch (err) {
        if (!signal.aborted) setError(apiErrorMessage(err, 'Không thể tải dữ liệu của tuần đã chọn'))
      } finally {
        if (!signal.aborted) setLoadingReport(false)
      }
    }

    loadReport()
    return () => controller.abort()
  }, [selectedRepoId, weekStart, weekEnd, refreshKey])

  useEffect(() => {
    if (selectedRepoId === null || weekStatus?.status !== 'running') return
    let cancelled = false

    const timer = window.setInterval(async () => {
      try {
        const response = await apiClient.get<WeekStatus>(
          `/repositories/${selectedRepoId}/week-status`,
          { params: { week_start: weekStart } }
        )
        if (cancelled) return
        if (response.data.status !== 'running') {
          window.clearInterval(timer)
          setRefreshKey((key) => key + 1)
        }
      } catch {
        // Lần poll sau sẽ thử lại; không làm gián đoạn trang.
      }
    }, 2000)

    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [selectedRepoId, weekStart, weekStatus?.status])

  const changeFilters = (repoId: number | null, week: string) => {
    if (repoId === selectedRepoId && week === weekStart) return
    const url = new URL(window.location.href)
    if (repoId !== null) url.searchParams.set('repo_id', String(repoId))
    url.searchParams.set('week_start', week)
    setLoadingReport(true)
    setWeekStatus(null)
    window.history.replaceState(null, '', url)
  }

  const handleSync = async () => {
    if (!selectedRepoId) return
    setSyncing(true)
    setError('')
    try {
      await apiClient.post(`/repositories/${selectedRepoId}/sync`, { week_date: weekStart })
      setWeekStatus(emptyWeekStatus(weekStart))
    } catch (err) {
      setError(apiErrorMessage(err, 'Không thể bắt đầu đồng bộ'))
    } finally {
      setSyncing(false)
    }
  }

  const handleAnalyze = async () => {
    if (!selectedRepoId) return
    setAnalyzing(true)
    setError('')
    try {
      await apiClient.post(`/repositories/${selectedRepoId}/analyze`, null, {
        params: { week_start: weekStart },
      })
      setRefreshKey((key) => key + 1)
    } catch (err) {
      setError(apiErrorMessage(err, 'Không thể phân tích tuần này'))
    } finally {
      setAnalyzing(false)
    }
  }

  const handleExportCSV = async () => {
    if (!selectedRepoId) return
    setError('')
    try {
      const res = await apiClient.get(
        `/repositories/${selectedRepoId}/export-csv?week_start=${weekStart}&week_end=${weekEnd}`,
        { responseType: 'blob' }
      )
      const url = window.URL.createObjectURL(res.data)
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `thong_ke_${weekStart}_den_${weekEnd}.csv`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => window.URL.revokeObjectURL(url), 0)
    } catch (err) {
      setError(apiErrorMessage(err, 'Không thể xuất CSV'))
    }
  }

  const mappedStats = stats.filter((item) => item.member_id !== null)
  const unmappedCommits = contributions.filter((commit) => commit.member_id === null)
  const totalCommits = weekStatus?.commit_count ?? stats.reduce((sum, item) => sum + item.commit_count, 0)
  const totalFiles = mappedStats.reduce((sum, item) => sum + item.file_changed_count, 0)
  const activeMembers = mappedStats.filter((item) => item.commit_count > 0).length
  const pairCount = graph?.edges.length ?? weekStatus?.edge_count ?? 0
  const repoGithubUrl = githubBase(selectedRepo?.repo_url)
  const maxDailyCommits = Math.max(1, ...daily.map((day) => day.commit_count))

  const handleLogout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('user')
    window.location.href = '/login'
  }

  const status = weekStatus?.status ?? (loadingReport ? 'loading' : 'not_synced')
  const statusMeta = statusInfo[status] ?? statusInfo.not_synced
  const canAnalyze = status === 'needs_analysis' && (weekStatus?.member_count ?? 0) > 0

  if (loadingGroup) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gray-50">
        <div className="h-12 w-12 animate-spin rounded-full border-b-2 border-blue-600" />
      </div>
    )
  }

  if (!group || repositories.length === 0) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-gray-50">
        <div className="text-center">
          {error ? (
            <p role="alert" className="mb-4 text-red-700">{error}</p>
          ) : (
            <>
              <h2 className="mb-2 text-xl font-bold text-gray-800">Chưa có repo</h2>
              <p className="mb-4 text-gray-600">Nhóm này chưa thêm repo GitHub.</p>
              <Link
                href={`/repositories?group_id=${groupId}`}
                className="rounded-lg bg-blue-600 px-5 py-2.5 font-medium text-white hover:bg-blue-700"
              >
                Thêm repo
              </Link>
            </>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="sticky top-0 z-10 border-b border-gray-200 bg-white px-4 py-3 sm:px-6">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <Link href="/dashboard" className="font-medium text-gray-600 hover:text-blue-600">
              ← Tổng quan
            </Link>
            <span className="text-gray-300">/</span>
            <Link href={`/groups?group_id=${groupId}`} className="text-gray-600 hover:text-blue-600">Nhóm</Link>
            <span className="text-gray-300">/</span>
            <Link href={`/repositories?group_id=${groupId}`} className="text-gray-600 hover:text-blue-600">
              Repo
            </Link>
            <span className="text-gray-300">/</span>
            <span className="font-semibold text-gray-800">{group.name}</span>
          </div>
          <button
            onClick={handleLogout}
            className="rounded px-3 py-1 text-sm font-medium text-red-600 hover:bg-red-50 hover:text-red-800"
          >
            Đăng xuất
          </button>
        </div>
      </nav>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        <div className="mb-5">
          <h1 className="text-2xl font-bold text-gray-800">Chi tiết nhóm: {group.name}</h1>
          <p className="mt-1 text-sm text-gray-600">
            Tuần {weekStart} → {weekEnd} · Thứ Hai đến Chủ Nhật, múi giờ Asia/Ho_Chi_Minh
          </p>
        </div>

        {error && (
          <div className="mb-5 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <section className="mb-5 rounded-xl border border-gray-100 bg-white p-4 shadow sm:p-5">
          <div className="flex flex-wrap items-end gap-3">
            <label className="text-sm font-medium text-gray-700">
              <span className="mb-1 block">Chọn tuần</span>
              <input
                type="date"
                value={weekStart}
                disabled={syncing || analyzing}
                onChange={(event) => {
                  if (event.target.value) changeFilters(selectedRepoId, getWeekStart(event.target.value))
                }}
                className="rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-blue-500"
              />
            </label>
            <label className="text-sm font-medium text-gray-700">
              <span className="mb-1 block">Repo</span>
              <select
                value={selectedRepoId ?? ''}
                disabled={syncing || analyzing}
                onChange={(event) => changeFilters(Number(event.target.value), weekStart)}
                className="rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-blue-500"
              >
                {repositories.map((repo) => (
                  <option key={repo.id} value={repo.id}>
                    {repoLabel(repo)}
                  </option>
                ))}
              </select>
            </label>

            <div className="flex flex-wrap gap-2">
              <button
                onClick={handleSync}
                disabled={syncing || loadingReport || status === 'running'}
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-700 disabled:opacity-50"
              >
                {syncing || status === 'running' ? 'Đang đồng bộ…' : 'Đồng bộ tuần này'}
              </button>
              {canAnalyze && (
                <button
                  onClick={handleAnalyze}
                  disabled={analyzing}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-700 disabled:opacity-50"
                >
                  {analyzing ? 'Đang phân tích…' : 'Phân tích tuần này'}
                </button>
              )}
              <button
                onClick={handleExportCSV}
                disabled={loadingReport || syncing || analyzing || status === 'running'}
                className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-emerald-700 disabled:opacity-50"
              >
                Xuất CSV
              </button>
            </div>
          </div>

          <div className={`mt-4 rounded-lg border px-3 py-2 text-sm ${statusMeta.tone}`}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span>{statusMeta.label}</span>
              <span className="text-xs">
                {weekStatus?.last_synced_at
                  ? `Repo đồng bộ lần cuối: ${dateTimeFormatter.format(new Date(weekStatus.last_synced_at))}`
                  : 'Chưa có lần đồng bộ nào'}
              </span>
            </div>
            {status === 'failed' && weekStatus?.error_message && (
              <p className="mt-1 text-xs">Lý do: {weekStatus.error_message}</p>
            )}
            {weekStatus?.analysis_error && (
              <p className="mt-1 text-xs">Lỗi phân tích: {weekStatus.analysis_error}</p>
            )}
          </div>

          {selectedRepo && (
            <p className="mt-3 break-all text-xs text-gray-500">
              <a
                href={selectedRepo.repo_url}
                target="_blank"
                rel="noreferrer"
                className="text-blue-700 underline"
              >
                {selectedRepo.repo_url}
              </a>
              {selectedRepo.is_private && ' · Repo riêng tư'}
            </p>
          )}
        </section>

        <div className="mb-5 grid grid-cols-2 gap-3 lg:grid-cols-4">
          <div className="rounded-xl border border-gray-100 bg-white p-4 shadow">
            <p className="text-xs font-medium text-gray-500">Thành viên có hoạt động</p>
            <p className="mt-1 text-2xl font-bold text-blue-600">{activeMembers}</p>
          </div>
          <div className="rounded-xl border border-gray-100 bg-white p-4 shadow">
            <p className="text-xs font-medium text-gray-500">Tổng số commit</p>
            <p className="mt-1 text-2xl font-bold text-emerald-600">{totalCommits}</p>
          </div>
          <div className="rounded-xl border border-gray-100 bg-white p-4 shadow">
            <p className="text-xs font-medium text-gray-500">Tệp thay đổi (theo thành viên)</p>
            <p className="mt-1 text-2xl font-bold text-purple-600">{totalFiles}</p>
          </div>
          <div className="rounded-xl border border-gray-100 bg-white p-4 shadow">
            <p className="text-xs font-medium text-gray-500">Cặp sửa chung tệp</p>
            <p className="mt-1 text-2xl font-bold text-orange-600">{pairCount}</p>
          </div>
        </div>
        <p className="-mt-3 mb-5 text-xs text-gray-500">
          “Tệp thay đổi” cộng theo từng thành viên; một tệp được hai người cùng sửa sẽ được tính ở cả hai người.
        </p>

        <section className="mb-6 rounded-xl border border-gray-100 bg-white p-4 shadow sm:p-5">
          <h2 className="text-lg font-bold text-gray-800">Hoạt động theo ngày</h2>
          <p className="mb-4 text-sm text-gray-600">
            Số commit được ghi nhận trong từng ngày của tuần đang chọn.
          </p>
          {daily.length === 0 ? (
            <p className="text-sm text-gray-500">{loadingReport ? 'Đang tải hoạt động…' : 'Chưa có dữ liệu.'}</p>
          ) : (
            <div className="grid grid-cols-7 items-end gap-2 sm:gap-3">
              {daily.map((day, index) => (
                <div key={day.date} className="flex flex-col items-center gap-1">
                  <span className="text-xs font-semibold text-gray-700">{day.commit_count}</span>
                  <div className="flex h-28 w-full items-end rounded bg-gray-100">
                    <div
                      className="w-full rounded bg-blue-500 transition-all"
                      style={{ height: `${(day.commit_count / maxDailyCommits) * 100}%` }}
                      title={`${day.commit_count} commit · ${day.file_changed_count} tệp`}
                    />
                  </div>
                  <span className="text-xs font-medium text-gray-700">{WEEKDAY_LABELS[index]}</span>
                  <span className="text-[10px] text-gray-500">{dayFormatter.format(new Date(`${day.date}T00:00:00Z`))}</span>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="mb-6 rounded-xl border border-gray-100 bg-white p-4 shadow sm:p-6">
          <h2 className="text-lg font-bold text-gray-800">Ai đã làm gì trong tuần?</h2>
          <p className="mb-4 text-sm text-gray-600">
            Mỗi thành viên được khai báo đều xuất hiện. Mở một thành viên để xem nội dung commit,
            thời điểm, mã SHA có liên kết GitHub và các tệp đã thay đổi.
          </p>

          {loadingReport && <p className="text-sm text-gray-600">Đang tải đóng góp…</p>}
          {!loadingReport && mappedStats.length === 0 && (
            <p className="text-sm text-gray-600">Nhóm chưa khai báo thành viên.</p>
          )}

          <div className="space-y-3">
            {mappedStats.map((member) => {
              const commits = contributions.filter((commit) => commit.member_id === member.member_id)
              return (
                <details
                  key={member.member_id ?? member.full_name}
                  className="rounded-lg border border-gray-200"
                  open={commits.length > 0}
                >
                  <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2 rounded-lg bg-gray-50 px-4 py-3">
                    <span className="font-semibold text-gray-800">{member.full_name}</span>
                    <span className="text-sm text-gray-600">
                      {commits.length} commit · {member.file_changed_count} tệp
                    </span>
                  </summary>
                  <div className="px-4 py-3">
                    {commits.length === 0 ? (
                      <p className="text-sm text-gray-500">Không có commit trong tuần này.</p>
                    ) : (
                      <ul className="divide-y divide-gray-100">
                        {commits.map((commit) => (
                          <li key={commit.sha} className="py-3 first:pt-0 last:pb-0">
                            <p className="font-medium text-gray-900">
                              {commit.summary || 'Không có mô tả commit'}
                            </p>
                            <p className="mt-1 text-xs text-gray-600">
                              {dateTimeFormatter.format(new Date(commit.committed_at))}
                              {commit.github_username && ` · @${commit.github_username}`}
                              {' · '}
                              {repoGithubUrl && /^[a-f0-9]+$/i.test(commit.sha) ? (
                                <a
                                  className="text-blue-700 underline"
                                  href={`${repoGithubUrl}/commit/${commit.sha}`}
                                  target="_blank"
                                  rel="noreferrer"
                                >
                                  {commit.sha.slice(0, 7)}
                                </a>
                              ) : (
                                commit.sha.slice(0, 7)
                              )}
                            </p>
                            <ul className="mt-2 space-y-1 text-sm text-gray-700">
                              {commit.files.map((file) => (
                                <li key={file.path} className="break-all">
                                  <span className="font-medium">
                                    {fileStatusLabels[file.status ?? ''] ?? 'Thay đổi'}:
                                  </span>{' '}
                                  <code>{file.path}</code>
                                </li>
                              ))}
                            </ul>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </details>
              )
            })}
          </div>

          {unmappedCommits.length > 0 && (
            <div className="mt-5 rounded-lg border border-amber-200 bg-amber-50 p-4">
              <h3 className="font-semibold text-amber-900">
                Commit chưa ánh xạ tài khoản ({unmappedCommits.length})
              </h3>
              <p className="mt-1 text-sm text-amber-800">
                Các commit này không được tính vào đồ thị. Hãy bổ sung đúng GitHub username cho thành viên
                nếu đây là hoạt động của nhóm.
              </p>
              <ul className="mt-3 divide-y divide-amber-200 text-sm">
                {unmappedCommits.map((commit) => (
                  <li key={commit.sha} className="py-2">
                    <p className="font-medium text-amber-950">{commit.summary || 'Không có mô tả'}</p>
                    <p className="text-xs text-amber-800">
                      {dateTimeFormatter.format(new Date(commit.committed_at))}
                      {commit.github_username ? ` · @${commit.github_username}` : ' · Không có tài khoản GitHub'}
                      {' · '}
                      {repoGithubUrl && /^[a-f0-9]+$/i.test(commit.sha) ? (
                        <a
                          className="underline"
                          href={`${repoGithubUrl}/commit/${commit.sha}`}
                          target="_blank"
                          rel="noreferrer"
                        >
                          {commit.sha.slice(0, 7)}
                        </a>
                      ) : (
                        commit.sha.slice(0, 7)
                      )}
                    </p>
                    <ul className="mt-2 space-y-1 break-all text-amber-950">
                      {commit.files.map((file) => (
                        <li key={file.path}>
                          {fileStatusLabels[file.status ?? ''] ?? 'Thay đổi'}: <code>{file.path}</code>
                        </li>
                      ))}
                    </ul>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {!loadingReport && weekStatus?.commit_count === 0 && (
            <p className="mt-4 rounded-lg bg-gray-50 px-3 py-2 text-sm text-gray-600">
              Tuần này chưa ghi nhận commit. Nếu repo mới thêm, hãy bấm <strong>Đồng bộ tuần này</strong>.
            </p>
          )}
        </section>

        <section className="mb-6 rounded-xl border border-gray-100 bg-white p-4 shadow sm:p-6">
          <h2 className="text-lg font-bold text-gray-800">Đồ thị đồng sửa tệp</h2>
          <p className="mb-4 text-sm text-gray-600">
            Mỗi đỉnh là một thành viên đã khai báo. Cạnh nối hai thành viên cùng sửa ít nhất một tệp
            trong tuần; con số trên cạnh là số tệp chung. Bấm vào cạnh để xem tên tệp.
          </p>
          {loadingReport ? (
            <div className="flex h-[320px] items-center justify-center rounded-lg border border-dashed border-gray-300 bg-gray-50">
              <p className="text-sm text-gray-500">Đang tải đồ thị…</p>
            </div>
          ) : graph && (status === 'ready' || status === 'no_edges') ? (
            <GraphVisualization nodes={graph.nodes} edges={graph.edges} metrics={metrics} />
          ) : (
            <p className="text-sm text-gray-500">Chưa có dữ liệu đồ thị.</p>
          )}
          {!loadingReport && status === 'no_edges' && (
            <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-800">
              Tuần này các thành viên có commit nhưng không sửa chung tệp nào, nên đồ thị chỉ có các đỉnh rời.
            </p>
          )}
        </section>

        <section className="rounded-xl border border-gray-100 bg-white p-4 shadow sm:p-6">
          <h2 className="text-lg font-bold text-gray-800">Chỉ số mạng</h2>
          <div className="mt-2 grid gap-3 text-sm text-gray-700 md:grid-cols-2">
            <p className="rounded-lg bg-blue-50 p-3">
              <strong>Độ trung tâm bậc</strong> đo số thành viên có cạnh nối trực tiếp với một người,
              chia cho số người còn lại. Giá trị càng cao nghĩa là người đó sửa chung tệp với càng nhiều bạn.
            </p>
            <p className="rounded-lg bg-indigo-50 p-3">
              <strong>Độ trung tâm trung gian</strong> đo mức một thành viên nằm trên đường đi ngắn nhất
              giữa những người khác. Giá trị cao cho thấy người đó đóng vai trò cầu nối trong tuần.
            </p>
          </div>
          <p className="mt-2 text-xs text-gray-500">
            Hai chỉ số chỉ phản ánh dấu vết sửa tệp trong tuần, không dùng để kết luận ai làm tốt hơn ai.
          </p>

          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="bg-gray-50 text-gray-600">
                  <th className="px-4 py-2">Thành viên</th>
                  <th className="px-4 py-2 text-center">Độ trung tâm bậc</th>
                  <th className="px-4 py-2 text-center">Độ trung tâm trung gian</th>
                  <th className="px-4 py-2 text-center">Số commit</th>
                  <th className="px-4 py-2 text-center">Tệp thay đổi</th>
                </tr>
              </thead>
              <tbody>
                {metrics.length > 0 && (status === 'ready' || status === 'no_edges') ? (
                  metrics.map((metric) => (
                    <tr key={metric.member_id} className="border-b border-gray-100">
                      <td className="px-4 py-2 font-medium text-gray-800">{metric.full_name}</td>
                      <td className="px-4 py-2 text-center text-gray-700">
                        {metric.degree_centrality?.toFixed(3) ?? '—'}
                      </td>
                      <td className="px-4 py-2 text-center text-gray-700">
                        {metric.betweenness_centrality?.toFixed(3) ?? '—'}
                      </td>
                      <td className="px-4 py-2 text-center text-gray-700">{metric.commit_count}</td>
                      <td className="px-4 py-2 text-center text-gray-700">{metric.file_changed_count}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={5} className="px-4 py-6 text-center text-gray-500">
                      {status === 'needs_analysis'
                        ? 'Chưa phân tích tuần này. Bấm “Phân tích tuần này” ở phía trên.'
                        : 'Chưa có chỉ số mạng cho tuần này.'}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  )
}
