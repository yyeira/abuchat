const cloud = require("wx-server-sdk");

cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });

const SERVICE = "fund-api";

async function callService(path, method = "GET", data = {}) {
  const res = await cloud.callContainer({
    path,
    method,
    header: {
      "X-WX-SERVICE": SERVICE,
      "content-type": "application/json"
    },
    data: method === "GET" ? data : undefined,
    body: method !== "GET" ? data : undefined
  });
  return res;
}

function parseBody(res) {
  if (!res) return null;
  const data = res.data;
  if (typeof data === "string") {
    try {
      return JSON.parse(data);
    } catch (e) {
      return { raw: data };
    }
  }
  return data;
}

function ensureOk(res) {
  const status = res.statusCode || res.status || 200;
  const body = parseBody(res);
  if (status >= 200 && status < 300) {
    return body;
  }
  const detail = (body && body.detail) || `请求失败(${status})`;
  throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
}

exports.main = async (event) => {
  const { action } = event || {};

  try {
    switch (action) {
      case "health": {
        const res = await callService("/api/v1/health", "GET");
        return { ok: true, data: ensureOk(res) };
      }
      case "search": {
        const q = encodeURIComponent(event.q || "");
        const limit = event.limit || 20;
        const res = await callService(`/api/v1/funds/search?q=${q}&limit=${limit}`, "GET");
        return { ok: true, data: ensureOk(res) };
      }
      case "detail": {
        const code = event.code;
        const res = await callService(`/api/v1/funds/${code}`, "GET");
        return { ok: true, data: ensureOk(res) };
      }
      case "report": {
        const code = event.code;
        const res = await callService(`/api/v1/funds/${code}/report`, "GET");
        return { ok: true, data: ensureOk(res) };
      }
      case "feed": {
        const res = await callService("/api/v1/signals/feed", "GET");
        return { ok: true, data: ensureOk(res) };
      }
      default:
        return { ok: false, error: `未知 action: ${action}` };
    }
  } catch (err) {
    console.error("fundApi error", action, err);
    return { ok: false, error: err.message || String(err) };
  }
};
