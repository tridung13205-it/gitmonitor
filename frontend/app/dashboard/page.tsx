'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { apiClient, apiErrorMessage } from '@/lib/api'

interface Group {
  id: number
  name: string
  member_count: number
  repo_count: number
  repo_names?: string | null
  commit_count: number
  last_synced_at?: string | null
  sync_status: string
  created_at: string
}

const statusLabels: Record<string, { text: string; className: string }> = {
  running: { text: 'Đang đồng bộ', className: 'bg-amber-100 text-amber-800' },
  success: { text: 'Đã đồng bộ', className: 'bg-emerald-100 text-emerald-800' },
  failed: { text: 'Lỗi đồng bộ', className: 'bg-red-100 text-red-700' },
  pending: { text: 'Chưa đồng bộ', className: 'bg-gray-100 text-gray-600' },
}

export default function DashboardPage() {
  const [groups, setGroups] = useState<Group[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadGroups = async () => {
    try {
      const res = await apiClient.get<Group[]>('/groups/')
      setGroups(res.data)
    } catch (err) {
      setError(apiErrorMessage(err, 'Không thể tải danh sách nhóm'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadGroups()
  }, [])

  const totalMembers = groups.reduce((sum, group) => sum + (group.member_count ?? 0), 0)
  const totalRepos = groups.reduce((sum, group) => sum + (group.repo_count ?? 0), 0)
  const totalCommits = groups.reduce((sum, group) => sum + (group.commit_count ?? 0), 0)

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gray-50">
        <div className="h-12 w-12 animate-spin rounded-full border-b-2 border-blue-600" />
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="sticky top-0 z-10 border-b border-gray-200 bg-white px-4 py-3 sm:px-6">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-sm font-bold text-white">
              GM
            </div>
            <span className="text-lg font-bold text-gray-800">GitHub Group Monitor</span>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <Link href="/groups" className="rounded px-3 py-1 font-medium text-gray-600 hover:bg-gray-50">
              Quản lý nhóm
            </Link>
            <Link href="/repositories" className="rounded px-3 py-1 font-medium text-gray-600 hover:bg-gray-50">
              Repo
            </Link>
            <button
              onClick={() => {
                localStorage.removeItem('access_token')
                localStorage.removeItem('user')
                window.location.href = '/login'
              }}
              className="rounded px-3 py-1 font-medium text-red-600 hover:bg-red-50 hover:text-red-800"
            >
              Đăng xuất
            </button>
          </div>
        </div>
      </nav>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-gray-800">Tổng quan</h1>
            <p className="mt-1 text-sm text-gray-600">
              Chọn nhóm để xem tuần này từng thành viên đã làm gì và bằng chứng commit/tệp.
            </p>
          </div>
          <Link
            href="/groups"
            className="rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-blue-700"
          >
            + Thêm nhóm mới
          </Link>
        </div>

        {error && (
          <div className="mb-5 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="mb-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
          <div className="rounded-xl border border-gray-100 bg-white p-4 shadow">
            <h3 className="text-xs font-medium text-gray-500">Tổng số nhóm</h3>
            <p className="mt-1 text-3xl font-bold text-blue-600">{groups.length}</p>
          </div>
          <div className="rounded-xl border border-gray-100 bg-white p-4 shadow">
            <h3 className="text-xs font-medium text-gray-500">Tổng thành viên</h3>
            <p className="mt-1 text-3xl font-bold text-emerald-600">{totalMembers}</p>
          </div>
          <div className="rounded-xl border border-gray-100 bg-white p-4 shadow">
            <h3 className="text-xs font-medium text-gray-500">Repo đang theo dõi</h3>
            <p className="mt-1 text-3xl font-bold text-purple-600">{totalRepos}</p>
          </div>
          <div className="rounded-xl border border-gray-100 bg-white p-4 shadow">
            <h3 className="text-xs font-medium text-gray-500">Commit đã ghi nhận</h3>
            <p className="mt-1 text-3xl font-bold text-orange-600">{totalCommits}</p>
          </div>
        </div>

        <div className="overflow-hidden rounded-xl border border-gray-100 bg-white shadow">
          <div className="border-b border-gray-100 p-4 sm:p-6">
            <h2 className="text-lg font-bold text-gray-800">Các nhóm của bạn</h2>
            <p className="mt-1 text-sm text-gray-600">
              Thông tin lấy từ dữ liệu đồng bộ thực tế, không phải trạng thái mô phỏng.
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead>
                <tr className="bg-gray-50 text-gray-600">
                  <th className="px-4 py-3 font-medium">Tên nhóm</th>
                  <th className="px-4 py-3 font-medium">Thành viên</th>
                  <th className="px-4 py-3 font-medium">Repo</th>
                  <th className="px-4 py-3 font-medium">Commit</th>
                  <th className="px-4 py-3 font-medium">Đồng bộ gần nhất</th>
                  <th className="px-4 py-3 font-medium">Trạng thái</th>
                  <th className="px-4 py-3 font-medium">Hành động</th>
                </tr>
              </thead>
              <tbody>
                {groups.length > 0 ? (
                  groups.map((group) => {
                    const status = statusLabels[group.sync_status] ?? statusLabels.pending
                    return (
                      <tr key={group.id} className="border-b border-gray-100 hover:bg-gray-50">
                        <td className="px-4 py-4">
                          <p className="font-medium text-gray-800">{group.name}</p>
                          {group.repo_names && (
                            <p className="mt-0.5 max-w-xs truncate text-xs text-gray-500" title={group.repo_names}>
                              {group.repo_names}
                            </p>
                          )}
                        </td>
                        <td className="px-4 py-4 text-gray-600">{group.member_count ?? 0}</td>
                        <td className="px-4 py-4 text-gray-600">{group.repo_count ?? 0}</td>
                        <td className="px-4 py-4 text-gray-600">{group.commit_count ?? 0}</td>
                        <td className="px-4 py-4 text-gray-600">
                          {group.last_synced_at
                            ? new Date(group.last_synced_at).toLocaleString('vi-VN', {
                                day: '2-digit',
                                month: '2-digit',
                                year: 'numeric',
                                hour: '2-digit',
                                minute: '2-digit',
                                timeZone: 'Asia/Ho_Chi_Minh',
                              })
                            : 'Chưa từng'}
                        </td>
                        <td className="px-4 py-4">
                          <span className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${status.className}`}>
                            {status.text}
                          </span>
                        </td>
                        <td className="px-4 py-4">
                          <div className="flex flex-wrap gap-3">
                            <Link
                              href={`/dashboard/${group.id}`}
                              className="text-sm font-medium text-blue-600 hover:text-blue-800"
                            >
                              Xem chi tiết
                            </Link>
                            <Link
                              href={`/groups?group_id=${group.id}`}
                              className="text-sm font-medium text-emerald-600 hover:text-emerald-800"
                            >
                              Thành viên
                            </Link>
                          </div>
                        </td>
                      </tr>
                    )
                  })
                ) : (
                  <tr>
                    <td colSpan={7} className="px-4 py-12 text-center text-gray-500">
                      Chưa có nhóm nào. Hãy tạo nhóm đầu tiên để bắt đầu.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>
  )
}
