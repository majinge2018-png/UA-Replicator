import React from 'react'

interface TimelineSegment {
  id: string
  type: 'hook' | 'gameplay' | 'cta'
  startFrame: number
  endFrame: number
  thumbnail: string
}

interface TimelineViewerProps {
  timeline: TimelineSegment[]
}

export function TimelineViewer({ timeline }: TimelineViewerProps) {
  const getSegmentColor = (type: string) => {
    switch (type) {
      case 'hook': return 'bg-red-500'
      case 'gameplay': return 'bg-blue-500'
      case 'cta': return 'bg-green-500'
      default: return 'bg-gray-500'
    }
  }

  const getSegmentName = (type: string) => {
    switch (type) {
      case 'hook': return '钩子区域'
      case 'gameplay': return '玩法内容'
      case 'cta': return '转化引导'
      default: return '未知'
    }
  }

  if (timeline.length === 0) {
    return (
      <div className="text-center py-12 text-gray-400">
        <p>暂无时间轴数据</p>
      </div>
    )
  }

  const totalFrames = timeline[timeline.length - 1].endFrame

  return (
    <div className="space-y-4">
      {/* Timeline Track */}
      <div className="h-12 bg-gray-100 rounded-lg relative overflow-hidden">
        {timeline.map((segment, index) => {
          const startPercent = (segment.startFrame / totalFrames) * 100
          const widthPercent = ((segment.endFrame - segment.startFrame) / totalFrames) * 100
          
          return (
            <div
              key={segment.id}
              className={`absolute h-full ${getSegmentColor(segment.type)} opacity-75 cursor-pointer hover:opacity-100 transition-opacity`}
              style={{
                left: `${startPercent}%`,
                width: `${widthPercent}%`
              }}
            >
              <div className="h-full flex items-center justify-center">
                <span className="text-white text-xs font-bold px-2 truncate">
                  {getSegmentName(segment.type)}
                </span>
              </div>
            </div>
          )
        })}
      </div>

      {/* Segment Details */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {timeline.map((segment) => (
          <div
            key={segment.id}
            className="bg-gray-50 rounded-lg p-4 hover:bg-gray-100 transition-colors cursor-pointer"
          >
            <div className="flex items-center space-x-2 mb-2">
              <span className={`w-3 h-3 rounded-full ${getSegmentColor(segment.type)}`}></span>
              <span className="font-semibold text-gray-700">{getSegmentName(segment.type)}</span>
            </div>
            <img
              src={segment.thumbnail}
              alt={getSegmentName(segment.type)}
              className="w-full h-24 object-cover rounded mb-2"
            />
            <div className="text-xs text-gray-500">
              <p>帧: {segment.startFrame} - {segment.endFrame}</p>
              <p>时长: {((segment.endFrame - segment.startFrame) / 30).toFixed(1)}s</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}