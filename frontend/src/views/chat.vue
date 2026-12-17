<template>
  <div class="chat-page">
    <!-- 标题 -->
    <div class="chat-header">
      <span class="chat-title">AI 校园助手</span>
      <div class="header-actions">
        <el-button link type="primary" size="small" @click="openMemory">记忆</el-button>
        <el-button link type="danger" size="small" @click="clearHistory">清空对话</el-button>
      </div>
    </div>

    <!-- 对话区域：吃满中间剩余空间，内部滚动 -->
    <div ref="chatBox" class="chat-scroll">
      <div
        v-for="(msg, idx) in messages"
        :key="idx"
        class="msg-row"
        :class="msg.role === 'user' ? 'is-user' : 'is-assistant'"
      >
        <div v-if="msg.role === 'user'" class="bubble-user">
          <img v-if="msg.image" :src="msg.image" class="msg-image" alt="上传的图片" />
          <span v-if="msg.content">{{ msg.content }}</span>
        </div>

        <div v-else>
          <div class="bubble-assistant">
            <div v-if="msg.streaming" class="streaming-text">
              {{ msg.content }}<span class="cursor-blink">|</span>
            </div>
            <div v-else v-html="renderMarkdown(msg.content)"></div>
          </div>
          <div v-if="msg.tools_used && msg.tools_used.length" class="tool-tags">
            <el-tooltip content="为回答此问题调用了以下工具">
              <el-tag
                v-for="tool in msg.tools_used"
                :key="tool"
                size="small"
                type="info"
                class="tool-tag"
              >
                📋 {{ tool }}
              </el-tag>
            </el-tooltip>
          </div>
        </div>
      </div>

      <el-empty v-if="messages.length === 0" description="向 AI 助手提问吧" :image-size="80" />
    </div>

    <!-- 输入区域：始终固定在底部 -->
    <div class="input-bar">
      <el-input
        v-model="input"
        type="textarea"
        :rows="4"
        class="chat-input"
        placeholder="输入问题... (Enter 发送，Shift+Enter 换行)"
        :disabled="streaming"
        @keydown="onKeydown"
      />
      <el-upload
        class="img-upload"
        :show-file-list="false"
        :http-request="doUploadImage"
        :disabled="streaming"
        accept="image/*"
      >
        <el-button :disabled="streaming" :loading="uploading" :icon="Picture">图片</el-button>
      </el-upload>
      <el-button type="primary" :loading="streaming" @click="handleSend">发送</el-button>
    </div>

    <!-- 记忆管理抽屉 -->
    <el-drawer
      v-model="memoryVisible"
      title="AI 记忆管理"
      direction="rtl"
      size="40%"
    >
      <div class="memory-section">
        <div class="memory-section-header">
          <span class="memory-section-title">关键事实（硬信息）</span>
          <el-button link type="primary" size="small" @click="saveFacts" :loading="savingFacts">保存</el-button>
        </div>
        <p class="memory-tip">姓名、目标、过敏、饮食偏好等易被遗忘的硬信息，优先级最高。</p>
        <el-input
          v-model="factsText"
          type="textarea"
          :rows="8"
          placeholder="例如：&#10;- 姓名：张三&#10;- 饮食：忌花生过敏&#10;- 目标：3个月减脂5公斤"
        />
      </div>

      <el-divider />

      <div class="memory-section">
        <div class="memory-section-header">
          <span class="memory-section-title">长期摘要</span>
          <el-button link type="primary" size="small" @click="saveSummary" :loading="savingSummary">保存</el-button>
        </div>
        <p class="memory-tip">历史对话的叙述性总结，可参考但以当前对话为准。</p>
        <el-input
          v-model="summaryText"
          type="textarea"
          :rows="10"
          placeholder="暂无摘要"
        />
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, reactive, nextTick, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Picture } from '@element-plus/icons-vue'
import { marked } from 'marked'
import hljs from 'highlight.js'
import { chatStream, chatAsk, uploadImage, getChatHistory, clearChatHistory, getSummary, updateSummary, getFacts, updateFacts } from '@/api/chat'

// 配置 marked：代码高亮 + 防 XSS（转义原始 HTML）
marked.use({
  breaks: true,
  gfm: true,
  renderer: {
    code({ text, lang }) {
      const language = (lang || '').trim()
      const highlighted = language && hljs.getLanguage(language)
        ? hljs.highlight(text, { language }).value
        : hljs.highlightAuto(text).value
      return '<pre class="md-code"><code class="hljs">' + highlighted + '</code></pre>'
    },
  },
})

const messages = reactive([])
const input = ref('')
const streaming = ref(false)
const chatBox = ref(null)

const uploading = ref(false)
const pendingImage = ref(null) // 待发送的图片 URL（已上传到服务器）

const memoryVisible = ref(false)
const summaryText = ref('')
const factsText = ref('')
const savingSummary = ref(false)
const savingFacts = ref(false)

onMounted(() => {
  loadHistory()
})

