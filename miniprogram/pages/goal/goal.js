const app = getApp()

Page({
  data: {
    goals: [],
    form: { title: '', type: 'study', target_value: '', deadline: '' },
    typeText: { study: '📚 学习', fitness: '🏋️ 健身', diet: '🍜 饮食', other: '✨ 其他' },
    aiEnabled: false,
  },

  onShow() {
    if (!app.isLogin()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.setData({ aiEnabled: app.globalData.AI_ENABLED })
    this.loadGoals()
  },

  loadGoals() {
    app.request('/api/goals')
      .then((data) => {
        this.setData({ goals: data || [] })
      })
      .catch((err) => wx.showToast({ title: '加载失败：' + err, icon: 'none' }))
  },

  onTitleInput(e) {
    this.setData({ 'form.title': e.detail.value })
  },
  onTargetInput(e) {
    this.setData({ 'form.target_value': e.detail.value })
  },
  onDeadlineInput(e) {
    this.setData({ 'form.deadline': e.detail.value })
  },
  setType(e) {
    this.setData({ 'form.type': e.currentTarget.dataset.type })
  },

  onAddGoal() {
    const { form } = this.data
    if (!form.title.trim()) {
      wx.showToast({ title: '请输入目标标题', icon: 'none' })
      return
    }
    app.request('/api/goals', 'POST', form)
      .then(() => {
        wx.showToast({ title: '添加成功', icon: 'success' })
        this.setData({ form: { title: '', type: 'study', target_value: '', deadline: '' } })
        this.loadGoals()
      })
      .catch((err) => wx.showToast({ title: '添加失败：' + err, icon: 'none' }))
  },

  toggleStatus(e) {
    const { id, status } = e.currentTarget.dataset
    // 1进行中 -> 2已完成；2已完成 -> 1进行中
    const newStatus = status === 1 ? 2 : 1
    app.request(`/api/goals/${id}`, 'PUT', { status: newStatus })
      .then(() => this.loadGoals())
      .catch((err) => wx.showToast({ title: '操作失败：' + err, icon: 'none' }))
  },

  delGoal(e) {
    const id = e.currentTarget.dataset.id
    wx.showModal({
      title: '删除目标',
      content: '确定删除这个目标吗？',
      success: (res) => {
        if (res.confirm) {
          app.request(`/api/goals/${id}`, 'DELETE')
            .then(() => this.loadGoals())
            .catch((err) => wx.showToast({ title: '删除失败：' + err, icon: 'none' }))
        }
      },
    })
  },

  genPlan(e) {
    if (!app.globalData.AI_ENABLED) return
    // 跳转到对话页，触发 AI 生成计划
    const id = e.currentTarget.dataset.id
    const goal = this.data.goals.find(g => g.id === id)
    const q = `请根据我的目标「${goal ? goal.title : '学习'}」帮我安排今天的计划`
    wx.navigateTo({
      url: '/pages/plan/plan?prompt=' + encodeURIComponent(q),
    })
  },
})
