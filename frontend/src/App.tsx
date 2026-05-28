import React, { useState } from 'react'
import { VideoUploader } from './components/VideoUploader'
import { TimelineViewer } from './components/TimelineViewer'
import { StyleSelector } from './components/StyleSelector'
import { ValueEditor } from './components/ValueEditor'
import { RenderQueue } from './components/RenderQueue'
import { AnalysisPanel } from './components/AnalysisPanel'

interface TimelineSegment {
  id: string
  type: 'hook' | 'gameplay' | 'cta'
  startFrame: number
  endFrame: number
  thumbnail: string
}

interface VideoAnalysis {
  id: string
  status: 'idle' | 'analyzing' | 'completed'
  timeline: TimelineSegment[]
  uiElements: any[]
}

function App() {
  const [videoFile, setVideoFile] = useState<File | null>(null)
  const [videoDataUrl, setVideoDataUrl] = useState<string | null>(null)
  const [analysis, setAnalysis] = useState<VideoAnalysis | null>(null)
  const [selectedStyle, setSelectedStyle] = useState<string>('HanWei')
  const [renderQueue, setRenderQueue] = useState<any[]>([])
  const [currentStep, setCurrentStep] = useState<number>(0)

  const handleVideoUpload = (file: File) => {
    setVideoFile(file)
    
    // 创建预览URL
    const url = URL.createObjectURL(file)
    setVideoDataUrl(url)
    
    // 开始分析
    startAnalysis(file)
  }

  const startAnalysis = (file: File) => {
    setAnalysis({
      id: 'demo-1',
      status: 'analyzing',
      timeline: [],
      uiElements: []
    })
    
    setCurrentStep(1)
    
    // 模拟分析过程
    setTimeout(() => {
      setAnalysis({
        id: 'demo-1',
        status: 'completed',
        timeline: [
          {
            id: 'hook-1',
            type: 'hook',
            startFrame: 0,
            endFrame: 90,
            thumbnail: 'https://picsum.photos/200/112?random=1'
          },
          {
            id: 'gameplay-1',
            type: 'gameplay',
            startFrame: 90,
            endFrame: 600,
            thumbnail: 'https://picsum.photos/200/112?random=2'
          },
          {
            id: 'cta-1',
            type: 'cta',
            startFrame: 600,
            endFrame: 900,
            thumbnail: 'https://picsum.photos/200/112?random=3'
          }
        ],
        uiElements: [
          { id: 'ui-1', frame: 150, element: 'Gate_Left', value: 'X2', colorType: 'Green_Positive' },
          { id: 'ui-2', frame: 300, element: 'Gate_Right', value: 'X100', colorType: 'Green_Positive' },
          { id: 'ui-3', frame: 750, element: 'Defeat', value: 'DEFEAT', colorType: 'Red_Negative' }
        ]
      })
      setCurrentStep(2)
    }, 3000)
  }

  const handleStyleSelect = (style: string) => {
    setSelectedStyle(style)
    setCurrentStep(3)
  }

  const handleValueUpdate = (uiElementId: string, newValue: string) => {
    if (analysis) {
      setAnalysis({
        ...analysis,
        uiElements: analysis.uiElements.map(el => 
          el.id === uiElementId ? { ...el, value: newValue } : el
        )
      })
    }
  }

  const handleAddToQueue = () => {
    if (!analysis) return
    
    const newTask = {
      id: `task-${Date.now()}`,
      videoFile: videoFile?.name,
      style: selectedStyle,
      status: 'pending' as const,
      progress: 0,
      createdAt: new Date().toISOString()
    }
    
    setRenderQueue([...renderQueue, newTask])
    setCurrentStep(4)
  }

  const handleStartRender = (taskId: string) => {
    setRenderQueue(renderQueue.map(task => 
      task.id === taskId ? { ...task, status: 'rendering', progress: 0 } : task
    ))
    
    // 模拟渲染进度
    let progress = 0
    const interval = setInterval(() => {
      progress += Math.random() * 15
      if (progress >= 100) {
        progress = 100
        clearInterval(interval)
        
        setRenderQueue(renderQueue.map(task => 
          task.id === taskId ? { ...task, status: 'completed', progress: 100 } : task
        ))
      } else {
        setRenderQueue(renderQueue.map(task => 
          task.id === taskId ? { ...task, progress } : task
        ))
      }
    }, 500)
  }

  const steps = [
    { title: '上传视频', description: '选择或拖放原始买量视频' },
    { title: '分析解构', description: 'AI自动分析视频结构和元素' },
    { title: '风格选择', description: '选择目标风格进行一键换皮' },
    { title: '数值编辑', description: '自定义数值和UI元素' },
    { title: '渲染输出', description: '生成全新的买量视频' }
  ]

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header */}
      <header className="gradient-bg text-white shadow-lg">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-white rounded-lg flex items-center justify-center">
                <span className="text-indigo-600 font-bold text-xl">UA</span>
              </div>
              <div>
                <h1 className="text-2xl font-bold">UA-Replicator</h1>
                <p className="text-indigo-200 text-sm">买量视频自动复刻系统</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <button className="px-4 py-2 bg-white bg-opacity-20 rounded-lg hover:bg-opacity-30 transition">
                历史项目
              </button>
              <button className="px-4 py-2 bg-white text-indigo-600 rounded-lg hover:bg-opacity-90 transition font-medium">
                帮助文档
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Progress Steps */}
      <div className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            {steps.map((step, index) => (
              <div key={index} className="flex items-center">
                <div className={`flex flex-col items-center ${index <= currentStep ? 'opacity-100' : 'opacity-40'}`}>
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center font-bold text-white mb-2 ${
                    index < currentStep ? 'bg-green-500' : index === currentStep ? 'bg-primary animate-pulse-slow' : 'bg-gray-300'
                  }`}>
                    {index < currentStep ? '✓' : index + 1}
                  </div>
                  <div className="text-center">
                    <p className="font-medium text-gray-800">{step.title}</p>
                    <p className="text-xs text-gray-500">{step.description}</p>
                  </div>
                </div>
                {index < steps.length - 1 && (
                  <div className={`flex-1 h-1 mx-4 ${index < currentStep ? 'bg-green-500' : 'bg-gray-300'}`}></div>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column - Video & Timeline */}
          <div className="lg:col-span-2 space-y-6">
            {/* Video Preview */}
            <div className="bg-white rounded-xl card-shadow p-6">
              <h2 className="text-lg font-bold text-gray-800 mb-4">视频预览</h2>
              <VideoUploader 
                onVideoUpload={handleVideoUpload}
                videoDataUrl={videoDataUrl}
                analysis={analysis}
              />
            </div>

            {/* Timeline */}
            <div className="bg-white rounded-xl card-shadow p-6">
              <h2 className="text-lg font-bold text-gray-800 mb-4">营销结构时间轴</h2>
              <TimelineViewer timeline={analysis?.timeline || []} />
            </div>

            {/* Analysis Panel */}
            {analysis && (
              <div className="bg-white rounded-xl card-shadow p-6">
                <h2 className="text-lg font-bold text-gray-800 mb-4">分析结果</h2>
                <AnalysisPanel analysis={analysis} />
              </div>
            )}
          </div>

          {/* Right Column - Controls */}
          <div className="space-y-6">
            {/* Style Selector */}
            <div className="bg-white rounded-xl card-shadow p-6">
              <h2 className="text-lg font-bold text-gray-800 mb-4">选择风格</h2>
              <StyleSelector 
                selectedStyle={selectedStyle}
                onStyleSelect={handleStyleSelect}
                disabled={!analysis || analysis.status !== 'completed'}
              />
            </div>

            {/* Value Editor */}
            {analysis && analysis.status === 'completed' && (
              <div className="bg-white rounded-xl card-shadow p-6">
                <h2 className="text-lg font-bold text-gray-800 mb-4">数值自定义</h2>
                <ValueEditor 
                  uiElements={analysis.uiElements}
                  onValueUpdate={handleValueUpdate}
                />
              </div>
            )}

            {/* Action Button */}
            {currentStep >= 2 && (
              <button 
                onClick={handleAddToQueue}
                className="w-full py-4 bg-gradient-to-r from-primary to-secondary text-white rounded-xl font-bold text-lg hover:opacity-90 transition shadow-lg"
              >
                🎬 添加到渲染队列
              </button>
            )}

            {/* Render Queue */}
            <div className="bg-white rounded-xl card-shadow p-6">
              <h2 className="text-lg font-bold text-gray-800 mb-4">渲染队列</h2>
              <RenderQueue 
                queue={renderQueue}
                onStartRender={handleStartRender}
              />
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-gray-800 text-white mt-12">
        <div className="max-w-7xl mx-auto px-4 py-6">
          <div className="flex items-center justify-between">
            <p>© 2026 UA-Replicator. All rights reserved.</p>
            <div className="flex items-center space-x-4">
              <span className="text-gray-400 text-sm">Powered by 火山引擎</span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  )
}

export default App