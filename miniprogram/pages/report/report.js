const { getFundReport, DIRECTION_LABEL } = require("../../utils/api");

const WATCHLIST_KEY = "watchlist";

Page({
  data: {
    loading: true,
    error: "",
    report: null,
    code: "",
    inWatchlist: false,
    directionLabel: DIRECTION_LABEL
  },

  onLoad(options) {
    const code = options.code || "";
    this.setData({ code });
    if (code) {
      this.loadReport(code);
      this.checkWatchlist(code);
    }
  },

  checkWatchlist(code) {
    const list = wx.getStorageSync(WATCHLIST_KEY) || [];
    this.setData({ inWatchlist: list.includes(code) });
  },

  loadReport(code) {
    const fundCode = code || this.data.code;
    this.setData({ loading: true, error: "" });
    getFundReport(fundCode)
      .then((report) => {
        this.setData({ loading: false, report });
        wx.setNavigationBarTitle({ title: report.fund_name || "策略研报" });
      })
      .catch((err) => {
        this.setData({ loading: false, error: err.message || "加载失败" });
      });
  },

  toggleWatchlist() {
    const code = this.data.code;
    let list = wx.getStorageSync(WATCHLIST_KEY) || [];
    if (this.data.inWatchlist) {
      list = list.filter((c) => c !== code);
      wx.showToast({ title: "已移出自选", icon: "none" });
    } else {
      list.unshift(code);
      wx.showToast({ title: "已加入自选", icon: "success" });
    }
    wx.setStorageSync(WATCHLIST_KEY, list);
    this.setData({ inWatchlist: !this.data.inWatchlist });
  },

  onShareAppMessage() {
    const r = this.data.report;
    return {
      title: r ? `${r.fund_name} 策略决策：${r.decision}` : "基金策略决策研报",
      path: `/pages/report/report?code=${this.data.code}`
    };
  }
});
