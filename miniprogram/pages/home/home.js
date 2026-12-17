const app = getApp()

Page({
  data: {
    userName: '同学',
    todayText: '',
    todayPlans: [],
    recommendCuisines: [],
    exp: { level: 1, exp_in_level: 0, exp_to_next: 100, progress: 0 },
    aiEnabled: false,
  },

  onShow() {
    if (!app.isLogin()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.setData({ aiEnabled: app.globalData.AI_ENABLED })
    this.setUserName()
    this.setTodayText()
    this.loadExp()
    this.loadTodayPlans()
    this.loadRecommendCuisines()
  },

  onPullDownRefresh() {
    Promise.all([this.loadTodayPlans(), this.loadRecommendCuisines()])
      .finally(() => wx.stopPullDownRefresh())
  },

  setUserName() {
    const user = app.globalData.userInfo || wx.getStorageSync('userInfo')
    if (user && user.name) {
      this.setData({ userName: user.name })
    }
  },

  // 拉取经验与等级信息
  loadExp() {
    app.request('/api/user/exp')
      .then((exp) => {
        if (exp) {
          wx.setStorageSync('lastLevel', exp.level)
          this.setData({ exp: exp })
        }
      })
      .catch(() => {})
  },

  refreshExp(prefix) {
    const lastLevel = wx.getStorageSync('lastLevel') || 0
    app.request('/api/user/exp')
      .then((exp) => {
        wx.setStorageSync('lastLevel', exp.level)
        this.setData({ exp: exp })  // 更新经验条视图
        const leveledUp = exp.level > lastLevel
        const tip = leveledUp
          ? `${prefix}，AI 伙伴升级到 Lv.${exp.level} 🎉`
          : `${prefix}（Lv.${exp.level}）`
        wx.showToast({ title: tip, icon: 'none', duration: 1800 })
      })
      .catch(() => {})
  },

  setTodayText() {
    const now = new Date()
    const week = ['日', '一', '二', '三', '四', '五', '六'][now.getDay()]
    const md = `${now.getMonth() + 1}月${now.getDate()}日`
    this.setData({ todayText: `${md} 星期${week}` })
  },

  loadTodayPlans() {
    const today = this.formatDate(new Date())
    const todayWeekday = new Date().getDay()
    const wd = todayWeekday === 0 ? 7 : todayWeekday
    return Promise.all([
      app.request('/api/schedules?page=1&page_size=100'),
      app.request('/api/tasks?task_date=' + today),
    ])
      .then(([schedRes, taskRes]) => {
        const schedules = (schedRes.items || []).filter((s) => s.weekday === wd)
        const tasks = taskRes || []
        // 合并为统一列表：课表 → 课程，任务 → 任务
        const plans = []
        schedules.forEach((s) => {
          plans.push({
            kind: 'course',
            title: s.course_name,
            meta: `${s.period}${s.start_time ? ' ' + s.start_time + (s.end_time ? '-' + s.end_time : '开始') : ''} · ${s.location || '待定'}`,
            done: false,
          })
        })
        tasks.forEach((t) => {
          plans.push({
            kind: 'task',
            id: t.id,
            title: t.title,
            meta: `${t.time_slot || '全天'}${t.duration ? ' · ' + t.duration : ''}`,
            done: t.done === 1,
          })
        })
        this.setData({ todayPlans: plans })
        return plans
      })
      .catch(() => {
        this.setData({ todayPlans: [] })
      })
  },

  loadRecommendCuisines() {
    return app.request('/api/cuisines?page=1&page_size=6')
      .then((data) => {
        const items = data.items || []
        this.setData({ recommendCuisines: items.slice(0, 6) })
        return items
      })
      .catch(() => {
        this.setData({ recommendCuisines: [] })
      })
  },

  formatDate(d) {
    const m = String(d.getMonth() + 1).padStart(2, '0')
    const day = String(d.getDate()).padStart(2, '0')
    return `${d.getFullYear()}-${m}-${day}`
  },

  goChat() {
    if (!app.globalData.AI_ENABLED) return
    wx.switchTab({ url: '/pages/chat/chat' })
  },

  goCuisine() {
    wx.navigateTo({ url: '/pages/cuisine/cuisine' })
  },

  goFitness() {
    wx.navigateTo({ url: '/pages/fitness/fitness' })
  },

  goSchedule() {
    wx.navigateTo({ url: '/pages/schedule/schedule' })
  },

  goGoal() {
    wx.navigateTo({ url: '/pages/goal/goal' })
  },

  goPlan() {
    wx.navigateTo({ url: '/pages/plan/plan' })
  },

  // 点击任务项前面的圆圈图标切换完成状态
  onPlanToggle(e) {
    const { id, done } = e.currentTarget.dataset
    if (!id) return
    const newDone = done === true || done === 'true' || done === 1 ? 0 : 1
    app.request(`/api/tasks/${id}`, 'PUT', { done: newDone })
      .then(() => {
        this.loadTodayPlans()
        // 完成任务时 AI 伙伴获得经验
        if (newDone === 1) {
          this.refreshExp('AI 伙伴 +10 经验')
        }
      })
      .catch((err) => wx.showToast({ title: '操作失败：' + err, icon: 'none' }))
  },

  // 点击任务项的 ✏️ 图标编辑标题
  onPlanEdit(e) {
    const { id, title } = e.currentTarget.dataset
    if (!id) return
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
              this.loadTodayPlans()
            })
            .catch((err) => wx.showToast({ title: '保存失败：' + err, icon: 'none' }))
        }
      },
    })
  },
})
