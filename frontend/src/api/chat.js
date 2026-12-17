import request from '@/utils/request'

export function chatAsk(data) {
  return request({
    url: '/api/chat/ask',
    method: 'post',
    data,
    timeout: 180000 // 图片识别 + AI 分析耗时较长（视觉模型约 45s+），单独放宽到 180s
  })
}

// 上传图片，返回 { url, disk_name } 等
export function uploadImage(file) {
  const formData = new FormData()
  formData.append('file', file)
  return request({
    url: '/api/files/upload',
    method: 'post',
    data: formData,
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000 // 上传大图给足 60s
  })
}

export function getChatHistory() {
  return request({
    url: '/api/chat/history',
    method: 'get'
  })
}

export function clearChatHistory() {
  return request({
    url: '/api/chat/history',
    method: 'delete'
  })
}

export function getSummary() {
  return request({
    url: '/api/chat/summary',
    method: 'get'
  })
}

export function updateSummary(content) {
  return request({
    url: '/api/chat/summary',
    method: 'put',
    data: { content }
  })
}

export function getFacts() {
  return request({
    url: '/api/chat/facts',
    method: 'get'
  })
}

export function updateFacts(content) {
  return request({
    url: '/api/chat/facts',
    method: 'put',
    data: { content }
  })
}

export function chatStream(data, onMessage) {
  return fetch('/api/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: 'Bearer ' + localStorage.getItem('token')
    },
    body: JSON.stringify(data)
  }).then((response) => {
    const reader = response.body.getReader()
    const decoder = new TextDecoder()

    function read() {
      reader.read().then(({ done, value }) => {
        if (done) return
        const text = decoder.decode(value)
        const lines = text.split('\n\n')
        lines.forEach((line) => {
          if (line.startsWith('data: ')) {
            try {
              const payload = JSON.parse(line.slice(6))
              onMessage(payload)
            } catch (e) {
              // 忽略解析错误
            }
          }
        })
        read()
      })
    }
    read()
  })
}
