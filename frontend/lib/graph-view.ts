const FALLBACK_COLOR = '#94a3b8'

/**
 * Màu nền cho một đỉnh dựa trên degree centrality.
 * Càng trung tâm thì màu càng đậm; giá trị không hợp lệ dùng màu xám.
 */
export function degreeColor(degree: number): string {
  if (!Number.isFinite(degree)) return FALLBACK_COLOR
  if (degree >= 0.6) return '#1d4ed8'
  if (degree >= 0.3) return '#2563eb'
  if (degree > 0) return '#3b82f6'
  return FALLBACK_COLOR
}

/**
 * Độ dày nét vẽ của cạnh, kẹp trong khoảng [1.5, 4].
 * Giá trị không hợp lệ trả về mức tối thiểu.
 */
export function edgeStrokeWidth(weight: number): number {
  if (!Number.isFinite(weight)) return 1.5
  return Math.max(1.5, Math.min(4, weight))
}

/**
 * Toạ độ của phần tử thứ `index` trên vòng tròn bán kính `radius`,
 * bắt đầu từ đỉnh phía trên và chia đều theo `count` phần tử.
 */
export function radialPosition(
  index: number,
  count: number,
  radius: number,
): { x: number; y: number } {
  const angle = (index / Math.max(count, 1)) * 2 * Math.PI - Math.PI / 2
  return {
    x: radius * Math.cos(angle),
    y: radius * Math.sin(angle),
  }
}

/** Mã định danh cạnh dùng cho React Flow. */
export function edgeId(source: number | string, target: number | string): string {
  return `e${source}-${target}`
}
