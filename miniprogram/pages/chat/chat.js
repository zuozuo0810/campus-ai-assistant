const app = getApp()
const md = require('../../utils/markdown.js')

Page({
  data: {
    messages: [],
    inputValue: '',
    loading: false,
    scrollTo: 0,
  },

  onLoad(options) {
    if (!app.isLogin()) {
      wx.reLaunch({ url: '/pages/login/login' })
    }
    // 支持从其他页带引导语进来（如「与AI制定目标」）
    if (options && options.prompt) {
      const prompt = decodeURIComponent(options.prompt)
      this.setData({ inputValue: prompt })
      // 延迟一下确保页面就绪后自动发送
      setTimeout(() => this.onSend(), 300)
    }
  },

  onShow() {
    // switchTab 跳转无法带参数，从全局变量读取引导语
    if (app.globalData.pendingPrompt) {
      const prompt = app.globalData.pendingPrompt
      app.globalData.pendingPrompt = ''
      this.setData({ inputValue: prompt })
      setTimeout(() => this.onSend(), 300)
    }
    // 进入页面时从云端加载历史（跨重启记忆）
    this.loadHistory()
  },

  // 从后端加载当前用户的云端对话历史
  async loadHistory() {
    try {
      const data = await app.request('/api/chat/history', 'GET')
      const history = (data && data.history) || []
      const messages = history.map(m => this._toMessage(m))
      this.setData({ messages, scrollTo: messages.length })
    } catch (err) {
      // 加载失败不阻塞聊天，保持空历史
    }
  },

  // 统一消息结构：AI 回复额外带一份 markdown 渲染后的 html
  _toMessage(m) {
    return {
      role: m.role,
      content: m.content,
      html: m.role === 'assistant' ? md.toHtml(m.content) : '',
    }
  },

  onInput(e) {
    this.setData({ inputValue: e.detail.value })
  },

  quickAsk(e) {
    const q = e.currentTarget.dataset.q
    this.setData({ inputValue: q })
    this.onSend()
  },

  async onSend() {
    const question = this.data.inputValue.trim()
    if (!question || this.data.loading) return

    const messages = [...this.data.messages, { role: 'user', content: question }]
    this.setData({ messages, inputValue: '', loading: true, scrollTo: messages.length })

    try {
      // 云端记忆：不再传 history，后端会自动加载该用户历史
      const result = await app.request('/api/chat/ask', 'POST', { question })
      this.setData({
        messages: [...this.data.messages, this._toMessage({ role: 'assistant', content: result.answer })],
        loading: false,
        scrollTo: messages.length + 1,
      })
    } catch (err) {
      this.setData({
        messages: [...this.data.messages, {
          role: 'assistant',
          content: typeof err === 'string' ? err : '抱歉，服务暂时不可用，请稍后再试。'
        }],
        loading: false,
        scrollTo: messages.length + 1,
      })
    }
  },

  // 拍照/选图上传，识别食物分析热量
  onChooseImage() {
    if (this.data.loading) return
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['camera', 'album'],
      sizeType: ['compressed'],
      success: (res) => {
        const filePath = res.tempFiles[0].tempFilePath
        this.analyzeFood(filePath)
      },
      fail: () => {},
    })
  },

  async analyzeFood(filePath) {
    // 先把图片显示到聊天区
    const messages = [...this.data.messages, {
      role: 'user',
      content: '帮我看看这顿饭的热量',
      image: filePath,
    }]
    this.setData({ messages, loading: true, scrollTo: messages.length })

    wx.showLoading({ title: '识别食物中...' })

    try {
      // 1. 上传图片到后端
      const upload = await app.uploadFile(filePath)
      const imageUrl = upload.url || ('/uploads/' + upload.disk_name)

      // 2. 调聊天接口，让 AI 用 analyze_food_image 工具识别并分析热量
      const question = `帮我分析这张食物照片的热量和营养。图片地址：${imageUrl}`

      // 云端记忆：不传 history，后端自动加载
      const result = await app.request('/api/chat/ask', 'POST', { question })
      wx.hideLoading()
      this.setData({
        messages: [...this.data.messages, this._toMessage({ role: 'assistant', content: result.answer })],
        loading: false,
        scrollTo: messages.length + 1,
      })
    } catch (err) {
      wx.hideLoading()
      this.setData({
        messages: [...this.data.messages, {
          role: 'assistant',
          content: typeof err === 'string' ? err : '识别失败，请稍后重试或换一张更清晰的照片。'
        }],
        loading: false,
        scrollTo: messages.length + 1,
      })
    }
  },
})
