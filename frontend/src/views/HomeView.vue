<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import axios from 'axios'

// --- Types ---
interface LogEntry {
  timestamp: string
  message: string
  details?: {
    type: 'image_prompt' | 'narration'
    positive?: string
    negative?: string
    text?: string
    emotion?: string
  }
}

interface Usage {
  llm?: {
    model: string
    input_tokens: number
    output_tokens: number
  }
  images?: Array<{
    model: string
    count: number
  }>
  audios?: Array<{
    model: string
    characters: number
  }>
}

interface TaskHistory {
  id: string
  novelText: string
  status: 'completed' | 'failed'
  videoUrl?: string
  usage?: Usage
  createdAt: string
  completedAt?: string
}

interface HistoryStore {
  tasks: TaskHistory[]
  totalUsage: {
    llmInputTokens: number
    llmOutputTokens: number
    imageCount: number
    audioCharacters: number
  }
}

// --- State ---
const novelText = ref('')
const loading = ref(false)
const taskId = ref('')
const status = ref('')
const resultVideo = ref('')
const logs = ref<LogEntry[]>([])
const usage = ref<Usage | null>(null)
const logsContainer = ref<HTMLElement | null>(null)

// 监听日志变化，自动滚动到底部
watch(logs, async () => {
  await nextTick()
  if (logsContainer.value) {
    logsContainer.value.scrollTop = logsContainer.value.scrollHeight
  }
}, { deep: true })

// --- Polling Control ---
const MAX_POLL_COUNT = 1200  // 10分钟 (500ms × 1200)
let pollCount = 0

// --- History Management ---
const STORAGE_KEY = 'ai_video_history'

const getDefaultHistory = (): HistoryStore => ({
  tasks: [],
  totalUsage: {
    llmInputTokens: 0,
    llmOutputTokens: 0,
    imageCount: 0,
    audioCharacters: 0
  }
})

const loadHistory = (): HistoryStore => {
  try {
    const data = localStorage.getItem(STORAGE_KEY)
    if (!data) return getDefaultHistory()
    
    const parsed = JSON.parse(data)
    
    // 简单的结构校验
    if (!parsed.tasks || !Array.isArray(parsed.tasks) || !parsed.totalUsage) {
      console.warn('历史记录数据结构无效，已重置')
      return getDefaultHistory()
    }
    
    return parsed
  } catch (error) {
    console.warn('历史记录数据损坏，已重置:', error)
    return getDefaultHistory()
  }
}

const saveHistory = (historyData: HistoryStore) => {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(historyData))
}

const history = ref<HistoryStore>(loadHistory())

// --- Actions ---
const addLog = (msg: string) => {
  logs.value.push({
    timestamp: new Date().toISOString(),
    message: `[${new Date().toLocaleTimeString()}] ${msg}`
  })
}

const startGeneration = async () => {
  if (!novelText.value) return
  
  loading.value = true
  logs.value = []
  status.value = 'starting'
  resultVideo.value = '' // Clear old video
  usage.value = null // Clear old usage
  pollCount = 0  // 重置轮询计数器
  
  try {
    const response = await axios.post('/api/v1/workflow/start', {
      novel_text: novelText.value
    })
    
    taskId.value = response.data.task_id
    
    // 开始快速轮询状态（500ms间隔实现实时日志）
    pollStatus()
    
  } catch (error) {
    logs.value.push({
      timestamp: new Date().toISOString(),
      message: `Error: ${error}`
    })
    loading.value = false
  }
}

