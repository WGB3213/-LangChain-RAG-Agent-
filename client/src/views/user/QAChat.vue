<template>
  <div class="qa-chat">
    <!-- 知识库选择 -->
    <div class="kb-selector">
      <span style="font-size:14px;font-weight:600;color:#303133;margin-right:12px">当前知识库：</span>
      <el-select v-model="currentKbId" placeholder="选择知识库（选填，不限定时搜索全部）" clearable style="width:320px" @change="onKbChange">
        <el-option v-for="kb in kbList" :key="kb.id" :label="kb.name" :value="kb.id" />
      </el-select>
    </div>

    <!-- 聊天区域 -->
    <div class="chat-container" ref="chatContainerRef">
      <div v-if="messages.length === 0" class="empty-chat">
        <el-icon :size="48" color="#dcdfe6"><ChatDotSquare /></el-icon>
        <p>请输入您的问题，AI将基于知识库内容为您解答</p>
      </div>

      <div v-for="(msg, idx) in messages" :key="idx" :class="['message', msg.role]">
        <div class="message-avatar">
          <el-avatar :size="36" :icon="msg.role === 'user' ? 'User' : 'Monitor'"
            :style="msg.role === 'user' ? 'background:#409eff' : 'background:#67c23a'" />
        </div>
        <div class="message-content">
          <div class="message-bubble" v-html="renderMarkdown(msg.content)"></div>
          <div v-if="msg.sources && msg.sources.length > 0" class="message-sources">
            <el-tag size="small" type="info" v-for="(src, i) in msg.sources" :key="i">
              来源: {{ src.metadata?.title || src.title }}
            </el-tag>
          </div>
          <div v-if="msg.role === 'assistant' && msg.id" class="message-actions">
            <el-button text size="small" :type="msg.feedback === 1 ? 'primary' : 'info'"
              @click="submitFeedback(msg.id, 1)">
              <el-icon><CircleCheck /></el-icon> 有用
            </el-button>
            <el-button text size="small" :type="msg.feedback === 0 ? 'danger' : 'info'"
              @click="submitFeedback(msg.id, 0)">
              <el-icon><CloseBold /></el-icon> 无用
            </el-button>
          </div>
        </div>
      </div>

      <div v-if="loading" class="message assistant">
        <div class="message-avatar">
          <el-avatar :size="36" icon="Monitor" style="background:#67c23a" />
        </div>
        <div class="message-content">
          <div class="message-bubble thinking">
            <span class="dot"></span><span class="dot"></span><span class="dot"></span>
          </div>
        </div>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="input-area">
      <el-input
        v-model="question"
        type="textarea"
        :rows="2"
        placeholder="请输入您的问题..."
        :disabled="loading"
        @keydown.enter.prevent="handleSend"
      />
      <el-button type="primary" :loading="loading" :disabled="!question.trim()" @click="handleSend" class="send-btn">
        <el-icon><Promotion /></el-icon> 发送
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ChatDotSquare, Promotion, CircleCheck, CloseBold } from '@element-plus/icons-vue'
import api from '../../api/index.js'

const route = useRoute()
const question = ref('')
const messages = ref([])
const loading = ref(false)
const currentKbId = ref(null)
const kbList = ref([])
const chatContainerRef = ref(null)

// 从路由参数获取知识库ID
watch(() => route.params.kbId, (val) => {
  if (val) currentKbId.value = parseInt(val)
}, { immediate: true })

onMounted(async () => {
  try {
    const res = await api.get('/knowledge/all')
    kbList.value = res.data
  } catch {}
  loadHistory()
})

// 滚动到底部
const scrollToBottom = async () => {
  await nextTick()
  if (chatContainerRef.value) {
    chatContainerRef.value.scrollTop = chatContainerRef.value.scrollHeight
  }
}

watch(messages, scrollToBottom, { deep: true })

const onKbChange = () => {
  messages.value = []
  loadHistory()
}

const loadHistory = async () => {
  try {
    const res = await api.get('/qa/history', { params: { per_page: 30 } })
    messages.value = res.data.items.map((r) => ({
      role: 'user',
      content: r.question,
      id: null,
    })).concat(
      res.data.items.map((r) => ({
        role: 'assistant',
        content: r.answer,
        id: r.id,
        sources: r.sources ? JSON.parse(r.sources) : [],
        feedback: r.feedback,
      }))
    )
    scrollToBottom()
  } catch {}
}

// 发送问题
const handleSend = async () => {
  const q = question.value.trim()
  if (!q || loading.value) return

  messages.value.push({ role: 'user', content: q, id: null })
  question.value = ''
  loading.value = true

  try {
    const res = await api.post('/qa/ask', {
      question: q,
      kb_id: currentKbId.value || null,
    })
    messages.value.push({
      role: 'assistant',
      content: res.data.answer,
      id: res.data.id,
      sources: res.data.sources || [],
      feedback: null,
    })
  } catch {
    messages.value.push({
      role: 'assistant',
      content: '抱歉，回答生成失败，请稍后重试。',
      id: null,
      sources: [],
    })
  } finally {
    loading.value = false
  }
}

// 提交反馈
const submitFeedback = async (recordId, feedback) => {
  try {
    await api.put(`/qa/${recordId}/feedback`, { feedback })
    ElMessage.success('感谢您的反馈！')
    // 更新本地状态
    const msg = messages.value.find((m) => m.id === recordId)
    if (msg) msg.feedback = feedback
  } catch {}
}

// 简易 Markdown 渲染
const renderMarkdown = (text) => {
  if (!text) return ''
  let html = text
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/^### (.+)$/gm, '<h4>$1</h4>')
    .replace(/^## (.+)$/gm, '<h3>$1</h3>')
    .replace(/^# (.+)$/gm, '<h2>$1</h2>')
    .replace(/^- (.+)$/gm, '<li>$1</li>')
    .replace(/\n/g, '<br>')
  return html
}
</script>

<style scoped>
.qa-chat {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 140px);
  max-width: 900px;
  margin: 0 auto;
}

.kb-selector {
  margin-bottom: 12px;
  display: flex;
  align-items: center;
}

.chat-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-bottom: 12px;
}

.empty-chat {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #909399;
  gap: 12px;
}

.empty-chat p {
  margin: 0;
  font-size: 14px;
}

.message {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.message.user {
  flex-direction: row-reverse;
}

.message-avatar {
  flex-shrink: 0;
}

.message-content {
  max-width: 75%;
}

.message.user .message-content {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}

.message-bubble {
  padding: 12px 16px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.6;
  word-break: break-word;
}

.message.assistant .message-bubble {
  background: #fff;
  border: 1px solid #e4e7ed;
  color: #303133;
}

.message.user .message-bubble {
  background: #409eff;
  color: #fff;
}

.message-bubble :deep(pre) {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 12px;
  overflow-x: auto;
  font-size: 13px;
}

.message-bubble :deep(code) {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 13px;
}

.message-bubble :deep(li) {
  margin-left: 16px;
}

.message-sources {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.message-actions {
  margin-top: 6px;
  display: flex;
  gap: 4px;
}

.thinking {
  display: flex;
  gap: 4px;
  align-items: center;
  min-width: 60px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #909399;
  animation: bounce 1.4s infinite ease-in-out;
}

.dot:nth-child(2) { animation-delay: 0.2s; }
.dot:nth-child(3) { animation-delay: 0.4s; }

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
  40% { transform: scale(1); opacity: 1; }
}

.input-area {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}

.input-area .el-textarea {
  flex: 1;
}

.send-btn {
  height: 56px;
}
</style>
