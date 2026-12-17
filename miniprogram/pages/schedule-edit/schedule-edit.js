const app = getApp()

const WEEK_TEXT = { 1: '周一', 2: '周二', 3: '周三', 4: '周四', 5: '周五', 6: '周六', 7: '周日' }

Page({
  data: {
    mode: 'manual', // manual | camera
    editId: null, // 非空表示编辑已有课程
    weekOptions: [
      { value: 1, label: '周一' },
      { value: 2, label: '周二' },
      { value: 3, label: '周三' },
      { value: 4, label: '周四' },
      { value: 5, label: '周五' },
      { value: 6, label: '周六' },
      { value: 7, label: '周日' },
    ],
    form: { weekday: 1, period: '', start_time: '', end_time: '', course_name: '', location: '' },
    imagePath: '',
    recognizing: false,
    parsedItems: [],
    aiEnabled: false,
  },

  onLoad(options) {
    if (!app.isLogin()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.setData({ aiEnabled: app.globalData.AI_ENABLED })
    // 支持从课表页带参数直接进入拍照模式（仅 AI 开启时）
    if (options && options.mode === 'camera' && app.globalData.AI_ENABLED) {
      this.setData({ mode: 'camera' })
    }
    // 编辑模式：带入已有课程 id 和字段
    if (options && options.id) {
      this.setData({
        mode: 'manual',
        editId: Number(options.id),
        form: {
          weekday: Number(options.weekday) || 1,
          period: options.period || '',
          start_time: options.start_time || '',
          end_time: options.end_time || '',
          course_name: options.course_name || '',
          location: options.location || '',
        },
      })
      wx.setNavigationBarTitle({ title: '编辑课程' })
    }
  },

  switchMode(e) {
    const mode = e.currentTarget.dataset.mode
    if (mode === 'camera' && !app.globalData.AI_ENABLED) return
    this.setData({ mode })
  },

  // ---- 手动录入 ----
  pickWeekday(e) {
    this.setData({ 'form.weekday': e.currentTarget.dataset.value })
  },
  onPeriodInput(e) {
    this.setData({ 'form.period': e.detail.value })
  },
  onTimeInput(e) {
    this.setData({ 'form.start_time': e.detail.value })
  },
  onEndTimeInput(e) {
    this.setData({ 'form.end_time': e.detail.value })
  },
  onCourseInput(e) {
    this.setData({ 'form.course_name': e.detail.value })
  },
  onLocationInput(e) {
    this.setData({ 'form.location': e.detail.value })
  },

  onAdd() {
    const { form, editId } = this.data
    if (!form.period.trim()) {
      wx.showToast({ title: '请填写节次', icon: 'none' })
      return
    }
    if (!form.course_name.trim()) {
      wx.showToast({ title: '请填写课程名称', icon: 'none' })
      return
    }
    const payload = {
      weekday: form.weekday,
      period: form.period.trim(),
      start_time: form.start_time.trim() || null,
      end_time: form.end_time.trim() || null,
      course_name: form.course_name.trim(),
      location: form.location.trim() || null,
    }
    // 编辑模式走 PUT，新增走 POST
    const req = editId
      ? app.request(`/api/schedules/my/${editId}`, 'PUT', payload)
      : app.request('/api/schedules/my', 'POST', payload)
    req
      .then(() => {
        wx.showToast({ title: editId ? '保存成功' : '添加成功', icon: 'success' })
        setTimeout(() => wx.navigateBack(), 800)
      })
      .catch((err) => wx.showToast({ title: (editId ? '保存' : '添加') + '失败：' + err, icon: 'none' }))
  },

  // ---- 拍照识别 ----
  chooseImage() {
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      success: (res) => {
        this.setData({ imagePath: res.tempFiles[0].tempFilePath, parsedItems: [] })
      },
    })
  },

  onRecognize() {
    if (!this.data.imagePath) return
    this.setData({ recognizing: true })
    // 先上传图片，再提交异步识别任务，然后轮询结果
    app.uploadFile(this.data.imagePath)
      .then((upload) => {
        return app.request('/api/schedules/parse-image/async', 'POST', { image_url: upload.url })
      })
      .then((data) => {
        const taskId = (data && data.task_id) || null
        if (!taskId) throw new Error('未获取到任务ID')
        this._pollTask(taskId)
      })
      .catch((err) => {
        this.setData({ recognizing: false })
        wx.showModal({
          title: '识别失败',
          content: (typeof err === 'string' ? err : '识别服务不可用') + '\n\n可以切换到「手动录入」直接添加课程。',
          showCancel: false,
        })
      })
  },

  // 轮询异步识别结果（识别耗时约 2~3 分钟，轮询规避小程序 60 秒超时限制）
  _pollTask(taskId) {
    let pollCount = 0
    const maxPolls = 40 // 最多轮询 40 次，每次间隔 5 秒，合计约 200 秒
    const timer = setInterval(() => {
      pollCount++
      app.request('/api/schedules/parse-image/result/' + taskId, 'GET')
        .then((data) => {
          const status = (data && data.status) || ''
          if (status === 'success') {
            clearInterval(timer)
            const items = (data && data.items) || []
            const parsedItems = items.map((it) => ({
              ...it,
              weekday_text: WEEK_TEXT[it.weekday] || ('周' + it.weekday),
            }))
            this.setData({ recognizing: false, parsedItems })
            if (parsedItems.length === 0) {
              wx.showToast({ title: '未识别出课程', icon: 'none' })
            } else {
              wx.showToast({ title: '识别成功，请确认', icon: 'success' })
            }
          } else if (status === 'failed') {
            clearInterval(timer)
            this.setData({ recognizing: false })
            wx.showModal({
              title: '识别失败',
              content: (data && data.message) + '\n\n可以切换到「手动录入」直接添加课程。',
              showCancel: false,
            })
          }
          // pending / running：继续轮询
        })
        .catch((err) => {
          clearInterval(timer)
          this.setData({ recognizing: false })
          wx.showModal({
            title: '识别失败',
            content: (typeof err === 'string' ? err : '识别服务不可用') + '\n\n可以切换到「手动录入」直接添加课程。',
            showCancel: false,
          })
        })
      if (pollCount >= maxPolls) {
        clearInterval(timer)
        this.setData({ recognizing: false })
        wx.showModal({
          title: '识别超时',
          content: '识别耗时较长，请稍后重试，或切换到「手动录入」直接添加课程。',
          showCancel: false,
        })
      }
    }, 5000)
    // 保存 timer 引用，页面卸载时清理
    this._pollTimer = timer
  },

  onUnload() {
    if (this._pollTimer) {
      clearInterval(this._pollTimer)
      this._pollTimer = null
    }
  },

  removeParsed(e) {
    const idx = e.currentTarget.dataset.index
    const list = this.data.parsedItems.slice()
    list.splice(idx, 1)
    this.setData({ parsedItems: list })
  },

  onSaveParsed() {
    const items = this.data.parsedItems.map((it) => ({
      weekday: it.weekday,
      period: it.period,
      start_time: it.start_time || null,
      end_time: it.end_time || null,
      course_name: it.course_name,
      location: it.location || null,
    }))
    app.request('/api/schedules/my/batch', 'POST', { items })
      .then((data) => {
        wx.showToast({ title: '已保存 ' + (data ? data.length : items.length) + ' 门课程', icon: 'success' })
        setTimeout(() => wx.navigateBack(), 800)
      })
      .catch((err) => wx.showToast({ title: '保存失败：' + err, icon: 'none' }))
  },
})