const pollStatus = async () => {
  if (!taskId.value) return
  
  if (++pollCount > MAX_POLL_COUNT) {
    loading.value = false
    logs.value.push({
      timestamp: new Date().toISOString(),
      message: '⚠️ 轮询超时（10分钟），任务可能仍在后台运行'
    })
    return
  }
  
  try {
    const response = await axios.get(`/api/v1/workflow/status/${taskId.value}`)
    const data = response.data
    
    console.log(`[轮询 #${pollCount}] 状态:`, data.status, '日志数:', data.logs?.length || 0)
    
    status.value = data.status
    
    // 获取并同步后端日志
    if (data.logs && Array.isArray(data.logs)) {
      logs.value = [...data.logs]  // 创建新数组确保 Vue 响应式更新
    }
    
    if (data.status === 'completed') {
      loading.value = false
      resultVideo.value = `${data.result_video}?t=${Date.now()}`
      usage.value = data.usage
      
      // 保存到历史
      const taskHistory: TaskHistory = {
        id: taskId.value,
        novelText: novelText.value,
        status: 'completed',
        videoUrl: data.result_video,
        usage: data.usage,
        createdAt: new Date().toISOString(),
        completedAt: new Date().toISOString()
      }
      
      history.value.tasks.unshift(taskHistory)
      
      if (history.value.tasks.length > 50) {
        history.value.tasks = history.value.tasks.slice(0, 50)
        history.value.totalUsage = recalculateTotalUsage(history.value.tasks)
      } else {
        if (data.usage) {
          if (data.usage.llm) {
            history.value.totalUsage.llmInputTokens += data.usage.llm.input_tokens
            history.value.totalUsage.llmOutputTokens += data.usage.llm.output_tokens
          }
          if (data.usage.images) {
            history.value.totalUsage.imageCount += data.usage.images.reduce((sum: number, img: any) => sum + img.count, 0)
          }
          if (data.usage.audios) {
            history.value.totalUsage.audioCharacters += data.usage.audios.reduce((sum: number, aud: any) => sum + aud.characters, 0)
          }
        }
      }
      
      saveHistory(history.value)
    } else if (data.status === 'failed') {
      loading.value = false
    } else {
      // 处理中时使用更快的轮询间隔（500ms）实现实时日志
      setTimeout(pollStatus, 500)
    }
    
  } catch (error) {
    console.error('[轮询错误]', error)
    logs.value.push({
      timestamp: new Date().toISOString(),
      message: `❌ 轮询错误: ${error}`
    })
    loading.value = false
  }
}

const viewHistoryTask = (task: TaskHistory) => {
  novelText.value = task.novelText
  resultVideo.value = task.videoUrl ? `${task.videoUrl}?t=${Date.now()}` : ''
  usage.value = task.usage || null
  taskId.value = task.id
  status.value = 'completed'
  logs.value = [
    { timestamp: new Date().toISOString(), message: `[历史任务] ${task.id}` },
    { timestamp: new Date().toISOString(), message: `完成时间: ${new Date(task.completedAt!).toLocaleString('zh-CN')}` }
  ]
}

const recalculateTotalUsage = (tasks: TaskHistory[]): HistoryStore['totalUsage'] => {
  return tasks.reduce((acc, task) => {
    if (task.usage) {
      if (task.usage.llm) {
        acc.llmInputTokens += task.usage.llm.input_tokens
        acc.llmOutputTokens += task.usage.llm.output_tokens
      }
      if (task.usage.images) {
        acc.imageCount += task.usage.images.reduce((sum, img) => sum + img.count, 0)
      }
      if (task.usage.audios) {
        acc.audioCharacters += task.usage.audios.reduce((sum, aud) => sum + aud.characters, 0)
      }
    }
    return acc
  }, {
    llmInputTokens: 0,
    llmOutputTokens: 0,
    imageCount: 0,
    audioCharacters: 0
  })
}

const clearHistory = () => {
  if (confirm('确定要清空所有历史记录吗？此操作不可恢复。')) {
    history.value = { 
      tasks: [], 
      totalUsage: { 
        llmInputTokens: 0, 
        llmOutputTokens: 0, 
        imageCount: 0, 
        audioCharacters: 0 
      } 
    }
    saveHistory(history.value)
  }
}
</script>

