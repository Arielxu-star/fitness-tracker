# -*- coding: utf-8 -*-
"""
高德地图配置（JS API Key / 安全密钥）

配置持久化在数据卷的 config.json 中，与视觉识别配置共用一个文件，
读写时保留其它配置段，避免互相覆盖。
"""
import os
import json

DATA_DIR = os.environ.get("DATA_DIR") or "/app/data"
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")

DEFAULT_CONFIG = {
    "amap": {
        "key": "",
        "security_code": "",
        "enabled": False,
    }
}


def load_config():
    """加载配置，文件不存在则用默认；环境变量可覆盖"""
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))  # deep copy
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
            if isinstance(user_cfg, dict):
                for section, values in user_cfg.items():
                    if isinstance(values, dict):
                        cfg.setdefault(section, {}).update(values)
        except (json.JSONDecodeError, IOError):
            pass
    env_key = os.environ.get("AMAP_KEY")
    if env_key:
        cfg["amap"]["key"] = env_key
        cfg["amap"]["enabled"] = True
    env_sec = os.environ.get("AMAP_SECURITY_CODE")
    if env_sec:
        cfg["amap"]["security_code"] = env_sec
    return cfg


def save_config(cfg):
    """只更新 amap 段，保留文件中其它配置段"""
    merged = {}
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                merged = json.load(f)
        except (json.JSONDecodeError, IOError):
            merged = {}
    if not isinstance(merged, dict):
        merged = {}
    for section, values in cfg.items():
        if isinstance(values, dict):
            merged.setdefault(section, {}).update(values)
    os.makedirs(os.path.dirname(os.path.abspath(CONFIG_PATH)), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=4)
