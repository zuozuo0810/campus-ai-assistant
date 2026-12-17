const app = getApp()

Page({
  data: {
    mode: 'wechat',
    username: '',
    password: '',
    loading: false,
    showPassword: true, // 默认明文显示，方便看清输入的密码
  },

  onLoad() {
    // 已登录直接进主页
    if (app.isLogin()) {
      wx.switchTab({ url: '/pages/home/home' })
    }
  },

  setMode(e) {
    this.setData({ mode: e.currentTarget.dataset.mode })
  },

  onUserInput(e) {
    this.setData({ username: e.detail.value })
  },

  onPassInput(e) {
    this.setData({ password: e.detail.value })
  },

  // 切换密码明文/密文显示
  togglePassword() {
    this.setData({ showPassword: !this.data.showPassword })
  },

  onWechatLogin() {
    if (this.data.loading) return
    this.setData({ loading: true })
    app.wechatLogin()
      .then(() => {
        wx.switchTab({ url: '/pages/home/home' })
      })
      .catch((err) => {
        wx.showToast({ title: typeof err === 'string' ? err : '微信登录失败', icon: 'none' })
      })
      .finally(() => {
        this.setData({ loading: false })
      })
  },

  onPasswordLogin() {
    const { username, password, loading } = this.data
    if (loading) return
    if (!username || !password) {
      wx.showToast({ title: '请输入账号和密码', icon: 'none' })
      return
    }
    this.setData({ loading: true })
    app.loginByPassword(username, password)
      .then(() => {
        wx.switchTab({ url: '/pages/home/home' })
      })
      .catch((err) => {
        wx.showToast({ title: '登录失败：' + err, icon: 'none' })
      })
      .finally(() => {
        this.setData({ loading: false })
      })
  },
})
