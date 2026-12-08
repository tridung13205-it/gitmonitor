"use client"

import { useEffect, useMemo, useState } from 'react'
import ReactFlow, {
  Background,
  Controls,
  Edge,
  Node,
} from 'reactflow'
import 'reactflow/dist/style.css'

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
}

interface Props {
  nodes: GraphNode[]
  edges: GraphEdge[]
  metrics: MemberMetric[]
}

export default function GraphVisualization({ nodes, edges, metrics }: Props) {
  const [flowNodes, setFlowNodes] = useState<Node[]>([])
  const [flowEdges, setFlowEdges] = useState<Edge[]>([])
  const [selectedEdge, setSelectedEdge] = useState<Edge | null>(null)

  useEffect(() => {
    const metricMap = new Map(metrics.map((metric) => [metric.member_id, metric]))
    const radius = Math.max(120, nodes.length * 32)

    const nextNodes: Node[] = nodes.map((node, index) => {
      const metric = metricMap.get(node.id)
      const degree = metric?.degree_centrality ?? 0
      const betweenness = metric?.betweenness_centrality ?? 0
      const angle = (index / Math.max(nodes.length, 1)) * 2 * Math.PI - Math.PI / 2
      const background =
        degree >= 0.6 ? '#1d4ed8' : degree >= 0.3 ? '#2563eb' : degree > 0 ? '#3b82f6' : '#94a3b8'

      return {
        id: String(node.id),
        position: { x: radius * Math.cos(angle), y: radius * Math.sin(angle) },
        data: {
          label: (
            <div className="text-center leading-tight">
              <div className="font-semibold">{node.label}</div>
              {node.github_username && (
                <div className="text-[10px] opacity-80">@{node.github_username}</div>
              )}
            </div>
          ),
          degree,
          betweenness,
        },
        style: {
          width: 150,
          height: 54,
          borderRadius: 16,
          background,
          color: '#fff',
          border: '2px solid rgba(255,255,255,0.85)',
          boxShadow: '0 4px 10px -2px rgba(15, 23, 42, 0.35)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontSize: 12,
          padding: 6,
        },
      }
    })

    const nextEdges: Edge[] = edges.map((edge) => ({
      id: `e${edge.source}-${edge.target}`,
      source: String(edge.source),
      target: String(edge.target),
      type: 'straight',
      interactionWidth: 28,
      data: { shared_files: edge.shared_files ?? [] },
      style: {
        stroke: '#64748b',
        strokeWidth: Math.max(1.5, Math.min(4, edge.weight)),
      },
      label: `${edge.weight} tệp`,
      labelStyle: { fill: '#334155', fontSize: 11, fontWeight: 600 },
      labelBgStyle: { fill: '#f8fafc', fillOpacity: 0.95 },
      labelBgPadding: [4, 2],
      labelBgBorderRadius: 4,
    }))

    setFlowNodes(nextNodes)
    setFlowEdges(nextEdges)
    setSelectedEdge(null)
  }, [nodes, edges, metrics])

  const nodeName = useMemo(() => {
    const map = new Map(nodes.map((node) => [String(node.id), node.label]))
    return (id: string) => map.get(id) ?? id
  }, [nodes])

  if (flowNodes.length === 0) {
    return (
      <div className="flex h-[320px] w-full items-center justify-center rounded-lg border border-dashed border-gray-300 bg-gray-50">
        <p className="text-sm text-gray-500">Chưa có thành viên để vẽ đồ thị</p>
      </div>
    )
  }

  const selectedFiles: string[] = selectedEdge?.data?.shared_files ?? []

  return (
    <div className="flex w-full flex-col overflow-hidden rounded-lg border border-gray-200 bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-gray-200 bg-gray-50 px-4 py-2">
        <div className="flex items-center gap-2 text-sm text-gray-700">
          <span className="h-2.5 w-2.5 rounded-full bg-blue-600" />
          Thành viên
          <span className="ml-3 h-0.5 w-5 bg-gray-500" />
          Cạnh = sửa chung tệp
        </div>
        <span className="text-xs text-gray-500">Bấm vào cạnh để xem tệp chung</span>
      </div>

      <div className="relative h-[340px] sm:h-[440px]">
        <ReactFlow
          nodes={flowNodes}
          edges={flowEdges}
          fitView
          fitViewOptions={{ padding: 0.25 }}
          panOnScroll
          nodesConnectable={false}
          onEdgeClick={(_, edge) => setSelectedEdge(edge)}
        >
          <Controls />
          <Background />
        </ReactFlow>
      </div>

      {selectedEdge && (
        <div className="border-t border-gray-200 bg-blue-50 px-4 py-3 text-sm">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p role="status" className="font-semibold text-gray-800">
                {nodeName(selectedEdge.source)} và {nodeName(selectedEdge.target)} đã sửa chung{' '}
                {selectedFiles.length} tệp
              </p>
              {selectedFiles.length > 0 ? (
                <ul className="mt-1 list-inside list-disc break-all text-gray-700">
                  {selectedFiles.map((file) => (
                    <li key={file}>
                      <code>{file}</code>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-1 text-gray-600">Không có danh sách tệp chi tiết.</p>
              )}
            </div>
            <button
              type="button"
              onClick={() => setSelectedEdge(null)}
              className="rounded px-2 py-1 text-xs font-medium text-blue-700 hover:bg-blue-100"
            >
              Đóng
            </button>
          </div>
        </div>
      )}

    </div>
  )
}
