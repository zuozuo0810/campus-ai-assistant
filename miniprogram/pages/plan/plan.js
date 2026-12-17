const app = getApp()

Page({
  data: {
    taskDate: '',
    tasks: [],
    generating: false,
    typeText: { study: '📚 学习', fitness: '🏋️ 健身', diet: '🍜 饮食', other: '✨ 其他' },
    aiEnabled: false,
  },

  onLoad(options) {
    if (!app.isLogin()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.setData({ aiEnabled: app.globalData.AI_ENABLED })
    // 默认今天
    const today = this.formatDate(new Date())
    this.setData({ taskDate: today })
    this.loadTasks()

    // 如果从目标页带 prompt 进来，直接触发 AI 生成（仅 AI 开启时）
    if (options && options.prompt && app.globalData.AI_ENABLED) {
      this.generatePlan(decodeURIComponent(options.prompt))
    }
  },

  formatDate(d) {
    const m = String(d.getMonth() + 1).padStart(2, '0')
    const day = String(d.getDate()).padStart(2, '0')
    return `${d.getFullYear()}-${m}-${day}`
  },

  onDateChange(e) {
    this.setData({ taskDate: e.detail.value }, () => this.loadTasks())
  },

  loadTasks() {
    app.request('/api/tasks?task_date=' + this.data.taskDate)
      .then((data) => {
        this.setData({ tasks: data || [] })
      })
      .catch(() => this.setData({ tasks: [] }))
  },

  toggleDone(e) {
    const { id, done } = e.currentTarget.dataset
    const newDone = done === 1 ? 0 : 1
    app.request(`/api/tasks/${id}`, 'PUT', { done: newDone })
      .then(() => {
        this.loadTasks()
        // 完成任务时 AI 伙伴获得经验
        if (newDone === 1) {
          this.refreshExp('AI 伙伴 +10 经验')
        }
      })
      .catch((err) => wx.showToast({ title: '操作失败：' + err, icon: 'none' }))
  },

  deleteTask(e) {
    const { id } = e.currentTarget.dataset
    wx.showModal({
      title: '删除任务',
      content: '确定要删除这个任务吗？',
      confirmColor: '#d9534f',
      success: (res) => {
        if (res.confirm) {
          app.request(`/api/tasks/${id}`, 'DELETE')
            .then(() => {
              wx.showToast({ title: '已删除', icon: 'success' })
              this.loadTasks()
            })
            .catch((err) => wx.showToast({ title: '删除失败：' + err, icon: 'none' }))
        }
      },
    })
  },

  editTask(e) {
    const { id, title } = e.currentTarget.dataset
    wx.showModal({
      title: '编辑任务',
      editable: true,
      placeholderText: '输入新的任务标题',
      content: title,
      success: (res) => {
        if (res.confirm && res.content && res.content.trim()) {
          const newTitle = res.content.trim()
          if (newTitle === title) return
          app.request(`/api/tasks/${id}`, 'PUT', { title: newTitle })
            .then(() => {
              wx.showToast({ title: '已保存', icon: 'success' })
              this.loadTasks()
            })
            .catch((err) => wx.showToast({ title: '保存失败：' + err, icon: 'none' }))
        }
      },
    })
  },

  refreshExp(prefix) {
    const lastLevel = wx.getStorageSync('lastLevel') || 0
    app.request('/api/user/exp')
      .then((exp) => {
        wx.setStorageSync('lastLevel', exp.level)
        const leveledUp = exp.level > lastLevel
        const tip = leveledUp
          ? `${prefix}，AI 伙伴升级到 Lv.${exp.level} 🎉`
          : `${prefix}（Lv.${exp.level}）`
        wx.showToast({ title: tip, icon: 'none', duration: 1800 })
      })
      .catch(() => {})
  },

  onGenPlan() {
    if (!app.globalData.AI_ENABLED) return
    this.generatePlan('')
  },

  generatePlan(extraPrompt) {
    if (this.data.generating) return
    this.setData({ generating: true })

    const taskDate = this.data.taskDate
    // 计算星期几
    const d = new Date(taskDate)
    const weekday = ['日', '一', '二', '三', '四', '五', '六'][d.getDay()]
    const question = extraPrompt ||
      `帮我安排 ${taskDate}（星期${weekday}）这一天的学习和健身计划`

    app.request('/api/chat/ask', 'POST', { question, history: [] })
      .then((result) => {
        wx.showToast({ title: '计划已生成', icon: 'success' })
        this.loadTasks()
      })
      .catch((err) => {
        wx.showToast({ title: '生成失败：' + err, icon: 'none' })
      })
      .finally(() => {
        this.setData({ generating: false })
      })
  },
})
