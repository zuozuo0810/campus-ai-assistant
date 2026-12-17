const app = getApp()

Page({
  data: {
    keyword: '',
    canteen: '',
    canteens: [],
    list: [],
  },

  onLoad() {
    if (!app.isLogin()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.loadCuisines()
    this.loadCanteens()
  },

  loadCanteens() {
    // 从全量菜品中提取食堂列表
    app.request('/api/cuisines?page=1&page_size=100')
      .then((data) => {
        const canteens = [...new Set((data.items || []).map(c => c.canteen))]
        this.setData({ canteens })
      })
      .catch(() => {})
  },

  loadCuisines() {
    const { keyword, canteen } = this.data
    let url = '/api/cuisines?page=1&page_size=100'
    if (keyword) url += '&keywords=' + encodeURIComponent(keyword)
    app.request(url)
      .then((data) => {
        let list = data.items || []
        // 食堂筛选在本地做（后端无 canteen 过滤参数）
        if (canteen) {
          list = list.filter(c => c.canteen === canteen)
        }
        this.setData({ list })
      })
      .catch((err) => {
        wx.showToast({ title: '加载失败：' + err, icon: 'none' })
      })
  },

  onSearchInput(e) {
    this.setData({ keyword: e.detail.value })
  },

  onSearch() {
    this.loadCuisines()
  },

  filterCanteen(e) {
    this.setData({ canteen: e.currentTarget.dataset.canteen }, () => {
      this.loadCuisines()
    })
  },
})
