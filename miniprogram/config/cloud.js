/**
 * 微信云开发配置
 * 1. 在微信开发者工具 → 云开发 → 开通环境，复制 envId
 * 2. 将 envId 填入下方 cloudEnvId
 * 3. 云托管服务名与 cloudbaserc.json 中 cloudrun.name 保持一致
 */
module.exports = {
  // 云开发环境 ID，如 cloud1-xxx
  cloudEnvId: "",

  // 云托管服务名称
  cloudService: "fund-api",

  // 云函数网关名称
  cloudFunction: "fundApi",

  /**
   * 请求模式：
   * - cloud：使用微信云开发（云函数 → 云托管，推荐发布）
   * - local：直连本地/自建 HTTP 后端（本地调试）
   */
  mode: "cloud",

  // local 模式下的后端地址
  localBaseUrl: "http://127.0.0.1:8000"
};
