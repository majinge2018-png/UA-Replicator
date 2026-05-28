import React from 'react'

interface RenderTask {
  id: string
  videoFile: string
  style: string
  status: 'pending' | 'rendering' | 'completed'
  progress: number
  createdAt: string
}

interface RenderQueueProps {
  queue: RenderTask[]
  onStartRender: (taskId: string) => void
}

export function RenderQueue({ queue, onStartRender }: RenderQueueProps) {
  const getStatusDisplay = (status: string) => {
    switch (status) {
      case 'pending':
        return { text: '等待中', color: 'text-gray-500', bg: 'bg-gray-100' }
      case 'rendering':
        return { text: '渲染中', color: 'text-blue-500', bg: 'bg-blue-100' }
      case 'completed':
        return { text: '已完成', color: 'text-green-500', bg: 'bg-green-100' }
      default:
        return { text: '未知', color: 'text-gray-500', bg: 'bg-gray-100' }
    }
  }

  const getStyleName = (style: string) => {
    const styleMap: { [key: string]: string } = {
      'HanWei': '汉魏三国',
      'Fantasy3A': '3A魔幻',
      'Anime': '日式动漫',
      'Modern': '现代都市'
    }
    return styleMap[style] || style
  }

  if (queue.length === 0) {
    return (
      <div className="text-center py-8 text-gray-400">
        <p>🎬 渲染队列为空</p>
        <p className="text-sm mt-2">选择风格后添加任务</p>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {queue.map((task) => {
        const statusDisplay = getStatusDisplay(task.status)
        
        return (
          <div
            key={task.id}
            className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
          >
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center space-x-3">
                <div className={`w-3 h-3 rounded-full ${
                  task.status === 'rendering' ? 'bg-blue-500 animate-pulse' :
                  task.status === 'completed' ? 'bg-green-500' : 'bg-gray-400'
                }`}></div>
                <div>
                  <p className="font-medium text-gray-800 text-sm truncate max-w-[150px]">
                    {task.videoFile}
                  </p>
                  <p className="text-xs text-gray-500">
                    风格: {getStyleName(task.style)}
                  </p>
                </div>
              </div>
              <span className={`px-2 py-1 rounded text-xs ${statusDisplay.bg} ${statusDisplay.color}`}>
                {statusDisplay.text}
              </span>
            </div>
            
            {task.status !== 'completed' && (
              <div className="mb-3">
                <div className="flex justify-between text-xs text-gray-500 mb-1">
                  <span>进度</span>
                  <span>{Math.round(task.progress)}%</span>
                </div>
                <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-primary to-secondary transition-all duration-300"
                    style={{ width: `${task.progress}%` }}
                  ></div>
                </div>
              </div>
            )}
            
            <div className="flex justify-end space-x-2">
              {task.status === 'pending' && (
                <button
                  onClick={() => onStartRender(task.id)}
                  className="px-3 py-1.5 bg-primary text-white text-sm rounded-lg hover:opacity-90"
                >
                  开始渲染
                </button>
              )}
              {task.status === 'completed' && (
                <>
                  <button className="px-3 py-1.5 text-primary text-sm hover:text-indigo-700">
                    下载视频
                  </button>
                  <button className="px-3 py-1.5 text-gray-500 text-sm hover:text-gray-700">
                    查看
                  </button>
                </>
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}