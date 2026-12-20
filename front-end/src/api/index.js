import request from '../utils/request'

// ========== 文档管理接口 ==========
export const documentApi = {
    // 上传文档
    upload(file) {
        const formData = new FormData()
        formData.append('file', file)
        return request.post('/document/upload', formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
        })
    },
    // 获取文档列表
    getList() {
        return request.get('/document/list')
    },
    // 删除文档
    delete(docId) {
        return request.delete(`/document/${docId}`)
    }
}

// ========== 会话管理接口 ==========
export const conversationApi = {
    // 新建会话
    create(docId = null) {
        return request.post('/conversation/create', { doc_id: docId })
    },
    // 更新名称
    updateTitle(conversationId, newTitle) {
        return request.patch(`/conversation/${conversationId}/title`, { title: newTitle })
    },
    // 获取会话列表
    getList() {
        return request.get('/conversation/list')
    },
    // 获取会话消息
    getMessages(conversationId) {
        return request.get(`/conversation/${conversationId}/messages`)
    },
    // 删除会话
    delete(conversationId) {
        return request.delete(`/conversation/${conversationId}`)
    }
}

// ========== 问答接口 ==========
export const chatApi = {
    // 非流式问答
    chat(params) {
        return request.post('/chat', params)
    },
    // 流式问答（返回EventSource）
    streamChat(params) {
        const query = new URLSearchParams(params).toString()
        return new EventSource(`/api/chat/stream?${query}`)
    }
}
