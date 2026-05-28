import React from 'react'

interface VideoUploaderProps {
  onVideoUpload: (file: File) => void
  videoDataUrl: string | null
  analysis: any
}

export function VideoUploader({ onVideoUpload, videoDataUrl, analysis }: VideoUploaderProps) {
  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    const files = e.dataTransfer.files
    if (files.length > 0 && files[0].type.startsWith('video/')) {
      onVideoUpload(files[0])
    }
  }

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files
    if (files && files.length > 0) {
      onVideoUpload(files[0])
    }
  }

  return (
    <div>
      {!videoDataUrl ? (
        <div
          onDrop={handleDrop}
          onDragOver={(e) => e.preventDefault()}
          onClick={() => document.getElementById('fileInput')?.click()}
          className="border-2 border-dashed border-gray-300 rounded-xl p-12 text-center cursor-pointer hover:border-primary transition-colors"
        >
          <div className="w-16 h-16 mx-auto mb-4 bg-gray-100 rounded-full flex items-center justify-center">
            <span className="text-4xl">🎥</span>
          </div>
          <h3 className="text-lg font-semibold text-gray-700 mb-2">拖放视频文件到这里</h3>
          <p className="text-gray-500 mb-4">或点击选择文件</p>
          <p className="text-sm text-gray-400">支持 MP4、AVI、MOV 格式，最大 500MB</p>
          <input
            id="fileInput"
            type="file"
            accept="video/*"
            onChange={handleFileInput}
            className="hidden"
          />
        </div>
      ) : (
        <div className="space-y-4">
          <div className="aspect-video bg-black rounded-xl overflow-hidden">
            <video
              src={videoDataUrl}
              controls
              className="w-full h-full object-contain"
            />
          </div>
          
          {analysis && (
            <div className="space-y-2">
              <div className="flex items-center space-x-2">
                <span className={`w-3 h-3 rounded-full ${
                  analysis.status === 'analyzing' ? 'bg-yellow-500 animate-pulse' :
                  analysis.status === 'completed' ? 'bg-green-500' : 'bg-gray-400'
                }`}></span>
                <span className="text-sm text-gray-600">
                  {analysis.status === 'analyzing' ? '正在分析视频...' :
                   analysis.status === 'completed' ? '分析完成' : '等待开始'}
                </span>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}