<template>
  <el-container class="app-container">
    <el-aside width="280px" class="sidebar">
      <Sidebar
          ref="sidebarRef"
          @select-conversation="handleSelectConv"
          @select-doc="handleSelectDoc"
      />
    </el-aside>
    <el-main class="main-content">
      <ChatPanel
          :conversation-id="currentConvId"
          :doc-id="currentDocId"
          :doc-name="currentDocName"
          @update-conv-title="handleUpdateConvTitle"
      />
    </el-main>
  </el-container>
</template>

<script setup>
import { ref } from 'vue'
import Sidebar from './components/Sidebar.vue'
import ChatPanel from './components/ChatPanel.vue'

const sidebarRef = ref(null)
const currentConvId = ref('')
const currentDocId = ref(null)
const currentDocName = ref('')

const handleSelectConv = (id) => {
  currentConvId.value = id
}

const handleSelectDoc = (id, filename) => {
  currentDocId.value = id
  currentDocName.value = filename
}

const handleUpdateConvTitle = (convId, newTitle) => {
  sidebarRef.value?.updateConvTitle(convId, newTitle)
}
</script>

<style scoped>
/* 样式和之前一致 */
.app-container {
  height: 100vh;
  margin: 0;
  padding: 0;
}
.sidebar {
  background-color: #f5f7fa;
  border-right: 1px solid #e4e7ed;
}
.main-content {
  padding: 0;
  display: flex;
  flex-direction: column;
}
</style>
