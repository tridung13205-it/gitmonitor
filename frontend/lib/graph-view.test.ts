import { describe, expect, it } from 'vitest'
import { degreeColor, edgeId, edgeStrokeWidth, radialPosition } from './graph-view'

describe('degreeColor', () => {
  it('trả màu đậm nhất cho degree >= 0.6', () => {
    expect(degreeColor(0.6)).toBe('#1d4ed8')
    expect(degreeColor(1)).toBe('#1d4ed8')
  })

  it('trả màu trung bình cho 0.3 <= degree < 0.6', () => {
    expect(degreeColor(0.5999)).toBe('#2563eb')
    expect(degreeColor(0.3)).toBe('#2563eb')
  })

  it('trả màu nhạt cho 0 < degree < 0.3', () => {
    expect(degreeColor(0.2999)).toBe('#3b82f6')
  })

  it('trả màu xám khi degree bằng 0, NaN hoặc undefined', () => {
    expect(degreeColor(0)).toBe('#94a3b8')
    expect(degreeColor(Number.NaN)).toBe('#94a3b8')
    expect(degreeColor(undefined as unknown as number)).toBe('#94a3b8')
  })
})

describe('edgeStrokeWidth', () => {
  it('giữ độ dày tối thiểu 1.5', () => {
    expect(edgeStrokeWidth(0)).toBe(1.5)
  })

  it('giữ độ dày tối đa 4', () => {
    expect(edgeStrokeWidth(10)).toBe(4)
  })

  it('giữ nguyên giá trị trong khoảng hợp lệ', () => {
    expect(edgeStrokeWidth(2.5)).toBe(2.5)
  })

  it('trả mặc định 1.5 khi giá trị không hợp lệ', () => {
    expect(edgeStrokeWidth(Number.NaN)).toBe(1.5)
  })
})

describe('radialPosition', () => {
  it('đặt phần tử đầu tiên ở đỉnh phía trên', () => {
    const position = radialPosition(0, 1, 100)
    expect(position.x).toBeCloseTo(0, 6)
    expect(position.y).toBeCloseTo(-100, 6)
  })

  it('chia đều các phần tử quanh vòng tròn', () => {
    const position = radialPosition(1, 4, 100)
    expect(position.x).toBeCloseTo(100, 6)
    expect(position.y).toBeCloseTo(0, 6)
  })

  it('dùng mẫu số 1 khi count bằng 0', () => {
    const position = radialPosition(0, 0, 100)
    expect(position.x).toBeCloseTo(0, 6)
    expect(position.y).toBeCloseTo(-100, 6)
  })
})

describe('edgeId', () => {
  it('ghép id cạnh từ source và target', () => {
    expect(edgeId(1, 2)).toBe('e1-2')
    expect(edgeId('a', 'b')).toBe('ea-b')
  })
})
