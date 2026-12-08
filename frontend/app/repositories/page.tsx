'use client'

import Link from 'next/link'
import { useCallback, useEffect, useState } from 'react'
import { apiClient, apiErrorMessage } from '@/lib/api'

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
  created_at: string
}

interface Group {
  id: number
  name: string
}

function getWeekStart(day: string): string {
  const date = new Date(`${day}T00:00:00Z`)
  if (Number.isNaN(date.getTime())) return day
  date.setUTCDate(date.getUTCDate() - ((date.getUTCDay() + 6) % 7))
  return date.toISOString().slice(0, 10)
}

export default function RepositoriesPage() {
  const [groups, setGroups] = useState<Group[]>([])
  const [repositories, setRepositories] = useState<Repository[]>([])
  const [selectedGroupId, setSelectedGroupId] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [syncing, setSyncing] = useState<number | null>(null) // repo id đang sync
  const [syncWeekDate, setSyncWeekDate] = useState('')

  // Form states
  const [newRepoUrl, setNewRepoUrl] = useState('')

  const loadRepositories = useCallback(async (groupId: number) => {
    try {
      const res = await apiClient.get<Repository[]>(`/repositories/?group_id=${groupId}`)
      setRepositories(res.data)
    } catch (err) {
      setError(apiErrorMessage(err, 'Không thể tải danh sách repository'))
    } finally {
      setLoading(false)
    }
  }, [])

  const loadGroups = useCallback(async () => {
    try {
      const res = await apiClient.get<Group[]>('/groups/')
      setGroups(res.data)
      if (res.data.length > 0) {
        const requestedId = Number(new URLSearchParams(window.location.search).get('group_id'))
        const group = res.data.find((item) => item.id === requestedId) ?? res.data[0]
        setSelectedGroupId(group.id)
        loadRepositories(group.id)
      } else {
        setLoading(false)
      }
    } catch (err) {
      setError(apiErrorMessage(err, 'Không thể tải danh sách nhóm'))
      setLoading(false)
    }
  }, [loadRepositories])

  useEffect(() => {
    loadGroups()
  }, [loadGroups])

  const hasRunningSync = repositories.some((repo) =>
    repo.group_id === selectedGroupId && repo.sync_status === 'running'
  )

  useEffect(() => {
    if (!hasRunningSync || selectedGroupId === null) return

    const controller = new AbortController()
    async function refreshStatus() {
      try {
        const res = await apiClient.get<Repository[]>('/repositories/', {
          params: { group_id: selectedGroupId },
          signal: controller.signal,
        })
        if (!controller.signal.aborted) setRepositories(res.data)
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(err, 'Không thể cập nhật trạng thái đồng bộ'))
        }
      }
    }

    const timer = window.setInterval(refreshStatus, 2000)
    return () => {
      controller.abort()
      window.clearInterval(timer)
    }
  }, [hasRunningSync, selectedGroupId])

  const handleCreateRepo = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedGroupId) return
    if (!newRepoUrl.trim()) return
    setError('')
    try {
      await apiClient.post('/repositories/', {
        group_id: selectedGroupId,
        repo_url: newRepoUrl,
        is_private: false,
      })
      setNewRepoUrl('')
      loadRepositories(selectedGroupId)
    } catch (err) {
      setError(apiErrorMessage(err, 'Không thể thêm repository'))
    }
  }

  const handleSync = async (repoId: number) => {
    setSyncing(repoId)
    setError('')
    try {
      await apiClient.post(`/repositories/${repoId}/sync`, {
        week_date: syncWeekDate || null,
      })
      setRepositories((current) => current.map((repo) =>
        repo.id === repoId ? { ...repo, sync_status: 'running' } : repo
      ))
    } catch (err) {
      setError(apiErrorMessage(err, 'Không thể bắt đầu đồng bộ'))
    } finally {
      setSyncing(null)
    }
  }

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'success':
        return 'bg-green-100 text-green-700'
      case 'failed':
        return 'bg-red-100 text-red-700'
      case 'running':
        return 'bg-yellow-100 text-yellow-700 animate-pulse'
      default:
        return 'bg-gray-100 text-gray-600'
    }
  }

  const getStatusText = (status: string) => {
    switch (status) {
      case 'success':
        return 'Đã đồng bộ'
      case 'failed':
        return 'Lỗi đồng bộ'
      case 'running':
        return 'Đang đồng bộ...'
      default:
        return 'Chưa đồng bộ'
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="bg-white border-b border-gray-200 px-6 py-4 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto flex justify-between items-center">
          <Link href="/dashboard" className="text-blue-600 hover:text-blue-700 text-sm font-medium flex items-center gap-2">
            <span>←</span> Về tổng quan
          </Link>
          <button
            onClick={() => {
              localStorage.removeItem('access_token')
              localStorage.removeItem('user')
              window.location.href = '/login'
            }}
            className="text-red-600 hover:text-red-800 text-sm font-medium px-3 py-1 rounded hover:bg-red-50"
          >
            Đăng xuất
          </button>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto py-8 px-6">
        <h1 className="text-2xl font-bold text-gray-800 mb-6">Quản lý repository GitHub</h1>

        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left: Group selector + Add repo form */}
          <div className="lg:col-span-4 space-y-6">
            <div className="bg-white rounded-xl shadow border border-gray-100 p-6">
              <h2 className="text-lg font-bold text-gray-800 mb-4">Chọn nhóm</h2>
              <div className="space-y-2">
                {groups.map((g) => (
                  <button
                    key={g.id}
                    onClick={() => {
                      setSelectedGroupId(g.id)
                      loadRepositories(g.id)
                    }}
                    className={`w-full px-4 py-3 rounded-lg text-left transition ${
                      selectedGroupId === g.id
                        ? 'bg-blue-50 border-blue-200 border text-blue-700 font-medium'
                        : 'bg-white border-gray-200 border hover:bg-gray-50 text-gray-700'
                    }`}
                  >
                    {g.name}
                  </button>
                ))}
              </div>
            </div>

            <div className="bg-white rounded-xl shadow border border-gray-100 p-6">
              <h2 className="text-lg font-bold text-gray-800 mb-4">Thêm repository mới</h2>
              <p className="text-sm text-gray-600 mb-4">
                Nhập URL repository GitHub của nhóm để hệ thống thu thập dữ liệu.
              </p>
              <form onSubmit={handleCreateRepo} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    URL Repository
                  </label>
                  <input
                    type="text"
                    required
                    value={newRepoUrl}
                    onChange={(e) => setNewRepoUrl(e.target.value)}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                    placeholder="https://github.com/owner/repo"
                  />
                </div>
                <div className="rounded-lg bg-blue-50 p-3 text-xs text-blue-800">
                  Hỗ trợ repo GitHub công khai. Bạn không cần nhập token.
                </div>
                <button
                  type="submit"
                  disabled={!selectedGroupId}
                  className="w-full bg-blue-600 text-white py-2.5 rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-400 transition"
                >
                  Thêm repository
                </button>
              </form>
            </div>
          </div>

          {/* Right: Repository list */}
          <div className="lg:col-span-8 space-y-6">
            {selectedGroupId ? (
              <>
                <div className="flex justify-between items-center mb-4">
                  <h2 className="text-lg font-bold text-gray-800">
                    Repository của nhóm đã chọn
                  </h2>
                </div>

                {repositories.length > 0 && (
                  <label className="block text-sm text-gray-700">
                    Tuần đồng bộ (tùy chọn)
                    <input
                      type="date"
                      className="ml-3 rounded border border-gray-300 px-2 py-1"
                      value={syncWeekDate}
                      onChange={(event) => setSyncWeekDate(event.target.value)}
                    />
                    <span className="mt-1 block text-gray-600">
                      Chọn một ngày để chỉ đồng bộ tuần đó. Để trống để đồng bộ toàn bộ lịch sử.
                    </span>
                  </label>
                )}
                {repositories.length > 0 ? (
                  <div className="bg-white rounded-xl shadow border border-gray-100 overflow-hidden">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="bg-gray-50 text-gray-600">
                          <th className="px-6 py-3">Repository</th>
                          <th className="px-6 py-3">Loại</th>
                          <th className="px-6 py-3">Trạng thái</th>
                          <th className="px-6 py-3">Lần đồng bộ cuối</th>
                          <th className="px-6 py-3">Hành động</th>
                        </tr>
                      </thead>
                      <tbody>
                        {repositories.map((repo) => (
                          <tr key={repo.id} className="border-b border-gray-100 hover:bg-gray-50">
                            <td className="px-6 py-4">
                              <div className="flex items-center gap-2">
                                <span className="text-gray-600 text-sm">📁</span>
                                <span className="font-medium text-gray-800">
                                  {repo.repo_name || repo.repo_url.split('/').pop()}
                                </span>
                              </div>
                              <p className="text-xs text-gray-500 mt-1">
                                {repo.repo_url}
                              </p>
                            </td>
                            <td className="px-6 py-4 text-gray-600">
                              {repo.is_private ? 'Riêng tư' : 'Công khai'}
                            </td>
                            <td className="px-6 py-4">
                              <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold ${getStatusBadge(repo.sync_status)}`}>
                                {syncing === repo.id ? (
                                  <span className="w-3 h-3 border-2 border-current border-t-transparent rounded-full animate-spin"></span>
                                ) : null}
                                {getStatusText(repo.sync_status)}
                              </span>
                              {repo.sync_status === 'failed' && repo.sync_error && (
                                <p className="mt-1 max-w-xs text-xs text-red-600">{repo.sync_error}</p>
                              )}
                            </td>
                            <td className="px-6 py-4 text-gray-600">
                              {repo.last_synced_at ? (
                                <span className="text-sm">
                                  {new Date(repo.last_synced_at).toLocaleString('vi-VN', {
                                    day: '2-digit',
                                    month: '2-digit',
                                    year: 'numeric',
                                    hour: '2-digit',
                                    minute: '2-digit',
                                  })}
                                </span>
                              ) : (
                                <span className="text-gray-400 italic">Chưa từng</span>
                              )}
                            </td>
                            <td className="px-6 py-4">
                              <div className="flex gap-2">
                                <button
                                  onClick={() => handleSync(repo.id)}
                                  disabled={syncing === repo.id || repo.sync_status === 'running'}
                                  className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 text-white text-xs font-medium rounded hover:bg-blue-700 disabled:opacity-50 transition"
                                >
                                  {syncing === repo.id ? 'Đang đồng bộ...' : 'Đồng bộ'}
                                </button>
                                <Link
                                  href={`/dashboard/${selectedGroupId}?repo_id=${repo.id}${syncWeekDate ? `&week_start=${getWeekStart(syncWeekDate)}` : ''}`}
                                  className="px-3 py-1.5 text-gray-600 hover:text-gray-800 text-xs font-medium border border-gray-300 rounded hover:bg-gray-50"
                                >
                                  Xem chi tiết
                                </Link>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="bg-white rounded-xl shadow border border-gray-100 p-12 text-center text-gray-500">
                    <p>Chưa có repository nào cho nhóm này</p>
                    <p className="text-sm mt-2">Hãy thêm repository GitHub từ form bên trái</p>
                  </div>
                )}
              </>
            ) : (
              <div className="bg-white rounded-xl shadow border border-gray-100 p-12 text-center text-gray-500">
                <p>Vui lòng chọn một nhóm</p>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  )
}
