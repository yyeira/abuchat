const cloudConfig = require("../config/cloud");

const DECISION_LABEL = {
  BUY: "买入",
  SELL: "卖出",
  HOLD: "持有",
  WATCH: "观望"
};

const DIRECTION_LABEL = {
  BUY: "买入",
  SELL: "卖出",
  NEUTRAL: "中性"
};

function isCloudMode() {
  return cloudConfig.mode === "cloud";
}

function ensureCloudReady() {
  if (!cloudConfig.cloudEnvId) {
    throw new Error("请先在 miniprogram/config/cloud.js 中配置 cloudEnvId");
  }
}

function callCloudFunction(action, data = {}) {
  ensureCloudReady();
  return new Promise((resolve, reject) => {
    wx.cloud.callFunction({
      name: cloudConfig.cloudFunction,
      data: { action, ...data },
      success(res) {
        const result = res.result || {};
        if (result.ok) {
          resolve(result.data);
        } else {
          reject(new Error(result.error || "云函数调用失败"));
        }
      },
      fail(err) {
        reject(new Error(err.errMsg || "云函数调用失败"));
      }
    });
  });
}

function callLocalHttp(path, options = {}) {
  const base = cloudConfig.localBaseUrl.replace(/\/$/, "");
  return new Promise((resolve, reject) => {
    wx.request({
      url: `${base}${path}`,
      method: options.method || "GET",
      data: options.data || {},
      header: { "content-type": "application/json" },
      success(res) {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
        } else {
          const msg = (res.data && res.data.detail) || `请求失败(${res.statusCode})`;
          reject(new Error(typeof msg === "string" ? msg : JSON.stringify(msg)));
        }
      },
      fail(err) {
        reject(new Error(err.errMsg || "网络请求失败"));
      }
    });
  });
}

function callContainer(path, method = "GET") {
  ensureCloudReady();
  return new Promise((resolve, reject) => {
    wx.cloud.callContainer({
      config: { env: cloudConfig.cloudEnvId },
      path,
      method,
      header: {
        "X-WX-SERVICE": cloudConfig.cloudService,
        "content-type": "application/json"
      },
      success(res) {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
        } else {
          const msg = (res.data && res.data.detail) || `云托管请求失败(${res.statusCode})`;
          reject(new Error(typeof msg === "string" ? msg : JSON.stringify(msg)));
        }
      },
      fail(err) {
        reject(new Error(err.errMsg || "云托管调用失败"));
      }
    });
  });
}

function request(path) {
  if (!isCloudMode()) {
    return callLocalHttp(path);
  }
  // 默认走云函数网关（推荐）；如需直连云托管可改为 callContainer(path)
  const actionMap = {
    "/api/v1/signals/feed": { action: "feed" },
    "/api/v1/health": { action: "health" }
  };
  if (actionMap[path]) {
    return callCloudFunction(actionMap[path].action);
  }
  const searchMatch = path.match(/^\/api\/v1\/funds\/search\?q=([^&]*)&limit=(\d+)/);
  if (searchMatch) {
    return callCloudFunction("search", {
      q: decodeURIComponent(searchMatch[1]),
      limit: Number(searchMatch[2])
    });
  }
  const reportMatch = path.match(/^\/api\/v1\/funds\/([^/]+)\/report$/);
  if (reportMatch) {
    return callCloudFunction("report", { code: reportMatch[1] });
  }
  const detailMatch = path.match(/^\/api\/v1\/funds\/([^/]+)$/);
  if (detailMatch) {
    return callCloudFunction("detail", { code: detailMatch[1] });
  }
  return callContainer(path);
}

function searchFunds(q, limit = 20) {
  if (isCloudMode()) {
    return callCloudFunction("search", { q, limit });
  }
  return callLocalHttp(`/api/v1/funds/search?q=${encodeURIComponent(q)}&limit=${limit}`);
}

function getFundDetail(code) {
  if (isCloudMode()) {
    return callCloudFunction("detail", { code });
  }
  return callLocalHttp(`/api/v1/funds/${code}`);
}

function getFundReport(code) {
  if (isCloudMode()) {
    return callCloudFunction("report", { code });
  }
  return callLocalHttp(`/api/v1/funds/${code}/report`);
}

function getSignalFeed() {
  if (isCloudMode()) {
    return callCloudFunction("feed");
  }
  return callLocalHttp("/api/v1/signals/feed");
}

module.exports = {
  request,
  searchFunds,
  getFundDetail,
  getFundReport,
  getSignalFeed,
  DECISION_LABEL,
  DIRECTION_LABEL,
  isCloudMode
};
