# -*- coding: utf-8 -*-
"""
食物照片 AI 识别模块
支持: OpenAI 兼容 API (GPT-4o / 智谱 GLM-4V / Moonshot 等) / Gemini / Mock 模式
"""
import base64
import json
import os
import re
from datetime import datetime

import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 数据目录：优先 DATA_DIR 环境变量（生产挂载卷），回退到应用目录
DATA_DIR = os.environ.get("DATA_DIR") or BASE_DIR
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")


# ============================================================
# 配置管理
# ============================================================
DEFAULT_CONFIG = {
    "vision": {
        "provider": "openai",       # openai / gemini / mock
        "api_key": "",
        "api_base": "https://api.openai.com/v1",
        "model": "gpt-4o",
        "enabled": False,
    },
    "gemini": {
        "api_key": "",
        "model": "gemini-2.0-flash-exp",
        "enabled": False,
    },
    "recognition": {
        "max_tokens": 800,
        "language": "zh-CN",
    },
}


def load_config():
    """加载配置，文件不存在则用默认"""
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))  # deep copy
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
            for section, values in user_cfg.items():
                if isinstance(values, dict):
                    if section in cfg:
                        cfg[section].update(values)
                    else:
                        # 保留未知配置段（如 amap），避免保存时把其它模块的配置抹掉
                        cfg[section] = values
        except (json.JSONDecodeError, IOError):
            pass
    # 环境变量覆盖
    env_key = os.environ.get("VISION_API_KEY")
    if env_key:
        cfg["vision"]["api_key"] = env_key
        cfg["vision"]["enabled"] = True
    env_base = os.environ.get("VISION_API_BASE")
    if env_base:
        cfg["vision"]["api_base"] = env_base
    env_model = os.environ.get("VISION_MODEL")
    if env_model:
        cfg["vision"]["model"] = env_model
    return cfg


def save_config(cfg):
    """保存配置到文件（目录不存在则创建）"""
    os.makedirs(os.path.dirname(os.path.abspath(CONFIG_PATH)), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=4)


# ============================================================
# 识别 Prompt
# ============================================================
FOOD_RECOGNITION_PROMPT = """你是一个专业的注册营养师和食物识别助手。请仔细查看图片，识别其中所有的食物，并估算每份的热量和营养素。

请严格以如下 JSON 格式返回（不要包含任何其他文字或 markdown 代码块标记）：

{
    "foods": [
        {
            "name": "食物名称（中文）",
            "portion": "估算份量描述（如：约150g、1碗、1个）",
            "amount": 150,
            "unit": "g",
            "calories": 200,
            "protein": 15.0,
            "fat": 8.0,
            "carbs": 18.0,
            "confidence": 0.9
        }
    ],
    "total_calories": 200,
    "meal_type": "lunch",
    "notes": "其他说明（如烹饪方式、健康建议）"
}

要求：
1. 识别图片中所有可见的食物（包括主食、肉类、蔬菜、饮品、调料）
2. 估算要合理，参考中式常见份量
3. 如果有多种食物，每种都列出
4. 如果图片中没有食物，返回 {"foods": [], "total_calories": 0, "meal_type": "snack", "notes": "未识别到食物"}
5. meal_type 可选值：breakfast / lunch / dinner / snack
6. 只返回 JSON，不要有其他文字
"""


