App({
  globalData: {
    // 正式后端域名（已备案 + HTTPS）
    baseUrl: 'https://www.xiaotianzuo.cn',
    userInfo: null,
    // 跨 tabBar 页传递的对话引导语（switchTab 无法带 query 参数）
    pendingPrompt: '',
    // AI 功能开关：审核期间设为 false，隐藏 AI 对话相关入口与文案，
    // 规避个人主体小程序「深度合成技术」类目限制。审核通过后可改回 true 恢复。
    AI_ENABLED: true,
  },

  onLaunch() {
    // 恢复登录态
    const token = wx.getStorageSync('token')
    const userInfo = wx.getStorageSync('userInfo')
    if (token && userInfo) {
      this.globalData.userInfo = userInfo
    }
  },

  // 账号密码登录
  loginByPassword(username, password) {
    return this.request('/api/auth/login', 'POST', { username, password }).then((data) => {
      this._saveAuth(data)
      return data
    })
  },

  // 微信一键登录
  wechatLogin() {
    return new Promise((resolve, reject) => {
      wx.login({
        success: async (res) => {
          if (!res.code) return reject('微信登录失败')
          try {
            const data = await this.request('/api/auth/wechat-login', 'POST', { code: res.code })
            this._saveAuth(data)
            resolve(data)
          } catch (e) {
            reject(e)
          }
        },
        fail: () => reject('微信登录失败'),
      })
    })
  },

  _saveAuth(data) {
    wx.setStorageSync('token', data.token)
    wx.setStorageSync('userInfo', data.user)
    this.globalData.userInfo = data.user
  },

  logout() {
    wx.removeStorageSync('token')
    wx.removeStorageSync('userInfo')
    this.globalData.userInfo = null
  },

  isLogin() {
    return !!wx.getStorageSync('token')
  },

  request(url, method, data) {
    const token = wx.getStorageSync('token')
    const baseUrl = this.globalData.baseUrl
    return new Promise((resolve, reject) => {
      wx.request({
        url: baseUrl + url,
        method: method || 'GET',
        data: data || {},
        timeout: 300000, // 图片识别视觉模型耗时约 2~3 分钟，需长超时
        header: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + (token || ''),
        },
        success: (res) => {
          if (res.statusCode === 200 && res.data && res.data.code === 200) {
            resolve(res.data.data)
          } else if (res.statusCode === 401) {
            // token 失效
            wx.removeStorageSync('token')
            wx.removeStorageSync('userInfo')
            this.globalData.userInfo = null
            wx.showToast({ title: '登录已过期', icon: 'none' })
            setTimeout(() => {
              wx.reLaunch({ url: '/pages/login/login' })
            }, 800)
            reject(res.data && res.data.message ? res.data.message : '登录已过期')
          } else {
            const msg = (res.data && res.data.message) || res.data.detail || '请求失败'
            reject(msg)
          }
        },
        fail: (err) => {
          reject(err.errMsg || '网络异常，请检查后端是否启动')
        },
      })
    })
  },

  // 上传文件，返回 { url, disk_name } 等
  uploadFile(filePath) {
    const token = wx.getStorageSync('token')
    const baseUrl = this.globalData.baseUrl
    return new Promise((resolve, reject) => {
      wx.uploadFile({
        url: baseUrl + '/api/files/upload',
        filePath: filePath,
        name: 'file',
        timeout: 300000, // 图片上传可能较慢
        header: {
          'Authorization': 'Bearer ' + (token || ''),
        },
        success: (res) => {
          try {
            const data = JSON.parse(res.data)
            if (res.statusCode === 200 && data && data.code === 200) {
              resolve(data.data)
            } else {
              reject(data.message || '上传失败')
            }
          } catch (e) {
            reject('上传失败')
          }
        },
        fail: (err) => {
          reject(err.errMsg || '上传失败')
        },
      })
    })
  },
})
