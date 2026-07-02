const { getSignalFeed } = require("../../utils/api");

Page({
  data: {
    loading: true,
    error: "",
    overview: {},
    items: []
  },

  onLoad() {
    this.loadFeed();
  },

  onPullDownRefresh() {
    this.loadFeed().finally(() => wx.stopPullDownRefresh());
  },

  loadFeed() {
    this.setData({ loading: true, error: "" });
    return getSignalFeed()
      .then((res) => {
        this.setData({
          loading: false,
          overview: res.overview || {},
          items: res.items || []
        });
      })
      .catch((err) => {
        this.setData({ loading: false, error: err.message || "加载失败" });
      });
  },

  goReport(e) {
    const code = e.currentTarget.dataset.code;
    wx.navigateTo({ url: `/pages/report/report?code=${code}` });
  },

  goSearch() {
    wx.switchTab({ url: "/pages/search/search" });
  }
});
