const app = getApp()

Page({
  data: {
    tab: 'gym',
    gyms: [],
    equips: [],
  },

  onLoad() {
    if (!app.isLogin()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.loadGyms()
    this.loadEquips()
  },

  setTab(e) {
    this.setData({ tab: e.currentTarget.dataset.tab })
  },

  loadGyms() {
    app.request('/api/labs/list?page=1&page_size=50')
      .then((data) => {
        this.setData({ gyms: data.items || [] })
      })
      .catch(() => this.setData({ gyms: [] }))
  },

  loadEquips() {
    app.request('/api/equipments/list?page=1&page_size=100')
      .then((data) => {
        this.setData({ equips: data.items || [] })
      })
      .catch(() => this.setData({ equips: [] }))
  },
})
