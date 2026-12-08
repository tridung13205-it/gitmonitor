'use client'

import Link from 'next/link'
import { useCallback, useEffect, useState } from 'react'
import { apiClient } from '@/lib/api'

interface Group {
  id: number
  name: string
  owner_user_id: number
  member_count?: number
  created_at: string
}

interface Member {
  id: number
  group_id: number
  full_name: string
  mssv?: string | null
  class_name?: string | null
  github_username?: string | null
}

export default function GroupsPage() {
  const [groups, setGroups] = useState<Group[]>([])
  const [members, setMembers] = useState<Member[]>([])
  const [selectedGroup, setSelectedGroup] = useState<Group | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Form states
  const [newGroupName, setNewGroupName] = useState('')
  const [newMemberName, setNewMemberName] = useState('')
  const [newMemberMSSV, setNewMemberMSSV] = useState('')
  const [newMemberClass, setNewMemberClass] = useState('')
  const [newMemberGitHub, setNewMemberGitHub] = useState('')
  const [addingMember, setAddingMember] = useState(false)
  const [editingMember, setEditingMember] = useState<Member | null>(null)
  const [editMemberName, setEditMemberName] = useState('')
  const [editMemberMSSV, setEditMemberMSSV] = useState('')
  const [editMemberClass, setEditMemberClass] = useState('')
  const [editMemberGitHub, setEditMemberGitHub] = useState('')

  const loadMembers = useCallback(async (groupId: number) => {
    try {
      const res = await apiClient.get<Member[]>(`/groups/${groupId}/members`)
      setMembers(res.data)
      setGroups((current) => current.map((group) =>
        group.id === groupId ? { ...group, member_count: res.data.length } : group
      ))
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Không thể tải danh sách thành viên')
    }
  }, [])

  const loadGroups = useCallback(async () => {
    try {
      const res = await apiClient.get<Group[]>('/groups/')
      setGroups(res.data)
      if (res.data.length > 0) {
        const requestedId = Number(new URLSearchParams(window.location.search).get('group_id'))
        const group = res.data.find((item) => item.id === requestedId) ?? res.data[0]
        setSelectedGroup(group)
        loadMembers(group.id)
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Không thể tải danh sách nhóm')
    } finally {
      setLoading(false)
    }
  }, [loadMembers])

  useEffect(() => {
    loadGroups()
  }, [loadGroups])

  const handleCreateGroup = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newGroupName.trim()) return
    try {
      const res = await apiClient.post<Group>('/groups/', { name: newGroupName })
      setGroups([...groups, res.data])
      setNewGroupName('')
      setSelectedGroup(res.data)
      loadMembers(res.data.id)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Không thể tạo nhóm')
    }
  }

  const handleAddMember = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedGroup) return
    try {
      await apiClient.post<Member>(`/groups/${selectedGroup.id}/members`, {
        full_name: newMemberName,
        mssv: newMemberMSSV || null,
        class_name: newMemberClass || null,
        github_username: newMemberGitHub || null,
      })
      setNewMemberName('')
      setNewMemberMSSV('')
      setNewMemberClass('')
      setNewMemberGitHub('')
      setAddingMember(false)
      loadMembers(selectedGroup.id)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Không thể thêm thành viên')
    }
  }

  const handleDeleteMember = async (memberId: number) => {
    if (!window.confirm('Bạn có chắc muốn xóa thành viên này?')) return
    try {
      await apiClient.delete(`/members/${memberId}`)
      loadMembers(selectedGroup?.id ?? 0)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Không thể xóa thành viên')
    }
  }

  const startEditMember = (member: Member) => {
    setEditingMember(member)
    setEditMemberName(member.full_name)
    setEditMemberMSSV(member.mssv ?? '')
    setEditMemberClass(member.class_name ?? '')
    setEditMemberGitHub(member.github_username ?? '')
  }

  const handleUpdateMember = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingMember || !selectedGroup) return
    try {
      await apiClient.put(`/members/${editingMember.id}`, {
        full_name: editMemberName,
        mssv: editMemberMSSV || null,
        class_name: editMemberClass || null,
        github_username: editMemberGitHub || null,
      })
      setEditingMember(null)
      loadMembers(selectedGroup.id)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Không thể cập nhật thành viên')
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
        <h1 className="text-2xl font-bold text-gray-800 mb-6">Quản lý nhóm</h1>

        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left: Groups list + create form */}
          <div className="lg:col-span-4 space-y-6">
            <div className="bg-white rounded-xl shadow border border-gray-100 p-6">
              <h2 className="text-lg font-bold text-gray-800 mb-4">Danh sách nhóm</h2>
              <div className="space-y-3">
                {groups.map((g) => (
                  <button
                    key={g.id}
                    onClick={() => {
                      setSelectedGroup(g)
                      loadMembers(g.id)
                    }}
                    className={`w-full px-4 py-3 rounded-lg text-left transition ${
                      selectedGroup?.id === g.id
                        ? 'bg-blue-50 border-blue-200 border text-blue-700 font-medium'
                        : 'bg-white border-gray-200 border hover:bg-gray-50 text-gray-700'
                    }`}
                  >
                    <div className="flex justify-between items-center">
                      <span className="font-medium">{g.name}</span>
                      <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded">
                        {g.member_count ?? 0} thành viên
                      </span>
                    </div>
                  </button>
                ))}
                {groups.length === 0 && (
                  <div className="text-center py-8 text-gray-500 text-sm">
                    Chưa có nhóm nào
                  </div>
                )}
              </div>
            </div>

            <div className="bg-white rounded-xl shadow border border-gray-100 p-6">
              <h2 className="text-lg font-bold text-gray-800 mb-4">Tạo nhóm mới</h2>
              <form onSubmit={handleCreateGroup} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Tên nhóm
                  </label>
                  <input
                    type="text"
                    required
                    value={newGroupName}
                    onChange={(e) => setNewGroupName(e.target.value)}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                    placeholder="Ví dụ: Nhóm CNTT 01"
                  />
                </div>
                <button
                  type="submit"
                  className="w-full bg-blue-600 text-white py-2.5 rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-400 transition"
                >
                  Tạo nhóm
                </button>
              </form>
            </div>
          </div>

          {/* Right: Members of selected group */}
          <div className="lg:col-span-8 space-y-6">
            {selectedGroup ? (
              <>
                <div className="flex justify-between items-center mb-4">
                  <h2 className="text-lg font-bold text-gray-800">
                    Thành viên nhóm: {selectedGroup.name}
                  </h2>
                  <button
                    onClick={() => setAddingMember(!addingMember)}
                    className="text-blue-600 hover:text-blue-700 text-sm font-medium"
                  >
                    {addingMember ? 'Đóng form thêm' : '+ Thêm thành viên'}
                  </button>
                </div>

                {addingMember && (
                  <div className="bg-white rounded-xl shadow border border-gray-100 p-6 mb-6">
                    <form onSubmit={handleAddMember} className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          Họ và tên
                        </label>
                        <input
                          type="text"
                          required
                          value={newMemberName}
                          onChange={(e) => setNewMemberName(e.target.value)}
                          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                          placeholder="Nguyễn Văn A"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          MSSV
                        </label>
                        <input
                          type="text"
                          value={newMemberMSSV}
                          onChange={(e) => setNewMemberMSSV(e.target.value)}
                          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                          placeholder="2324802010181"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          Lớp
                        </label>
                        <input
                          type="text"
                          value={newMemberClass}
                          onChange={(e) => setNewMemberClass(e.target.value)}
                          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                          placeholder="D23CNTT04"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          GitHub username
                        </label>
                        <input
                          type="text"
                          value={newMemberGitHub}
                          onChange={(e) => setNewMemberGitHub(e.target.value)}
                          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                          placeholder="nguyenvana"
                        />
                      </div>
                      <div className="md:col-span-2">
                        <button
                          type="submit"
                          className="w-full bg-green-600 text-white py-2.5 rounded-lg font-medium hover:bg-green-700 transition"
                        >
                          Thêm thành viên
                        </button>
                      </div>
                    </form>
                  </div>
                )}

                {editingMember && (
                  <div className="bg-white rounded-xl shadow border border-gray-100 p-6 mb-6">
                    <div className="mb-3 flex items-center justify-between">
                      <h3 className="font-semibold text-gray-800">
                        Sửa thành viên: {editingMember.full_name}
                      </h3>
                      <button
                        type="button"
                        onClick={() => setEditingMember(null)}
                        className="text-sm text-gray-600 hover:text-gray-800"
                      >
                        Hủy
                      </button>
                    </div>
                    <p className="mb-4 text-xs text-gray-500">
                      Đổi GitHub username sẽ tự động tính lại đồ thị và chỉ số của các tuần đã có commit.
                    </p>
                    <form onSubmit={handleUpdateMember} className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Họ và tên</label>
                        <input
                          type="text"
                          required
                          value={editMemberName}
                          onChange={(e) => setEditMemberName(e.target.value)}
                          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">MSSV</label>
                        <input
                          type="text"
                          value={editMemberMSSV}
                          onChange={(e) => setEditMemberMSSV(e.target.value)}
                          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Lớp</label>
                        <input
                          type="text"
                          value={editMemberClass}
                          onChange={(e) => setEditMemberClass(e.target.value)}
                          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">GitHub username</label>
                        <input
                          type="text"
                          value={editMemberGitHub}
                          onChange={(e) => setEditMemberGitHub(e.target.value)}
                          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                          placeholder="nguyenvana"
                        />
                      </div>
                      <div className="md:col-span-2">
                        <button
                          type="submit"
                          className="w-full bg-blue-600 text-white py-2.5 rounded-lg font-medium hover:bg-blue-700 transition"
                        >
                          Lưu thay đổi
                        </button>
                      </div>
                    </form>
                  </div>
                )}

                <div className="bg-white rounded-xl shadow border border-gray-100 overflow-hidden">
                  <div className="p-4 border-b border-gray-100 bg-gray-50">
                    <h3 className="text-sm font-medium text-gray-700">
                      Danh sách thành viên ({members.length})
                    </h3>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="bg-gray-50 text-gray-600">
                          <th className="px-6 py-3">Họ và tên</th>
                          <th className="px-6 py-3">MSSV</th>
                          <th className="px-6 py-3">Lớp</th>
                          <th className="px-6 py-3">GitHub</th>
                          <th className="px-6 py-3">Hành động</th>
                        </tr>
                      </thead>
                      <tbody>
                        {members.length > 0 ? (
                          members.map((m) => (
                            <tr key={m.id} className="border-b border-gray-100 hover:bg-gray-50">
                              <td className="px-6 py-3 text-gray-800 font-medium">{m.full_name}</td>
                              <td className="px-6 py-3 text-gray-600">{m.mssv || '—'}</td>
                              <td className="px-6 py-3 text-gray-600">{m.class_name || '—'}</td>
                              <td className="px-6 py-3 text-gray-600">
                                {m.github_username ? (
                                  <span className="flex flex-col gap-1">
                                    <span className="flex items-center gap-1">
                                      <span className="h-1.5 w-1.5 rounded-full bg-emerald-500"></span>
                                      @{m.github_username}
                                    </span>
                                    <span className="text-xs text-emerald-700">Đã kết nối</span>
                                  </span>
                                ) : (
                                  <span className="flex flex-col gap-1">
                                    <span className="text-gray-400 italic">Chưa có username</span>
                                    <span className="text-xs text-amber-700">Chưa kết nối</span>
                                  </span>
                                )}
                              </td>
                              <td className="px-6 py-3">
                                <div className="flex gap-3">
                                  <button
                                    onClick={() => startEditMember(m)}
                                    className="text-blue-600 hover:text-blue-800 text-sm font-medium"
                                  >
                                    Sửa
                                  </button>
                                  <button
                                    onClick={() => handleDeleteMember(m.id)}
                                    className="text-red-500 hover:text-red-700 text-sm font-medium"
                                  >
                                    Xóa
                                  </button>
                                </div>
                              </td>
                            </tr>
                          ))
                        ) : (
                          <tr>
                            <td colSpan={5} className="px-6 py-8 text-center text-gray-500">
                              Chưa có thành viên nào trong nhóm
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
                </>
              ) : (
                <div className="bg-white rounded-xl shadow border border-gray-100 p-12 text-center text-gray-500">
                  <p>Vui lòng chọn một nhóm để quản lý thành viên</p>
                </div>
              )}
          </div>
        </div>
      </main>
    </div>
  )
}