<template>
  <div class="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 p-6">
    <div class="max-w-7xl mx-auto">
      <!-- 顶部标题栏 -->
      <div class="mb-6">
        <h1 class="text-3xl font-bold bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent">
          AI 视频生成器
        </h1>
        <p class="text-sm text-gray-600 mt-1">将小说片段转化为精彩短视频</p>
      </div>

      <!-- 累计消耗看板 -->
      <div class="bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500 rounded-2xl shadow-lg p-6 mb-6">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-white text-base font-semibold">
            📊 累计 API 消耗
          </h2>
        </div>
        <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div class="bg-white/10 backdrop-blur-sm rounded-lg p-3 border border-white/20">
            <div class="text-xs text-white/60 mb-1">LLM 输入</div>
            <div class="text-2xl font-bold text-white">{{ history.totalUsage.llmInputTokens.toLocaleString() }}</div>
            <div class="text-xs text-white/50 mt-0.5">tokens</div>
          </div>
          <div class="bg-white/10 backdrop-blur-sm rounded-lg p-3 border border-white/20">
            <div class="text-xs text-white/60 mb-1">LLM 输出</div>
            <div class="text-2xl font-bold text-white">{{ history.totalUsage.llmOutputTokens.toLocaleString() }}</div>
            <div class="text-xs text-white/50 mt-0.5">tokens</div>
          </div>
          <div class="bg-white/10 backdrop-blur-sm rounded-lg p-3 border border-white/20">
            <div class="text-xs text-white/60 mb-1">图片生成</div>
            <div class="text-2xl font-bold text-white">{{ history.totalUsage.imageCount }}</div>
            <div class="text-xs text-white/50 mt-0.5">张</div>
          </div>
          <div class="bg-white/10 backdrop-blur-sm rounded-lg p-3 border border-white/20">
            <div class="text-xs text-white/60 mb-1">语音合成</div>
            <div class="text-2xl font-bold text-white">{{ history.totalUsage.audioCharacters.toLocaleString() }}</div>
            <div class="text-xs text-white/50 mt-0.5">字符</div>
          </div>
        </div>
      </div>

      <!-- 主体两栏布局 -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <!-- 左侧：输入 + 结果 + 历史 (2/3) -->
        <div class="lg:col-span-2 space-y-6">
          <!-- 输入区 -->
          <div class="bg-white rounded-xl shadow-md p-6">
            <h2 class="text-lg font-semibold text-gray-900 mb-3">
              📝 输入小说片段
            </h2>
            <textarea
              v-model="novelText"
              rows="6"
              class="w-full px-4 py-3 border border-gray-200 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition text-sm"
              placeholder="粘贴精彩的小说片段，AI 将自动生成短视频推文..."
            ></textarea>
            <div class="mt-4 flex justify-end">
              <button
                @click="startGeneration"
                :disabled="loading || !novelText"
                class="px-6 py-2.5 bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-lg font-medium hover:shadow-lg transform hover:scale-105 transition disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
              >
                <span v-if="loading">⏳ 生成中...</span>
                <span v-else>✨ 开始生成</span>
              </button>
            </div>
          </div>

          <!-- 结果预览 -->
          <div v-if="resultVideo" class="bg-white rounded-xl shadow-md p-6">
            <h2 class="text-lg font-semibold text-gray-900 mb-4">
              ✅ 生成结果
            </h2>
            <div class="max-w-sm mx-auto">
              <div class="rounded-lg overflow-hidden shadow-lg" style="aspect-ratio: 9/16;">
                <video :key="resultVideo" controls class="w-full h-full object-cover">
                  <source :src="resultVideo" type="video/mp4">
                </video>
              </div>
              <a 
                :href="resultVideo" 
                download="video.mp4"
                class="mt-4 w-full inline-flex justify-center items-center px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700 transition"
              >
                📥 下载视频
              </a>
            </div>
          </div>

          <!-- 历史任务 - 更紧凑 -->
          <div v-if="history.tasks.length > 0" class="bg-white rounded-xl shadow-md p-6">
            <div class="flex items-center justify-between mb-4">
              <h2 class="text-lg font-semibold text-gray-900">
                📜 历史任务
              </h2>
              <button 
                @click="clearHistory"
                class="text-xs text-red-600 hover:text-red-800 font-medium"
              >
                清空
              </button>
            </div>
            <div class="space-y-2 max-h-80 overflow-y-auto">
              <div 
                v-for="task in history.tasks" 
                :key="task.id"
                class="border border-gray-100 rounded-lg p-3 hover:border-indigo-200 hover:bg-indigo-50/50 cursor-pointer transition"
                @click="viewHistoryTask(task)"
              >
                <div class="flex items-start justify-between gap-2">
                  <p class="text-sm text-gray-700 line-clamp-1 flex-1">{{ task.novelText }}</p>
                  <span class="px-2 py-0.5 bg-green-100 text-green-700 rounded text-xs font-medium whitespace-nowrap">完成</span>
                </div>
                <div class="flex items-center gap-3 mt-2 text-xs text-gray-500">
                  <span>{{ new Date(task.createdAt).toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }) }}</span>
                  <span v-if="task.usage?.llm">
                    🤖 {{ task.usage.llm.input_tokens + task.usage.llm.output_tokens }}
                  </span>
                  <span v-if="task.usage?.images">
                    🖼️ {{ task.usage.images.reduce((sum, img) => sum + img.count, 0) }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 右侧：日志 + API 消耗 (1/3) -->
        <div class="space-y-6">
          <!-- 生成日志 -->
          <div v-if="taskId" class="bg-white rounded-xl shadow-md p-6 sticky top-6">
            <div class="flex items-center justify-between mb-4">
              <h2 class="text-lg font-semibold text-gray-900">
                🔄 实时进度
              </h2>
              <span class="text-xs text-gray-500 font-mono">{{ logs.length }} 条日志</span>
            </div>
            <div class="bg-gray-900 rounded-lg p-3 h-96 overflow-y-auto" ref="logsContainer">
              <div v-for="(log, index) in logs" :key="index" class="mb-2">
                <!-- 普通日志 -->
                <div v-if="!log.details" class="text-gray-300 font-mono text-sm">
                  <span class="text-gray-500">{{ new Date(log.timestamp).toLocaleTimeString('zh-CN') }}</span>
                  <span class="ml-2">{{ log.message }}</span>
                </div>
                
                <!-- 图片 Prompt 日志 -->
                <div v-else-if="log.details.type === 'image_prompt'" class="bg-blue-900 bg-opacity-30 rounded-lg p-2.5 border border-blue-700">
                  <div class="text-blue-300 font-mono text-sm mb-2">
                    <span class="text-gray-500">{{ new Date(log.timestamp).toLocaleTimeString('zh-CN') }}</span>
                    <span class="ml-2">{{ log.message }}</span>
                  </div>
                   <div class="mt-2 space-y-2">
                    <details class="group">
                      <summary class="cursor-pointer text-blue-400 text-xs font-semibold hover:text-blue-300 list-none">
                        📝 正向提示词
                      </summary>
                      <div class="mt-2 pl-5 text-xs text-gray-300 bg-gray-800 bg-opacity-50 rounded p-2">
                        {{ log.details.positive }}
                      </div>
                    </details>
                    
                    <details v-if="log.details.negative" class="group">
                      <summary class="cursor-pointer text-red-400 text-xs font-semibold hover:text-red-300 list-none">
                        🚫 负向提示词
                      </summary>
                      <div class="mt-2 pl-5 text-xs text-gray-300 bg-gray-800 bg-opacity-50 rounded p-2">
                        {{ log.details.negative }}
                      </div>
                    </details>
                  </div>
                </div>
                
                <!-- 语音文本日志 -->
                <div v-else-if="log.details.type === 'narration'" class="bg-purple-900 bg-opacity-30 rounded-lg p-2.5 border border-purple-700">
                  <div class="text-purple-300 font-mono text-sm mb-2">
                    <span class="text-gray-500">{{ new Date(log.timestamp).toLocaleTimeString('zh-CN') }}</span>
                    <span class="ml-2">{{ log.message }}</span>
                    <span v-if="log.details.emotion" class="ml-2 text-xs px-2 py-0.5 bg-purple-800 rounded">{{ log.details.emotion }}</span>
                  </div>
                  <details class="group">
                    <summary class="cursor-pointer text-purple-400 text-xs font-semibold hover:text-purple-300 list-none">
                      🎙️ 旁白文本
                    </summary>
                    <div class="mt-2 pl-5 text-sm text-gray-200 bg-gray-800 bg-opacity-50 rounded p-3 leading-relaxed">
                      {{ log.details.text }}
                    </div>
                  </details>
                </div>
              </div>
              
              <div v-if="logs.length === 0" class="text-gray-500 text-center py-12">
                <div class="text-5xl mb-3 opacity-50">⏱️</div>
                <p>等待任务开始...</p>
              </div>
            </div>
          </div>

          <!-- API 消耗统计 -->
          <div v-if="usage" class="bg-white rounded-xl shadow-md p-6">
            <h2 class="text-lg font-semibold text-gray-900 mb-4">
              💰 本次消耗
            </h2>
            <div class="space-y-2">
              <div v-if="usage.llm" class="bg-blue-50 rounded-lg p-3">
                <div class="text-xs text-blue-900 font-medium mb-1">{{ usage.llm.model }}</div>
                <div class="text-sm text-blue-700">
                  输入 {{ usage.llm.input_tokens }} | 输出 {{ usage.llm.output_tokens }}
                </div>
              </div>
              <div v-if="usage.images && usage.images.length > 0" class="bg-green-50 rounded-lg p-3">
                <div class="text-xs text-green-900 font-medium mb-1">图片生成</div>
                <div class="text-sm text-green-700">
                  {{ usage.images.reduce((sum, img) => sum + img.count, 0) }} 张 ({{ usage.images[0]?.model }})
                </div>
              </div>
              <div v-if="usage.audios && usage.audios.length > 0" class="bg-purple-50 rounded-lg p-3">
                <div class="text-xs text-purple-900 font-medium mb-1">语音合成</div>
                <div class="text-sm text-purple-700">
                  {{ usage.audios.reduce((sum, aud) => sum + aud.characters, 0) }} 字符
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
