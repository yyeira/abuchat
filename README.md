# 基金量化策略决策微信小程序

基于 [abu-master](abu-master/) 量化引擎，为开放式公募基金生成策略决策研报。

**架构：微信云开发**
- 小程序 → **云函数 `fundApi`** → **云托管 `fund-api`**（Python FastAPI + abupy）
- 无需自建服务器、无需配置 request 合法域名

## 项目结构

```
abuchat/
├── abu-master/                 # 阿布量化引擎
├── backend/                    # Python API（部署到云托管）
├── Dockerfile                  # 云托管容器构建
└── miniprogram/                # 微信小程序
    ├── cloudfunctions/fundApi/ # 云函数 API 网关
    ├── config/cloud.js         # 云开发环境配置
    └── cloudbaserc.json        # 云开发部署配置
```

---

## 一、开通微信云开发

1. 用微信开发者工具打开 **`miniprogram/`** 目录
2. 点击工具栏 **「云开发」** → 开通云开发环境
3. 记录环境 ID（如 `cloud1-abc123`）
4. 编辑 [`miniprogram/config/cloud.js`](miniprogram/config/cloud.js)：

```javascript
module.exports = {
  cloudEnvId: "cloud1-你的环境ID",  // 必填
  cloudService: "fund-api",
  cloudFunction: "fundApi",
  mode: "cloud",                    // cloud=云服务 | local=本地后端
  localBaseUrl: "http://127.0.0.1:8000"
};
```

5. 修改 [`miniprogram/project.config.json`](miniprogram/project.config.json) 中的 `appid` 为你的小程序 AppID

---

## 二、部署云托管（Python 后端）

云托管运行量化 API，包含 abupy、AKShare 等依赖。

### 方式 A：微信开发者工具（推荐）

1. 云开发控制台 → **云托管** → 新建服务，名称 **`fund-api`**
2. 选择「从 Dockerfile 部署」，Dockerfile 路径选项目根目录 [`Dockerfile`](Dockerfile)
3. 端口 **80**，内存建议 **1GB+**（量化计算需要）
4. 等待构建部署完成

### 方式 B：CLI

```bash
# 安装 CloudBase CLI
npm i -g @cloudbase/cli

# 登录并部署（需先填写 cloudbaserc.json 的 envId）
tcb login
cd miniprogram
tcb cloudrun deploy -e cloud1-你的环境ID
```

### 验证云托管

云开发控制台 → 云托管 → fund-api → 访问地址，测试：

```
GET /api/v1/health
GET /api/v1/funds/110022/report
```

---

## 三、部署云函数

1. 在微信开发者工具中，右键 `cloudfunctions/fundApi` → **上传并部署：云端安装依赖**
2. 云函数 `fundApi` 会将小程序请求转发至云托管 `fund-api`

云函数 action 说明：

| action | 说明 |
|--------|------|
| `feed` | 首页信号流 |
| `search` | 搜索基金 `{ q, limit }` |
| `detail` | 基金详情 `{ code }` |
| `report` | 策略研报 `{ code }` |
| `health` | 健康检查 |

---

## 四、本地调试（可选）

若暂未部署云托管，可本地启动后端并用 `local` 模式：

```bash
cd backend
pip install -r requirements.txt
python3 main.py
```

`config/cloud.js` 中设置：

```javascript
mode: "local",
localBaseUrl: "http://127.0.0.1:8000"
```

真机调试时 `localBaseUrl` 改为电脑局域网 IP。

---

## 五、发布小程序

1. 确认 `config/cloud.js` 中 `mode: "cloud"` 且 `cloudEnvId` 已填写
2. 确认云函数、云托管均已部署成功
3. 微信开发者工具 → **上传** → 公众平台 **提交审核** → **发布**

### 云服务优势（vs 自建服务器）

- 免备案域名配置（走云开发内网）
- 免 HTTPS 证书维护
- 按量计费，初期成本低
- 云函数自动扩缩容

### 审核说明建议

> 本小程序为基金量化策略参考工具，基于 abu 量化模型生成研报，不提供交易、开户、荐股承诺。所有页面含免责声明。

---

## API 接口（云托管内部）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/health` | 健康检查 |
| GET | `/api/v1/funds/search?q=` | 搜索基金 |
| GET | `/api/v1/funds/{code}` | 基金信息 |
| GET | `/api/v1/funds/{code}/report` | 策略决策研报 |
| GET | `/api/v1/signals/feed` | 首页信号流 |

---

## 技术说明

- 净值数据：AKShare
- 量化引擎：abupy（AbuUpDownTrend、AbuFactorBuyBreak、均线、ATR）
- 缓存：SQLite（云托管容器 `/tmp/fund-cache`）
- UMP 风控：规则化拦截（波动、趋势角度、回撤）
