/**
 * 基金量化策略决策小程序
 * 使用微信云开发：云函数 fundApi + 云托管 fund-api
 */
const cloudConfig = require("./config/cloud");

App({
  globalData: {
    cloudEnvId: cloudConfig.cloudEnvId,
    disclaimer: "本报告由量化模型自动生成，仅供参考，不构成投资建议。基金有风险，投资需谨慎。"
  },

  onLaunch() {
    if (cloudConfig.mode === "cloud") {
      if (!cloudConfig.cloudEnvId) {
        console.warn("[cloud] 请在 config/cloud.js 中填写 cloudEnvId");
      } else {
        wx.cloud.init({
          env: cloudConfig.cloudEnvId,
          traceUser: true
        });
      }
    }
  }
});
