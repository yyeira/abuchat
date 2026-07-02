const { getFundReport } = require("../../utils/api");

const WATCHLIST_KEY = "watchlist";

Page({
  data: {
    loading: true,
    items: []
  },

  onShow() {
    this.loadWatchlist();
  },

  loadWatchlist() {
    const codes = wx.getStorageSync(WATCHLIST_KEY) || [];
    if (!codes.length) {
      this.setData({ loading: false, items: [] });
      return;
    }
    this.setData({ loading: true });
    Promise.all(
      codes.map((code) =>
        getFundReport(code).catch(() => null)
      )
    ).then((reports) => {
      this.setData({
        loading: false,
        items: reports.filter(Boolean)
      });
    });
  },

  goReport(e) {
    const code = e.currentTarget.dataset.code;
    wx.navigateTo({ url: `/pages/report/report?code=${code}` });
  },

  removeItem(e) {
    const code = e.currentTarget.dataset.code;
    let list = wx.getStorageSync(WATCHLIST_KEY) || [];
    list = list.filter((c) => c !== code);
    wx.setStorageSync(WATCHLIST_KEY, list);
    this.loadWatchlist();
  },

  goSearch() {
    wx.switchTab({ url: "/pages/search/search" });
  }
});
