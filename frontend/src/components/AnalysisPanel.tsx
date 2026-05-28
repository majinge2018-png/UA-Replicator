import React from 'react'

interface Analysis {
  id: string
  status: 'idle' | 'analyzing' | 'completed'
  timeline: any[]
  uiElements: any[]
}

interface AnalysisPanelProps {
  analysis: Analysis
}

export function AnalysisPanel({ analysis }: AnalysisPanelProps) {
  if (analysis.status === 'analyzing') {
    return (
      <div className="text-center py-8">
        <div className="w-12 h-12 mx-auto mb-4 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
        <p className="text-gray-600">正在使用AI分析视频...</p>
        <p className="text-sm text-gray-400 mt-2">检测语义、轨迹、数值变化</p>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      <div className="bg-gradient-to-br from-red-50 to-red-100 rounded-lg p-4">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 bg-red-500 rounded-lg flex items-center justify-center">
            <span className="text-white text-xl">🎣</span>
          </div>
          <div>
            <p className="text-2xl font-bold text-red-700">1</p>
            <p className="text-sm text-red-600">钩子区域</p>
          </div>
        </div>
      </div>
      
      <div className="bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg p-4">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 bg-blue-500 rounded-lg flex items-center justify-center">
            <span className="text-white text-xl">🎮</span>
          </div>
          <div>
            <p className="text-2xl font-bold text-blue-700">1</p>
            <p className="text-sm text-blue-600">玩法内容</p>
          </div>
        </div>
      </div>
      
      <div className="bg-gradient-to-br from-green-50 to-green-100 rounded-lg p-4">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 bg-green-500 rounded-lg flex items-center justify-center">
            <span className="text-white text-xl">📱</span>
          </div>
          <div>
            <p className="text-2xl font-bold text-green-700">1</p>
            <p className="text-sm text-green-600">转化引导</p>
          </div>
        </div>
      </div>
      
      <div className="md:col-span-3 bg-gray-50 rounded-lg p-4">
        <h3 className="font-semibold text-gray-700 mb-3">检测到的UI元素</h3>
        <div className="flex flex-wrap gap-2">
          {analysis.uiElements.map((el, index) => (
            <div
              key={el.id}
              className={`px-3 py-1 rounded-full text-sm ${
                el.colorType === 'Green_Positive' ? 'bg-green-200 text-green-800' :
                el.colorType === 'Red_Negative' ? 'bg-red-200 text-red-800' :
                'bg-gray-200 text-gray-800'
              }`}
            >
              {el.element}: {el.value}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}