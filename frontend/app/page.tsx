export default function Page() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <h1 className="text-3xl font-bold text-gray-800 mb-2">GitHub Group Monitor</h1>
        <p className="text-gray-600 mb-8">Hệ thống giám sát và phân tích hoạt động nhóm sinh viên</p>
        <a href="/login" className="bg-blue-600 text-white px-6 py-3 rounded-lg font-medium hover:bg-blue-700 transition">
          Đăng nhập
        </a>
      </div>
    </div>
  )
}
