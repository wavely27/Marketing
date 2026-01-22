<script setup lang="ts">
import { ref } from 'vue'
import axios from 'axios'

const novelText = ref('')
const loading = ref(false)
const taskId = ref('')
const status = ref('')
const resultVideo = ref('')
const logs = ref<string[]>([])

const addLog = (msg: string) => {
  logs.value.push(`[${new Date().toLocaleTimeString()}] ${msg}`)
}

const startGeneration = async () => {
  if (!novelText.value) return
  
  loading.value = true
  logs.value = []
  status.value = 'starting'
  addLog('开始生成任务...')
  
  try {
    const response = await axios.post('/api/v1/workflow/start', {
      novel_text: novelText.value
    })
    
    taskId.value = response.data.task_id
    addLog(`任务已提交: ${taskId.value}`)
    
    // 开始轮询状态
    pollStatus()
    
  } catch (error) {
    addLog(`Error: ${error}`)
    loading.value = false
  }
}

const pollStatus = async () => {
  if (!taskId.value) return
  
  try {
    const response = await axios.get(`/api/v1/workflow/status/${taskId.value}`)
    const data = response.data
    
    status.value = data.status
    
    if (data.step) {
      addLog(`当前步骤: ${data.step}`)
    }
    
    if (data.status === 'completed') {
      loading.value = false
      resultVideo.value = data.result_video
      addLog('✅ 生成完成！')
    } else if (data.status === 'failed') {
      loading.value = false
      addLog(`❌ 生成失败: ${data.error}`)
    } else {
      // 继续轮询
      setTimeout(pollStatus, 2000)
    }
    
  } catch (error) {
    addLog(`Poll Error: ${error}`)
    loading.value = false
  }
}
</script>

<template>
  <div class="space-y-6">
    <div class="bg-white shadow px-4 py-5 sm:rounded-lg sm:p-6">
      <div class="md:grid md:grid-cols-3 md:gap-6">
        <div class="md:col-span-1">
          <h3 class="text-lg font-medium leading-6 text-gray-900">输入小说文本</h3>
          <p class="mt-1 text-sm text-gray-500">
            粘贴一段精彩的小说片段，AI 将自动分析剧情、生成分镜、配音并合成视频。
          </p>
        </div>
        <div class="mt-5 md:mt-0 md:col-span-2">
          <div class="grid grid-cols-6 gap-6">
            <div class="col-span-6">
              <label for="novel-text" class="block text-sm font-medium text-gray-700">小说片段</label>
              <div class="mt-1">
                <textarea
                  id="novel-text"
                  rows="8"
                  class="shadow-sm focus:ring-indigo-500 focus:border-indigo-500 mt-1 block w-full sm:text-sm border border-gray-300 rounded-md p-2"
                  placeholder="例如：'废物！'围观的弟子们肆无忌惮地嘲笑着..."
                  v-model="novelText"
                ></textarea>
              </div>
            </div>
          </div>
          <div class="mt-4 text-right">
            <button
              @click="startGeneration"
              :disabled="loading || !novelText"
              class="inline-flex justify-center py-2 px-4 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50"
            >
              {{ loading ? '生成中...' : '开始生成' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 状态日志 -->
    <div v-if="taskId" class="bg-white shadow px-4 py-5 sm:rounded-lg sm:p-6">
      <h3 class="text-lg font-medium leading-6 text-gray-900 mb-4">生成进度</h3>
      <div class="bg-gray-50 p-4 rounded-md h-64 overflow-y-auto font-mono text-sm">
        <div v-for="(log, index) in logs" :key="index" class="text-gray-700">
          {{ log }}
        </div>
      </div>
    </div>

    <!-- 结果预览 -->
    <div v-if="resultVideo" class="bg-white shadow px-4 py-5 sm:rounded-lg sm:p-6">
      <h3 class="text-lg font-medium leading-6 text-gray-900 mb-4">生成结果</h3>
      <div class="aspect-w-9 aspect-h-16 max-w-sm mx-auto bg-black rounded-lg overflow-hidden">
        <video controls class="w-full h-full object-cover">
          <source :src="resultVideo" type="video/mp4">
          您的浏览器不支持 Video 标签。
        </video>
      </div>
      <div class="mt-4 text-center">
        <a 
          :href="resultVideo" 
          download="video.mp4"
          class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-green-600 hover:bg-green-700"
        >
          下载视频
        </a>
      </div>
    </div>
  </div>
</template>
