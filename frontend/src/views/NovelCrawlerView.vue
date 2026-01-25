<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import axios from 'axios'

// --- Types ---
interface LogEntry {
  timestamp: string
  message: string
}

interface NovelMetadata {
  novel_id: string
  title: string
  author: string
  total_chapters: number
  crawled_chapters: number
  created_at: string
  updated_at: string
}

// --- State ---
const novelName = ref('')
const loading = ref(false)
const taskId = ref('')
const status = ref('')
const logs = ref<LogEntry[]>([])
const novelList = ref<NovelMetadata[]>([])
const logsContainer = ref<HTMLElement | null>(null)

// 自动滚动日志到底部
watch(logs, async () => {
  await nextTick()
  if (logsContainer.value) {
    logsContainer.value.scrollTop = logsContainer.value.scrollHeight
  }
}, { deep: true })

// --- 轮询控制 ---
const MAX_POLL_COUNT = 600  // 5分钟
let pollCount = 0

// --- Actions ---
const startCrawl = async () => {
  if (!novelName.value) return
  
  loading.value = true
  logs.value = []
  status.value = 'starting'
  pollCount = 0
  
  try {
    const response = await axios.post('/api/v1/novel/crawl', {
      novel_name: novelName.value
    })
    
    taskId.value = response.data.task_id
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
      message: '⚠️ 轮询超时，任务可能仍在后台运行'
    })
    return
  }
  
  try {
    const response = await axios.get(`/api/v1/novel/status/${taskId.value}`)
    const data = response.data
    
    status.value = data.status
    
    if (data.logs && Array.isArray(data.logs)) {
      logs.value = [...data.logs]
    }
    
    if (data.status === 'completed') {
      loading.value = false
      // 刷新小说列表
      loadNovelList()
    } else if (data.status === 'failed') {
      loading.value = false
    } else {
      setTimeout(pollStatus, 500)
    }
    
  } catch (error) {
    console.error('[轮询错误]', error)
    loading.value = false
  }
}

const loadNovelList = async () => {
  try {
    const response = await axios.get('/api/v1/novel/list')
    novelList.value = response.data.novels
  } catch (error) {
    console.error('加载小说列表失败:', error)
  }
}

// 页面加载时获取小说列表
loadNovelList()
</script>