async function openMemory() {
  memoryVisible.value = true
  // 并行加载摘要和关键事实
  try {
    const [summaryRes, factsRes] = await Promise.all([getSummary(), getFacts()])
    summaryText.value = ((summaryRes && summaryRes.data) || summaryRes || {}).summary || ''
    factsText.value = ((factsRes && factsRes.data) || factsRes || {}).facts || ''
  } catch (e) {
    ElMessage.error('加载记忆失败')
  }
}

async function saveSummary() {
  savingSummary.value = true
  try {
    await updateSummary(summaryText.value)
    ElMessage.success('摘要已保存')
  } catch (e) {
    ElMessage.error('保存失败')
  } finally {
    savingSummary.value = false
  }
}

async function saveFacts() {
  savingFacts.value = true
  try {
    await updateFacts(factsText.value)
    ElMessage.success('关键事实已保存')
  } catch (e) {
    ElMessage.error('保存失败')
  } finally {
    savingFacts.value = false
  }
}

async function loadHistory() {
  try {
    const res = await getChatHistory()
    const history = ((res && res.data) || res || {}).history || []
    messages.length = 0
    history.forEach((m) => {
      messages.push({ role: m.role, content: m.content })
    })
    scrollToBottom()
  } catch (e) {
    // 加载失败不阻塞聊天
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (chatBox.value) {
      chatBox.value.scrollTop = chatBox.value.scrollHeight
    }
  })
}

function onKeydown(e) {
  // 拼音组词期间不发送
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault()
    handleSend()
  }
}

function handleSend() {
  if (!input.value.trim() || streaming.value) return

  const question = input.value.trim()

  messages.push({ role: 'user', content: question })
  messages.push({ role: 'assistant', content: '', streaming: true, tools_used: [] })
  input.value = ''
  streaming.value = true
  scrollToBottom()

  // 云端记忆：不再传 history，后端自动加载
  chatStream(
    { question },
    (payload) => {
      const lastMsg = messages[messages.length - 1]
      if (!lastMsg) return

      if (payload.type === 'token') {
        lastMsg.content += payload.content
        scrollToBottom()
      } else if (payload.type === 'tool') {
        if (lastMsg.tools_used.indexOf(payload.name) === -1) {
          lastMsg.tools_used.push(payload.name)
        }
      } else if (payload.type === 'done') {
        lastMsg.streaming = false
        lastMsg.content = payload.answer || lastMsg.content
        streaming.value = false
      } else if (payload.type === 'error') {
        lastMsg.streaming = false
        lastMsg.content = '服务暂时不可用，请稍后再试'
        streaming.value = false
        ElMessage.error(payload.message || '服务异常')
      }
    }
  ).catch(() => {
    streaming.value = false
    const lastMsg = messages[messages.length - 1]
    if (lastMsg) {
      lastMsg.streaming = false
      lastMsg.content = '网络异常，请检查连接'
    }
  })
}

function renderMarkdown(text) {
  if (!text) return ''
  // marked 默认不转义原始 HTML，这里手动做一层 HTML 转义防 XSS
  const escaped = text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
  return marked.parse(escaped)
}

function clearHistory() {
  clearChatHistory()
    .then(() => {
      messages.length = 0
      ElMessage.success('对话已清空')
    })
    .catch(() => {
      ElMessage.error('清空失败，请稍后再试')
    })
}

// el-upload 的自定义上传：上传图片到后端，然后作为图片消息发送给 AI 分析
async function doUploadImage(options) {
  const file = options.file
  if (!file) return
  if (streaming.value) return

  uploading.value = true
  try {
    const res = await uploadImage(file)
    const fileData = (res && res.data) || res || {}
    const imageUrl = fileData.url || ('/uploads/' + fileData.disk_name)

    // 把图片显示到聊天区，作为一条用户消息
    messages.push({ role: 'user', content: '帮我看看这顿饭的热量', image: imageUrl })
    scrollToBottom()

    // 用非流式接口让 AI 分析图片
    const question = `帮我分析这张食物照片的热量和营养。图片地址：${imageUrl}`
    streaming.value = true
    messages.push({ role: 'assistant', content: '', streaming: true, tools_used: [] })
    scrollToBottom()

    try {
      const result = await chatAsk({ question })
      const resultData = (result && result.data) || result || {}
      const lastMsg = messages[messages.length - 1]
      if (lastMsg) {
        lastMsg.streaming = false
        lastMsg.content = resultData.answer || '未能识别'
      }
    } catch (e) {
      const lastMsg = messages[messages.length - 1]
      if (lastMsg) {
        lastMsg.streaming = false
        // 区分超时/服务错误 vs 真正的识别失败
        const isTimeout = e && (e.code === 'ECONNABORTED' || /timeout/i.test(e.message || ''))
        lastMsg.content = isTimeout
          ? '识别耗时较长，请稍后重试（服务端仍在处理，也可直接问我一顿饭的营养搭配）'
          : (typeof e === 'string' ? e : '识别失败，请稍后重试或换一张更清晰的照片')
      }
    } finally {
      streaming.value = false
      scrollToBottom()
    }
  } catch (e) {
    ElMessage.error('图片上传失败，请重试')
  } finally {
    uploading.value = false
  }
}
</script>

