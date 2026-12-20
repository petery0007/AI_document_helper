<template>
  <div class="sidebar-wrap">
    <!-- 顶部操作区 -->
    <div class="sidebar-header">
      <el-button type="primary" @click="handleNewChat" style="width: 100%">
        <el-icon><Plus /></el-icon>
        新建对话
      </el-button>
    </div>

    <!-- 会话列表 -->
    <div class="section">
      <div class="section-title">会话历史</div>
      <el-scrollbar height="300px">
        <div
            v-for="item in conversationList"
            :key="item.conversation_id"
            class="conversation-item"
            :class="{ active: currentConvId === item.conversation_id }"
            @click="selectConversation(item.conversation_id)"
        >
          <span class="conv-title">{{ item.title }}</span>
          <!-- 重命名按钮 -->
          <el-icon class="action-icon edit-icon" title="重命名" @click.stop="showRenameDialog(item.conversation_id)">
            <Edit />
          </el-icon>
          <el-icon class="delete-btn" @click.stop="deleteConversation(item.conversation_id)">
            <Delete style="pointer-events: none"/>
          </el-icon>
        </div>
      </el-scrollbar>
    </div>

    <el-divider />

    <!-- 文档管理区 -->
    <div class="section">
      <div class="section-title">
        文档管理
        <el-upload
            :show-file-list="false"
            :before-upload="handleUpload"
            accept=".pdf,.docx,.txt"
            style="float: right"
        >
          <el-icon class="upload-btn"><Upload /></el-icon>
        </el-upload>
      </div>
      <el-scrollbar max-height="300px">
        <div
            v-for="doc in documentList"
            :key="doc.doc_id"
            class="doc-item"
            :class="{ active: currentDocId === doc.doc_id }"
            @click="selectDoc(doc.doc_id, doc.filename)"
        >
          <el-icon><Document /></el-icon>
          <span class="doc-name">{{ doc.filename }}</span>
          <el-tag size="mini" :type="doc.status === 'completed' ? 'success' : 'warning'">
            {{ doc.status === 'completed' ? '完成' : '处理中' }}
          </el-tag>
          <!-- 新增：删除按钮 -->
          <el-icon
              class="delete-btn"
              title="删除文档"
              @click.stop="handleDeleteDoc(doc)"
          >
            <Delete />
          </el-icon>
        </div>
      </el-scrollbar>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { conversationApi, documentApi } from '../api'
import { Edit, Delete } from '@element-plus/icons-vue'

const emit = defineEmits(['select-conversation', 'select-doc', 'update:title', 'refreshList'])

const conversationList = ref([])
const documentList = ref([])
const currentConvId = ref('')
const currentDocId = ref(null)
const currentDocName = ref('')
const title = ref('')

// 加载会话列表
const loadConversations = async () => {
  const res = await conversationApi.getList()
  conversationList.value = res
}

// 加载文档列表
const loadDocuments = async () => {
  const res = await documentApi.getList()
  documentList.value = res
}

// 新建会话
const handleNewChat = async () => {
  const res = await conversationApi.create(currentDocId.value)
  currentConvId.value = res.conversation_id
  emit('select-conversation', res.conversation_id)
  loadConversations()
}

// 选择会话
const selectConversation = (id) => {
  currentConvId.value = id
  emit('select-conversation', id)
}

// 新增：局部更新指定会话的标题
const updateConvTitle = (convId, newTitle) => {
  const target = conversationList.value.find(item => item.conversation_id === convId)
  if (target) {
    target.title = newTitle
  }
}

// 重命名会话名称
const showRenameDialog = async (id) => {
  try {
    const { value } = await ElMessageBox.prompt('请输入新的会话名称', '重命名会话', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      inputValue: title.value,
      inputValidator: (val) => {
        if (!val?.trim()) return '名称不能为空'
        if (val.length > 50) return '名称不能超过50字'
        return true
      }
    })

    await conversationApi.updateTitle(id, value.trim())
    emit('update:title', value.trim())
    emit('refreshList')
    ElMessage.success('修改成功')
    loadConversations()
  } catch (err) {
    // 取消操作不提示
    if (err !== 'cancel') {
      ElMessage.error('修改失败，请重试')
    }
  }
}

// 删除会话
const deleteConversation = async (id) => {
  try {
    await ElMessageBox.confirm('确定删除该会话？', '提示')
    await conversationApi.delete(id)
    ElMessage.success('删除成功')
    loadConversations()
    if (currentConvId.value === id) {
      currentConvId.value = ''
      emit('select-conversation', '')
    }
  } catch (err) {
    console.error("删除按钮出错了！")
  }
}

// 上传文档
const handleUpload = async (file) => {
  await documentApi.upload(file)
  ElMessage.success('上传成功，正在处理')
  setTimeout(loadDocuments, 2000) // 2秒后刷新列表
  return false // 阻止自动上传
}

// 选择文档
const selectDoc = (id, filename) => {
  currentDocId.value = currentDocId.value === id ? null : id
  currentDocName.value = currentDocName.value === filename ? null : filename
  emit('select-doc', currentDocId.value, currentDocName.value)
}

// 删除文档
const handleDeleteDoc = async (doc) => {
  try {
    // 二次确认，防止误删
    await ElMessageBox.confirm(
      `确定要删除文档「${doc.filename}」吗？删除后不可恢复。`,
      '删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    // 调用后端删除接口（doc.doc_id 为文档唯一标识，和后端接口对齐）
    await documentApi.delete(doc.doc_id)

    // 删除成功：从列表中移除该项
    loadDocuments()
    if (currentDocId.value === doc.doc_id) {
      currentDocId.value = ''
      emit('select-doc', '')
    }

    ElMessage.success('文档删除成功')
  } catch (error) {
    // 取消删除或接口报错时的处理
    if (error !== 'cancel') {
      ElMessage.error('文档删除失败，请稍后重试')
      console.error('删除文档失败：', error)
    }
  }
}

onMounted(() => {
  loadConversations()
  loadDocuments()
})

// 新增：暴露方法给父组件调用
defineExpose({
  updateConvTitle,
  loadConversations
})
</script>

<style scoped>
.sidebar-wrap {
  padding: 16px;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.sidebar-header {
  margin-bottom: 16px;
}

.section-title {
  font-size: 14px;
  color: #606266;
  margin-bottom: 8px;
  font-weight: 500;
}

.conversation-item, .doc-item {
  padding: 8px 10px;
  border-radius: 6px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
  font-size: 14px;
}

.conversation-item:hover, .doc-item:hover {
  background-color: #e9ecef;
}

.conversation-item.active, .doc-item.active {
  background-color: #dce7ff;
  color: #409eff;
}

.action-icon {
  color: #909399;
  cursor: pointer;
  flex-shrink: 0;
}

.edit-icon:hover {
  color: #409eff;
}

.conv-title, .doc-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.delete-btn, .upload-btn {
  opacity: 0.6;
  cursor: pointer;
}

.delete-btn:hover, .upload-btn:hover {
  opacity: 1;
  color: #f56c6c;
}
</style>
