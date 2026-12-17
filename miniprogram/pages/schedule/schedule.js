const app = getApp()

const WEEK_TEXT = { 1: '周一', 2: '周二', 3: '周三', 4: '周四', 5: '周五', 6: '周六', 7: '周日' }

Page({
  data: {
    weekList: [],
  },

  onLoad() {
    if (!app.isLogin()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
  },

  onShow() {
    this.loadSchedules()
  },

  loadSchedules() {
    app.request('/api/schedules?page=1&page_size=100')
      .then((data) => {
        const items = data.items || []
        // 按星期分组
        const groups = {}
        items.forEach((s) => {
          const wd = s.weekday
          if (!groups[wd]) groups[wd] = []
          groups[wd].push(s)
        })
        const weekList = Object.keys(groups)
          .map(Number)
          .sort((a, b) => a - b)
          .map((wd) => ({
            weekday: wd,
            weekday_text: WEEK_TEXT[wd] || ('周' + wd),
            courses: groups[wd].sort((a, b) => (a.start_time < b.start_time ? -1 : 1)),
          }))
        this.setData({ weekList })
      })
      .catch((err) => {
        wx.showToast({ title: '加载失败：' + err, icon: 'none' })
      })
  },

  goAdd() {
    wx.navigateTo({ url: '/pages/schedule-edit/schedule-edit' })
  },

  goCamera() {
    wx.navigateTo({ url: '/pages/schedule-edit/schedule-edit?mode=camera' })
  },

  editCourse(e) {
    const d = e.currentTarget.dataset
    const params = [
      'id=' + d.id,
      'weekday=' + d.weekday,
      'period=' + encodeURIComponent(d.period || ''),
      'start_time=' + encodeURIComponent(d.start_time || ''),
      'end_time=' + encodeURIComponent(d.end_time || ''),
      'course_name=' + encodeURIComponent(d.course_name || ''),
      'location=' + encodeURIComponent(d.location || ''),
    ].join('&')
    wx.navigateTo({ url: '/pages/schedule-edit/schedule-edit?' + params })
  },

  delCourse(e) {
    const { id, name } = e.currentTarget.dataset
    wx.showModal({
      title: '删除课程',
      content: '确定删除「' + name + '」吗？',
      success: (res) => {
        if (res.confirm) {
          app.request(`/api/schedules/my/${id}`, 'DELETE')
            .then(() => {
              wx.showToast({ title: '已删除', icon: 'success' })
              this.loadSchedules()
            })
            .catch((err) => wx.showToast({ title: '删除失败：' + err, icon: 'none' }))
        }
      },
    })
  },
})
