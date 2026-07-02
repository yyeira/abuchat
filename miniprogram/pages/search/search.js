const { searchFunds } = require("../../utils/api");

const HISTORY_KEY = "search_history";

Page({
  data: {
    query: "",
    loading: false,
    results: [],
    history: []
  },

  onLoad() {
    this.setData({ history: wx.getStorageSync(HISTORY_KEY) || [] });
  },

  onInput(e) {
    this.setData({ query: e.detail.value });
  },

  onSearch() {
    const q = this.data.query.trim();
    if (!q) return;
    this.setData({ loading: true });
    searchFunds(q)
      .then((results) => {
        this.setData({ loading: false, results });
        this.saveHistory(q);
      })
      .catch((err) => {
        this.setData({ loading: false, results: [] });
        wx.showToast({ title: err.message || "搜索失败", icon: "none" });
      });
  },

  saveHistory(q) {
    let history = wx.getStorageSync(HISTORY_KEY) || [];
    history = [q, ...history.filter((h) => h !== q)].slice(0, 10);
    wx.setStorageSync(HISTORY_KEY, history);
    this.setData({ history });
  },

  useHistory(e) {
    const q = e.currentTarget.dataset.q;
    this.setData({ query: q }, () => this.onSearch());
  },

  goReport(e) {
    const code = e.currentTarget.dataset.code;
    wx.navigateTo({ url: `/pages/report/report?code=${code}` });
  }
});
