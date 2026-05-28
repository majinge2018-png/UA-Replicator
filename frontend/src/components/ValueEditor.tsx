import React, { useState } from 'react'

interface UIElement {
  id: string
  frame: number
  element: string
  value: string
  colorType: string
}

interface ValueEditorProps {
  uiElements: UIElement[]
  onValueUpdate: (id: string, value: string) => void
}

export function ValueEditor({ uiElements, onValueUpdate }: ValueEditorProps) {
  const [editingId, setEditingId] = useState<string | null>(null)
  const [tempValue, setTempValue] = useState('')

  const handleEditStart = (element: UIElement) => {
    setEditingId(element.id)
    setTempValue(element.value)
  }

  const handleEditComplete = (id: string) => {
    onValueUpdate(id, tempValue)
    setEditingId(null)
  }

  const getColorTypeStyle = (colorType: string) => {
    switch (colorType) {
      case 'Green_Positive':
        return 'bg-green-100 text-green-800 border-green-300'
      case 'Red_Negative':
        return 'bg-red-100 text-red-800 border-red-300'
      default:
        return 'bg-gray-100 text-gray-800 border-gray-300'
    }
  }

  if (uiElements.length === 0) {
    return (
      <div className="text-center py-8 text-gray-400">
        <p>暂无检测到的UI元素</p>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {uiElements.map((element) => (
        <div
          key={element.id}
          className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
        >
          <div className="flex items-center justify-between mb-2">
            <div>
              <span className="font-medium text-gray-700">{element.element}</span>
              <span className="text-xs text-gray-400 ml-2">帧 {element.frame}</span>
            </div>
            <span className={`px-2 py-1 rounded text-xs border ${getColorTypeStyle(element.colorType)}`}>
              {element.colorType === 'Green_Positive' ? '正向' :
               element.colorType === 'Red_Negative' ? '负向' : '中性'}
            </span>
          </div>
          
          {editingId === element.id ? (
            <div className="flex space-x-2">
              <input
                type="text"
                value={tempValue}
                onChange={(e) => setTempValue(e.target.value)}
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                autoFocus
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleEditComplete(element.id)
                  if (e.key === 'Escape') setEditingId(null)
                }}
              />
              <button
                onClick={() => handleEditComplete(element.id)}
                className="px-4 py-2 bg-primary text-white rounded-lg hover:opacity-90"
              >
                确定
              </button>
              <button
                onClick={() => setEditingId(null)}
                className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300"
              >
                取消
              </button>
            </div>
          ) : (
            <div className="flex items-center justify-between">
              <span className="text-xl font-bold text-gray-800">{element.value}</span>
              <button
                onClick={() => handleEditStart(element)}
                className="px-3 py-1 text-primary hover:text-indigo-700 text-sm"
              >
                编辑
              </button>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}