<style scoped>
/* 根容器：横向铺满，纵向占满内容区 */
.chat-page {
  width: 100%;
  margin: 0;
  box-sizing: border-box;
  padding: 16px;
  height: calc(100vh - 56px); /* 顶部无导航时改成 100vh */
  display: flex;
  flex-direction: column;
  background: #fff;
}

.chat-header {
  flex-shrink: 0;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 16px 12px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}

.memory-section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.memory-section-title {
  font-size: 15px;
  font-weight: 500;
}

.memory-tip {
  font-size: 12px;
  color: #909399;
  margin: 0 0 8px;
}

.chat-title {
  font-size: 20px;
  font-weight: bold;
}

.chat-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 16px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  background: #fff;
}

.msg-row {
  margin-bottom: 16px;
}

.msg-row.is-user {
  text-align: right;
}

.bubble-user {
  display: inline-block;
  background: #409eff;
  color: #fff;
  padding: 10px 16px;
  border-radius: 12px 12px 4px 12px;
  max-width: 85%;
  text-align: left;
}

.bubble-assistant {
  display: inline-block;
  background: #f5f7fa;
  color: #303133;
  padding: 10px 16px;
  border-radius: 12px 12px 12px 4px;
  max-width: 90%;
  text-align: left;
}

.streaming-text {
  white-space: pre-wrap;
}

.tool-tags {
  margin-top: 4px;
  font-size: 12px;
  color: #909399;
}

.tool-tag {
  margin-right: 4px;
}

.input-bar {
  flex-shrink: 0;
  padding-top: 12px;
  display: flex;
  gap: 8px;
  align-items: flex-end;
}

.chat-input {
  flex: 1;
  min-width: 0;
}

.img-upload {
  flex-shrink: 0;
}

.msg-image {
  display: block;
  max-width: 220px;
  max-height: 220px;
  border-radius: 8px;
  margin-bottom: 6px;
  object-fit: cover;
}

.cursor-blink {
  animation: blink 1s infinite;
  font-weight: bold;
}

@keyframes blink {
  0%, 50% { opacity: 1; }
  51%, 100% { opacity: 0; }
}

/* ===== AI 回复 markdown 内容样式（v-html 输出，用 :deep 穿透 scoped） ===== */
.bubble-assistant :deep(h1),
.bubble-assistant :deep(h2),
.bubble-assistant :deep(h3),
.bubble-assistant :deep(h4),
.bubble-assistant :deep(h5),
.bubble-assistant :deep(h6) {
  margin: 12px 0 6px;
  font-weight: 600;
  line-height: 1.4;
}
.bubble-assistant :deep(h1) { font-size: 20px; }
.bubble-assistant :deep(h2) { font-size: 18px; }
.bubble-assistant :deep(h3) { font-size: 16px; }
.bubble-assistant :deep(h4) { font-size: 15px; }
.bubble-assistant :deep(h5) { font-size: 14px; }
.bubble-assistant :deep(h6) { font-size: 13px; }
.bubble-assistant :deep(p) {
  margin: 4px 0;
  line-height: 1.7;
}
.bubble-assistant :deep(ul),
.bubble-assistant :deep(ol) {
  margin: 6px 0;
  padding-left: 22px;
  line-height: 1.7;
}
.bubble-assistant :deep(li) {
  margin: 2px 0;
}
.bubble-assistant :deep(blockquote) {
  margin: 6px 0;
  padding: 6px 12px;
  border-left: 3px solid #dcdfe6;
  background: #f5f7fa;
  color: #606266;
}
.bubble-assistant :deep(a) {
  color: #409eff;
  text-decoration: none;
}
.bubble-assistant :deep(a:hover) {
  text-decoration: underline;
}
.bubble-assistant :deep(code:not(.hljs)) {
  background: #f0f2f5;
  color: #d6336c;
  padding: 1px 5px;
  border-radius: 4px;
  font-size: 13px;
  font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
}
.bubble-assistant :deep(pre.md-code) {
  background: #2b2b2b;
  color: #f8f8f2;
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 8px 0;
  line-height: 1.5;
}
.bubble-assistant :deep(pre.md-code code) {
  background: transparent;
  color: inherit;
  padding: 0;
  font-size: 13px;
  font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
}
.bubble-assistant :deep(hr) {
  border: none;
  border-top: 1px solid #ebeef5;
  margin: 12px 0;
}
.bubble-assistant :deep(table) {
  border-collapse: collapse;
  margin: 8px 0;
  width: 100%;
}
.bubble-assistant :deep(th),
.bubble-assistant :deep(td) {
  border: 1px solid #dcdfe6;
  padding: 6px 12px;
  text-align: left;
}
.bubble-assistant :deep(th) {
  background: #f5f7fa;
  font-weight: bold;
}
.bubble-assistant :deep(img) {
  max-width: 100%;
  border-radius: 4px;
}
</style>