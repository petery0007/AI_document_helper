<template>
  <div class="chat-panel">
    <!-- 顶部工具栏 -->
    <div class="chat-header">
      <div class="header-left">
        <el-switch
            v-model="isStream"
            active-text="流式输出"
            inactive-text="非流式输出"
            style="margin-right: 20px"
        />
        <span v-if="props.docId" class="doc-tip">
          当前仅问答：{{ props.docName }}
        </span>
      </div>
    </div>

    <!-- 消息列表 -->
    <el-scrollbar ref="msgScrollRef" class="message-list">
      <div class="messages">
        <div
            v-for="(msg, index) in messageList"
            :key="index"
            class="message-item"
            :class="msg.role"
        >
          <div class="avatar">
            <el-icon v-if="msg.role === 'user'"><User /></el-icon>
            <el-icon v-else><Robot /></el-icon>
          </div>
          <div class="msg-content">
            <div class="msg-bubble" :key="msg.renderKey" v-html="renderMarkdown(msg.content)"></div>

            <!-- 引用来源 -->
            <div v-if="msg.references && msg.references.length" class="references">
              <el-collapse>
                <el-collapse-item title="引用来源" name="1">
                  <div v-for="(ref, i) in msg.references" :key="i" class="ref-item">
                    [{{ i+1 }}] {{ ref }}
                  </div>
                </el-collapse-item>
              </el-collapse>
            </div>
          </div>
        </div>

        <!-- 加载中提示 -->
        <div v-if="loading" class="message-item assistant">
          <div class="avatar"><el-icon><Robot /></el-icon></div>
          <div class="msg-content">
            <div class="msg-bubble">正在生成回答...</div>
          </div>
        </div>
      </div>
    </el-scrollbar>

    <!-- 底部输入区 -->
    <div class="input-area">
      <el-input
          v-model="inputText"
          type="textarea"
          :rows="2"
          placeholder="请输入问题，按 Enter 发送，Shift+Enter 换行"
          @keydown.enter.exact="handleSend"
          :disabled="loading"
      />
      <el-button
          type="primary"
          @click="handleSend"
          :disabled="loading || !inputText.trim()"
          style="margin-top: 8px; float: right"
      >
        发送
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import { chatApi, conversationApi } from '../api'

const props = defineProps({
  conversationId: String,
  docId: String,
  docName: String
})

// 新增：定义事件，向父组件抛出标题更新
const emit = defineEmits(['update-conv-title'])

// marked基础配置，兼容换行、GFM
marked.setOptions({
  gfm: true,
  breaks: true,
  mangle: false,    // 关闭旧版转义，避免异常渲染
  headerIds: false  // 关闭标题自动生成 id，消除控制台警告
})

const messageList = ref([])
const inputText = ref('')
const loading = ref(false)
const isStream = ref(true)
const msgScrollRef = ref(null)

// 渲染markdown函数，替换原来markdown-it的render
const renderMarkdown = (text) => {
  return marked.parse(text || '')
}

// 滚动到底部
const scrollToBottom = () => {
  nextTick(() => {
    if (msgScrollRef.value) {
      msgScrollRef.value.scrollTo({ top: 999999, behavior: 'smooth' })
    }
  })
}

// 监听会话切换，加载历史消息
watch(() => props.conversationId, async (newId) => {
  if (!newId) {
    messageList.value = []
    return
  }
  const res = await conversationApi.getMessages(newId)
  messageList.value = res.map(item => ({
    role: item.role,
    content: item.content,
    references: item.references ?? []
  }))
  scrollToBottom()
})

// 发送消息
const handleSend = async () => {
  const question = inputText.value.trim()
  if (!question || loading.value) return

  // 没有会话先新建
  if (!props.conversationId) {
    ElMessage.warning('请先新建一个对话')
    return
  }

  // 添加用户消息
  messageList.value.push({
    role: 'user',
    content: question,
    references: []
  })
  inputText.value = ''
  loading.value = true
  scrollToBottom()

  if (isStream.value) {
    // 流式输出
    await streamChat(question)
  } else {
    // 非流式输出
    await normalChat(question)
  }

  loading.value = false
  scrollToBottom()
}

// 非流式问答
const normalChat = async (question) => {
  try {
    const res = await chatApi.chat({
      question,
      conversation_id: props.conversationId,
      doc_id: props.docId
    })
    messageList.value.push({
      role: 'assistant',
      content: res.answer,
      references: res.references || []
    })
    // 新增：返回了新标题就通知父组件更新
    if (res.conversation_title) {
      emit('update-conv-title', props.conversationId, res.conversation_title)
    }
  } catch (e) {
    messageList.value.push({
      role: 'assistant',
      content: '回答生成失败，请重试',
      references: []
    })
  }
}

// 流式问答
const streamChat = (question) => {
  return new Promise((resolve) => {
    // 添加空的助手消息
    const assistantMsg = {
      role: 'assistant',
      content: '',
      references: [],
      renderKey: 0
    }
    messageList.value.push(assistantMsg)
    const msgIndex = messageList.value.length - 1

    const es = chatApi.streamChat({
      question,
      conversation_id: props.conversationId,
      doc_id: props.docId
    })

    es.onmessage = (event) => {
      const data = event.data
      if (data === '[DONE]') {
        es.close()
        messageList.value[msgIndex].renderKey++ 
        resolve()
        return
      }
      // 重点：判断是不是引用事件
      try {
        const parsed = JSON.parse(data)
        if (parsed.type === 'references') {
          // 是引用事件，存入references，不追加到内容
          messageList.value[msgIndex].references = parsed.items
          return
        }
        // 新增：处理标题更新事件
        if (parsed.type === 'title_update') {
          emit('update-conv-title', props.conversationId, parsed.title)
          return
        }
        // 文本事件（统一 JSON 协议）
        if (parsed.type === 'text') {
          messageList.value[msgIndex].content += parsed.content
          scrollToBottom()
          return
        }
      } catch (e) {
        // 不是合法json，就是普通文字片段，直接追加
        messageList.value[msgIndex].content += data
        scrollToBottom()
      }
    }

    es.onerror = () => {
      es.close()
      messageList.value[msgIndex].content += '\n\n流式连接中断'
      resolve()
    }
  })
}
</script>


<style scoped>
.chat-panel {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.chat-header {
  padding: 12px 20px;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.doc-tip {
  font-size: 13px;
  color: #67c23a;
}

.message-list {
  flex: 1;
  padding: 20px;
  background-color: #fafafa;
}

.messages {
  max-width: 900px;
  margin: 0 auto;
}

.message-item {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.message-item.user {
  flex-direction: row-reverse;
}

.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background-color: #409eff;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.message-item.user .avatar {
  background-color: #67c23a;
}

.msg-content {
  max-width: 75%;
}

.msg-bubble {
  padding: 12px 16px;
  border-radius: 12px;
  background-color: white;
  box-shadow: 0 1px 2px rgba(0,0,0,0.05);
  line-height: 1.6;
}

.message-item.user .msg-bubble {
  background-color: #dce7ff;
}

.msg-bubble :deep(p) {
  margin: 0 0 8px;
}
.msg-bubble :deep(p:last-child) {
  margin-bottom: 0;
}

.references {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

.ref-item {
  margin-bottom: 4px;
  line-height: 1.4;
}

.input-area {
  padding: 16px 20px;
  border-top: 1px solid #e4e7ed;
  background-color: white;
}
</style>
