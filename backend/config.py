# -*- encoding:utf-8 -*-
"""Backend configuration."""
import os

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(ROOT_DIR)
ABU_MASTER_DIR = os.environ.get("ABU_MASTER_DIR", os.path.join(PROJECT_ROOT, "abu-master"))
CACHE_DIR = os.environ.get("CACHE_DIR", os.path.join(ROOT_DIR, "cache"))
DB_PATH = os.path.join(CACHE_DIR, "fund_cache.db")

NAV_HISTORY_DAYS = 252
CACHE_TTL_SECONDS = 86400  # 24h

# 首页推荐基金池
HOT_FUND_CODES = [
    "110022",  # 易方达消费行业
    "000001",  # 华夏成长
    "161725",  # 招商中证白酒
    "005827",  # 易方达蓝筹精选
    "163406",  # 兴全合润
    "260108",  # 景顺长城新兴成长
]

DISCLAIMER = "本报告由量化模型自动生成，仅供参考，不构成投资建议。基金有风险，投资需谨慎。"

API_HOST = "0.0.0.0"
API_PORT = int(os.environ.get("PORT", os.environ.get("API_PORT", "8000")))

# 微信云托管服务名（与 cloudbaserc.json / 云函数中 X-WX-SERVICE 一致）
CLOUD_SERVICE_NAME = os.environ.get("CLOUD_SERVICE_NAME", "fund-api")
