const app = getApp()

Page({
  data: {
    user: {},
    roleText: '学生',
    avatarText: '🎓',
    typeText: { study: '📚 学习', fitness: '🏋️ 健身', diet: '🍜 饮食', other: '✨ 其他' },
    // 目标模块
    goals: [],
    showGoalForm: false,
    editGoalId: null, // 非空表示编辑已有目标
    goalForm: { title: '', type: 'study', target_value: '', deadline: '' },
    generating: false,
    aiEnabled: false,
    // 档案编辑
    showProfileForm: false,
    profileForm: { university: '', major: '', bio: '', interests: '', hobbies: '' },
  },

  onShow() {
    if (!app.isLogin()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.setData({ aiEnabled: app.globalData.AI_ENABLED })
    this.loadUser()
    this.loadGoals()
  },

  // 拉取最新用户信息（含档案字段）
  loadUser() {
    app.request('/api/user/me')
      .then((user) => {
        app.globalData.userInfo = user
        wx.setStorageSync('userInfo', user)
        this.applyUser(user)
      })
      .catch(() => {
        const user = app.globalData.userInfo || wx.getStorageSync('userInfo') || {}
        this.applyUser(user)
      })
  },

  applyUser(user) {
    const roleMap = { admin: '管理员', student: '学生', teacher: '老师' }
    this.setData({
      user: user || {},
      roleText: roleMap[user.role] || '学生',
      avatarText: (user.name || '同').charAt(0),
    })
  },

  // ---- 档案编辑 ----
  openProfileForm() {
    const u = this.data.user || {}
    this.setData({
      showProfileForm: true,
      profileForm: {
        university: u.university || '',
        major: u.major || '',
        bio: u.bio || '',
        interests: u.interests || '',
        hobbies: u.hobbies || '',
      },
    })
  },

  closeProfileForm() {
    this.setData({ showProfileForm: false })
  },

  onPfUniversity(e) { this.setData({ 'profileForm.university': e.detail.value }) },
  onPfMajor(e) { this.setData({ 'profileForm.major': e.detail.value }) },
  onPfBio(e) { this.setData({ 'profileForm.bio': e.detail.value }) },
  onPfInterests(e) { this.setData({ 'profileForm.interests': e.detail.value }) },
  onPfHobbies(e) { this.setData({ 'profileForm.hobbies': e.detail.value }) },

  submitProfile() {
    const f = this.data.profileForm
    const payload = {
      university: f.university.trim() || null,
      major: f.major.trim() || null,
      bio: f.bio.trim() || null,
      interests: f.interests.trim() || null,
      hobbies: f.hobbies.trim() || null,
    }
    app.request('/api/user/me', 'PUT', payload)
      .then((user) => {
        app.globalData.userInfo = user
        wx.setStorageSync('userInfo', user)
        wx.showToast({ title: '保存成功', icon: 'success' })
        this.setData({ showProfileForm: false })
        this.applyUser(user)
      })
      .catch((err) => wx.showToast({ title: '保存失败：' + err, icon: 'none' }))
  },

  // ---- 目标列表 ----
  loadGoals() {
    app.request('/api/goals')
      .then((data) => this.setData({ goals: data || [] }))
      .catch(() => this.setData({ goals: [] }))
  },

  // 打开新增表单
  openAddGoal() {
    this.setData({
      showGoalForm: true,
      editGoalId: null,
      goalForm: { title: '', type: 'study', target_value: '', deadline: '' },
    })
  },

  // 打开编辑表单
  editGoal(e) {
    const id = e.currentTarget.dataset.id
    const goal = this.data.goals.find((g) => g.id === id)
    if (!goal) return
    this.setData({
      showGoalForm: true,
      editGoalId: id,
      goalForm: {
        title: goal.title || '',
        type: goal.type || 'study',
        target_value: goal.target_value || '',
        deadline: goal.deadline || '',
      },
    })
  },

  closeGoalForm() {
    this.setData({ showGoalForm: false, editGoalId: null })
  },

  onGoalTitleInput(e) { this.setData({ 'goalForm.title': e.detail.value }) },
  onGoalTargetInput(e) { this.setData({ 'goalForm.target_value': e.detail.value }) },
  onGoalDeadlineInput(e) { this.setData({ 'goalForm.deadline': e.detail.value }) },
  setGoalType(e) { this.setData({ 'goalForm.type': e.currentTarget.dataset.type }) },

  submitGoal() {
    const { goalForm, editGoalId } = this.data
    if (!goalForm.title.trim()) {
      wx.showToast({ title: '请输入目标标题', icon: 'none' })
      return
    }
    const payload = {
      title: goalForm.title.trim(),
      type: goalForm.type,
      target_value: goalForm.target_value.trim() || null,
      deadline: goalForm.deadline.trim() || null,
    }
    const req = editGoalId
      ? app.request(`/api/goals/${editGoalId}`, 'PUT', payload)
      : app.request('/api/goals', 'POST', payload)
    req
      .then(() => {
        wx.showToast({ title: editGoalId ? '保存成功' : '添加成功', icon: 'success' })
        this.setData({ showGoalForm: false, editGoalId: null })
        this.loadGoals()
      })
      .catch((err) => wx.showToast({ title: '保存失败：' + err, icon: 'none' }))
  },

  toggleGoalStatus(e) {
    const { id, status } = e.currentTarget.dataset
    const newStatus = status === 1 ? 2 : 1
    app.request(`/api/goals/${id}`, 'PUT', { status: newStatus })
      .then(() => {
        this.loadGoals()
        // 目标完成时 AI 伙伴获得经验
        if (newStatus === 2) {
          this.refreshExp('AI 伙伴 +30 经验')
        }
      })
      .catch((err) => wx.showToast({ title: '操作失败：' + err, icon: 'none' }))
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

  // AI 生成今日任务
  genPlan(e) {
    if (!app.globalData.AI_ENABLED) return
    const id = e.currentTarget.dataset.id
    const goal = this.data.goals.find((g) => g.id === id)
    if (this.data.generating) return
    this.setData({ generating: true })
    const q = goal
      ? `请根据我的目标「${goal.title}」帮我安排今天的计划`
      : '帮我安排今天的学习和健身计划'
    app.request('/api/chat/ask', 'POST', { question: q, history: [] })
      .then(() => {
        wx.showToast({ title: '今日任务已生成', icon: 'success' })
      })
      .catch((err) => wx.showToast({ title: '生成失败：' + err, icon: 'none' }))
      .finally(() => this.setData({ generating: false }))
  },

  // 与 AI 对话制定目标
  chatForGoal() {
    if (!app.globalData.AI_ENABLED) return
    app.globalData.pendingPrompt = '我想制定一个学习/健身目标，帮我一起规划一下'
    wx.switchTab({ url: '/pages/chat/chat' })
  },

  goPlan() {
    wx.navigateTo({ url: '/pages/plan/plan' })
  },

  goSchedule() {
    wx.navigateTo({ url: '/pages/schedule/schedule' })
  },

  goFitness() {
    wx.navigateTo({ url: '/pages/fitness/fitness' })
  },

  goCuisine() {
    wx.navigateTo({ url: '/pages/cuisine/cuisine' })
  },

  onLogout() {
    wx.showModal({
      title: '退出登录',
      content: '确定要退出当前账号吗？',
      success: (res) => {
        if (res.confirm) {
          app.logout()
          wx.reLaunch({ url: '/pages/login/login' })
        }
      },
    })
  },
})