<template>
  <div class="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 p-6">
    <div class="max-w-7xl mx-auto">
      <!-- 顶部标题栏 -->
      <div class="mb-6">
        <h1 class="text-3xl font-bold bg-gradient-to-r from-blue-600 to-cyan-600 bg-clip-text text-transparent">
          小说爬虫工具
        </h1>
        <p class="text-sm text-gray-600 mt-1">输入小说名称，一键抓取 100 章内容</p>
      </div>

      <!-- 统计看板 -->
      <div class="bg-gradient-to-r from-blue-500 via-cyan-500 to-teal-500 rounded-2xl shadow-lg p-6 mb-6">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-white text-base font-semibold">
            📊 统计信息
          </h2>
        </div>
        <div class="grid grid-cols-2 md:grid-cols-3 gap-3">
          <div class="bg-white/10 backdrop-blur-sm rounded-lg p-3 border border-white/20">
            <div class="text-xs text-white/60 mb-1">已爬取小说</div>
            <div class="text-2xl font-bold text-white">{{ novelList.length }}</div>
            <div class="text-xs text-white/50 mt-0.5">部</div>
          </div>
          <div class="bg-white/10 backdrop-blur-sm rounded-lg p-3 border border-white/20">
            <div class="text-xs text-white/60 mb-1">总章节数</div>
            <div class="text-2xl font-bold text-white">
              {{ novelList.reduce((sum, n) => sum + n.crawled_chapters, 0) }}
            </div>
            <div class="text-xs text-white/50 mt-0.5">章</div>
          </div>
          <div class="bg-white/10 backdrop-blur-sm rounded-lg p-3 border border-white/20">
            <div class="text-xs text-white/60 mb-1">平均章节</div>
            <div class="text-2xl font-bold text-white">
              {{ novelList.length > 0 ? Math.round(novelList.reduce((sum, n) => sum + n.crawled_chapters, 0) / novelList.length) : 0 }}
            </div>
            <div class="text-xs text-white/50 mt-0.5">章/部</div>
          </div>
        </div>
      </div>

      <!-- 主体两栏布局 -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <!-- 左侧：输入 + 列表 (2/3) -->
        <div class="lg:col-span-2 space-y-6">
          <!-- 输入区 -->
          <div class="bg-white rounded-xl shadow-md p-6">
            <h2 class="text-lg font-semibold text-gray-900 mb-3">
              📝 输入小说名称
            </h2>
            <input
              v-model="novelName"
              type="text"
              class="w-full px-4 py-3 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition text-sm"
              placeholder="例如：斗破苍穹、全职高手..."
            />
            <div class="mt-4 flex justify-end">
              <button
                @click="startCrawl"
                :disabled="loading || !novelName"
                class="px-6 py-2.5 bg-gradient-to-r from-blue-600 to-cyan-600 text-white rounded-lg font-medium hover:shadow-lg transform hover:scale-105 transition disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
              >
                <span v-if="loading">⏳ 爬取中...</span>
                <span v-else>🚀 开始爬取</span>
              </button>
            </div>
          </div>

          <!-- 小说列表 -->
          <div v-if="novelList.length > 0" class="bg-white rounded-xl shadow-md p-6">
            <div class="flex items-center justify-between mb-4">
              <h2 class="text-lg font-semibold text-gray-900">
                📚 已爬取小说
              </h2>
            </div>
            <div class="space-y-2 max-h-96 overflow-y-auto">
              <div 
                v-for="novel in novelList" 
                :key="novel.novel_id"
                class="border border-gray-100 rounded-lg p-4 hover:border-blue-200 hover:bg-blue-50/50 transition"
              >
                <div class="flex items-start justify-between gap-3">
                  <div class="flex-1">
                    <h3 class="text-base font-semibold text-gray-900">{{ novel.title }}</h3>
                    <p class="text-sm text-gray-600 mt-1">作者: {{ novel.author }}</p>
                  </div>
                  <span class="px-3 py-1 bg-green-100 text-green-700 rounded text-xs font-medium whitespace-nowrap">
                    已爬取
                  </span>
                </div>
                <div class="flex items-center gap-4 mt-3 text-xs text-gray-500">
                  <span>📖 {{ novel.crawled_chapters }} / {{ novel.total_chapters }} 章</span>
                  <span>{{ new Date(novel.created_at).toLocaleDateString('zh-CN') }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 右侧：实时日志 (1/3) -->
        <div class="space-y-6">
          <!-- 实时日志 -->
          <div v-if="taskId" class="bg-white rounded-xl shadow-md p-6 sticky top-6">
            <div class="flex items-center justify-between mb-4">
              <h2 class="text-lg font-semibold text-gray-900">
                🔄 实时进度
              </h2>
              <span class="text-xs text-gray-500 font-mono">{{ logs.length }} 条日志</span>
            </div>
            <div class="bg-gray-900 rounded-lg p-3 h-96 overflow-y-auto" ref="logsContainer">
              <div v-for="(log, index) in logs" :key="index" class="mb-2">
                <div class="text-gray-300 font-mono text-sm">
                  <span class="text-gray-500">{{ new Date(log.timestamp).toLocaleTimeString('zh-CN') }}</span>
                  <span class="ml-2">{{ log.message }}</span>
                </div>
              </div>
              
              <div v-if="logs.length === 0" class="text-gray-500 text-center py-12">
                <div class="text-5xl mb-3 opacity-50">⏱️</div>
                <p>等待任务开始...</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