# ============================================================
# 图片编码
# ============================================================
def encode_image(image_path):
    """将图片编码为 base64"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def get_mime_type(image_path):
    """根据扩展名判断 MIME 类型"""
    ext = os.path.splitext(image_path)[1].lower()
    mime_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }
    return mime_map.get(ext, "image/jpeg")


# ============================================================
# 解析模型返回
# ============================================================
def parse_food_response(text):
    """从模型返回文本中提取 JSON"""
    if not text:
        return None

    # 尝试直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 尝试提取 ```json ... ``` 代码块
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 尝试提取第一个 { ... } 块
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return None


# ============================================================
# 识别主函数
# ============================================================
class VisionRecognizer:
    def __init__(self):
        self.config = load_config()

    def is_configured(self):
        """检查是否已配置可用"""
        v = self.config["vision"]
        g = self.config["gemini"]
        if v["enabled"] and v["api_key"]:
            return True
        if v["provider"] == "gemini" and g["enabled"] and g["api_key"]:
            return True
        return False

    def recognize(self, image_path):
        """
        识别食物照片
        返回: {
            "success": bool,
            "foods": [...],
            "total_calories": int,
            "meal_type": str,
            "notes": str,
            "provider": str,
            "error": str or None
        }
        """
        if not os.path.exists(image_path):
            return {"success": False, "error": "照片文件不存在", "foods": []}

        provider = self.config["vision"].get("provider", "openai")

        if provider == "mock" or not self.is_configured():
            return self._mock_recognize(image_path)
        elif provider == "gemini":
            return self._recognize_gemini(image_path)
        else:
            return self._recognize_openai(image_path)

    # ---------- OpenAI 兼容 ----------
    def _recognize_openai(self, image_path):
        cfg = self.config["vision"]
        api_key = cfg["api_key"]
        api_base = cfg["api_base"].rstrip("/")
        model = cfg["model"]
        max_tokens = self.config["recognition"].get("max_tokens", 800)

        image_b64 = encode_image(image_path)
        mime_type = get_mime_type(image_path)

        url = f"{api_base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": FOOD_RECOGNITION_PROMPT},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_b64}"
                            },
                        },
                    ],
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0.3,
        }

        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=60)
            if resp.status_code != 200:
                return {
                    "success": False,
                    "error": f"API 错误 {resp.status_code}: {resp.text[:200]}",
                    "foods": [],
                }
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            parsed = parse_food_response(content)
            if parsed is None:
                return {
                    "success": False,
                    "error": "无法解析模型返回",
                    "foods": [],
                    "raw": content[:500],
                }
            parsed["success"] = True
            parsed["provider"] = "openai"
            return parsed
        except requests.exceptions.Timeout:
            return {"success": False, "error": "API 请求超时", "foods": []}
        except Exception as e:
            return {"success": False, "error": f"请求异常: {str(e)}", "foods": []}

    # ---------- Gemini ----------
    def _recognize_gemini(self, image_path):
        cfg = self.config["gemini"]
        api_key = cfg["api_key"]
        model = cfg["model"]

        image_b64 = encode_image(image_path)
        mime_type = get_mime_type(image_path)

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": FOOD_RECOGNITION_PROMPT},
                        {
                            "inline_data": {
                                "mime_type": mime_type,
                                "data": image_b64,
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {
                "maxOutputTokens": self.config["recognition"].get("max_tokens", 800),
                "temperature": 0.3,
            },
        }

        try:
            resp = requests.post(url, json=payload, timeout=60)
            if resp.status_code != 200:
                return {
                    "success": False,
                    "error": f"Gemini API 错误 {resp.status_code}: {resp.text[:200]}",
                    "foods": [],
                }
            data = resp.json()
            content = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = parse_food_response(content)
            if parsed is None:
                return {
                    "success": False,
                    "error": "无法解析模型返回",
                    "foods": [],
                    "raw": content[:500],
                }
            parsed["success"] = True
            parsed["provider"] = "gemini"
            return parsed
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Gemini API 请求超时", "foods": []}
        except Exception as e:
            return {"success": False, "error": f"请求异常: {str(e)}", "foods": []}

    # ---------- Mock 模式（测试用）----------
    def _mock_recognize(self, image_path):
        """模拟识别结果，用于测试"""
        return {
            "success": True,
            "provider": "mock",
            "foods": [
                {
                    "name": "示例：鸡胸肉",
                    "portion": "约150g",
                    "amount": 150,
                    "unit": "g",
                    "calories": 199,
                    "protein": 36.0,
                    "fat": 3.0,
                    "carbs": 0,
                    "confidence": 0.85,
                },
                {
                    "name": "示例：米饭",
                    "portion": "约1碗(150g)",
                    "amount": 150,
                    "unit": "g",
                    "calories": 174,
                    "protein": 3.9,
                    "fat": 0.5,
                    "carbs": 38.9,
                    "confidence": 0.9,
                },
            ],
            "total_calories": 373,
            "meal_type": "lunch",
            "notes": "⚠️ 当前为 Mock 模式，请在设置中配置真实 API Key",
        }


# ============================================================
# 便捷函数
# ============================================================
_recognizer = None


def get_recognizer():
    global _recognizer
    if _recognizer is None:
        _recognizer = VisionRecognizer()
    return _recognizer


def recognize_food_photo(image_path):
    """识别食物照片的便捷函数"""
    return get_recognizer().recognize(image_path)


if __name__ == "__main__":
    # 测试
    import sys
    recognizer = VisionRecognizer()
    print("配置状态:", "已配置" if recognizer.is_configured() else "未配置")
    print("Provider:", recognizer.config["vision"]["provider"])
    if len(sys.argv) > 1:
        result = recognizer.recognize(sys.argv[1])
        print(json.dumps(result, ensure_ascii=False, indent=2))
