# -*- coding: utf-8 -*-
"""
减脂减重计划工具 - Flask 后端（多用户版）
"""
import os
import re
import json
import functools
from datetime import date, datetime, timedelta
from flask import (
    Flask, request, jsonify, render_template, send_from_directory,
    session, redirect, url_for
)
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

from database import (
    init_db, get_conn, query, query_one, execute,
    search_foods, search_exercises, get_daily_summary,
    get_user_by_username, get_user_by_id, create_user, update_last_login,
    get_profile_by_user, update_profile,
    add_buddy, get_buddies, remove_buddy, get_buddy_logs, get_buddy_summary,
    get_love_calendar, save_love_calendar,
    get_map_markers, add_map_marker, update_map_marker, get_map_marker,
    delete_map_marker, get_period_logs
)
from recommender import (generate_daily_plan, get_phase_info, PHASE_NAMES,
                         calc_bmr, calc_tdee, calc_metabolism)
from vision_recognition import get_recognizer, load_config as load_vision_config, save_config as save_vision_config
from map_config import load_config as load_map_config, save_config as save_map_config
from preference_engine import get_engine as get_preference_engine

app = Flask(__name__)
# 固定密钥：gunicorn 多 worker 各自 os.urandom 会导致 session 签名不一致，
# 表现为登录后部分请求 401、页面反复闪退回登录页。优先读环境变量，回退到固定值。
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or "haohao-life-fixed-secret-key-v1"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 上传目录：优先读环境变量 UPLOAD_DIR（与数据库同卷持久化）
UPLOAD_DIR = os.environ.get("UPLOAD_DIR") or os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ============================================================
# 认证辅助
# ============================================================
def get_current_user_id():
    """获取当前登录用户 ID，未登录返回 None"""
    return session.get("user_id")


def get_current_user():
    """获取当前登录用户完整信息"""
    uid = get_current_user_id()
    if not uid:
        return None
    return get_user_by_id(uid)


def login_required(f):
    """登录验证装饰器"""
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if not get_current_user_id():
            return json_response({"error": "请先登录", "need_auth": True}, 401)
        return f(*args, **kwargs)
    return decorated


def get_profile(user_id=None):
    """获取用户档案"""
    if user_id is None:
        user_id = get_current_user_id()
    if not user_id:
        return None
    return get_profile_by_user(user_id)


def json_response(data, status=200):
    return app.response_class(
        response=json.dumps(data, ensure_ascii=False, default=str),
        status=status,
        mimetype="application/json"
    )


# ============================================================
# 输入校验辅助
# ============================================================
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def is_valid_date(value):
    """校验 YYYY-MM-DD 是否为真实存在的日期"""
    if not isinstance(value, str) or not DATE_RE.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def bad_date(field="日期"):
    return json_response({"error": f"{field}格式错误，应为 YYYY-MM-DD"}, 400)


def to_float(value, default=None):
    """安全转 float，失败返回 default"""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def clamp(value, low, high, default):
    """把数值限制在 [low, high]，非法则返回 default"""
    v = to_float(value)
    if v is None:
        return default
    return max(low, min(high, v))


def _clamp_hours(value):
    """睡眠时长：0-24 小时，非法则 None"""
    v = to_float(value)
    if v is None:
        return None
    return round(max(0, min(24, v)), 1)


# profile 数值字段的合理区间（防止极端/恶意输入）
PROFILE_LIMITS = {
    "age": (10, 100),
    "height_cm": (100, 230),
    "weight_kg": (25, 300),
    "body_fat_pct": (3, 70),
    "waist_cm": (40, 200),
    "thigh_cm": (25, 120),
    "calf_cm": (15, 100),
    "target_body_fat_pct": (5, 60),
    "target_waist_cm": (40, 200),
    "target_thigh_cm": (25, 120),
    "target_calf_cm": (15, 100),
    "cycle_length": (14, 60),
    "period_length": (1, 20),
    "activity_level": (1.0, 2.5),
    "tdee": (800, 6000),
}


# ============================================================
# 页面路由
# ============================================================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login")
def login_page():
    return render_template("login.html")


# ============================================================
# 认证 API
# ============================================================
@app.route("/api/register", methods=["POST"])
def register_api():
    """用户注册"""
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    email = (data.get("email") or "").strip() or None
    display_name = (data.get("display_name") or "").strip() or None
    gender = data.get("gender", "female")

    if not username or not password:
        return json_response({"error": "用户名和密码不能为空"}, 400)
    if len(username) < 2 or len(username) > 20:
        return json_response({"error": "用户名长度需在 2-20 个字符之间"}, 400)
    if len(password) < 6:
        return json_response({"error": "密码长度至少 6 位"}, 400)

    # 检查用户名是否已存在
    if get_user_by_username(username):
        return json_response({"error": "用户名已存在"}, 409)
    # 邮箱唯一性（如果填了）
    if email:
        if query_one("SELECT id FROM users WHERE email=?", (email,)):
            return json_response({"error": "邮箱已被注册"}, 409)
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            return json_response({"error": "邮箱格式不正确"}, 400)
    if gender not in ("female", "male"):
        return json_response({"error": "性别只能是 female 或 male"}, 400)

    password_hash = generate_password_hash(password)
    try:
        user_id = create_user(username, email, password_hash, display_name, gender)
    except Exception as e:
        return json_response({"error": f"注册失败: {str(e)}"}, 500)

    # 自动登录（清空旧会话，防止会话固定）
    session.clear()
    session["user_id"] = user_id
    session.permanent = True

    user = get_user_by_id(user_id)
    return json_response({
        "success": True,
        "message": "注册成功",
        "data": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user["display_name"],
            "avatar_emoji": user["avatar_emoji"],
            "gender": user["gender"],
        }
    })


@app.route("/api/login", methods=["POST"])
def login_api():
    """用户登录"""
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return json_response({"error": "请输入用户名和密码"}, 400)

    user = get_user_by_username(username)
    if not user or not check_password_hash(user["password_hash"], password):
        return json_response({"error": "用户名或密码错误"}, 401)

    # 重新生成会话，防止会话固定
    session.clear()
    session["user_id"] = user["id"]
    session.permanent = True
    update_last_login(user["id"])

    return json_response({
        "success": True,
        "message": "登录成功",
        "data": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user["display_name"],
            "avatar_emoji": user["avatar_emoji"],
            "gender": user["gender"],
        }
    })


@app.route("/api/logout", methods=["POST"])
def logout_api():
    """用户登出"""
    session.clear()
    return json_response({"success": True, "message": "已登出"})


@app.route("/api/me", methods=["GET"])
def me_api():
    """获取当前登录用户信息"""
    user = get_current_user()
    if not user:
        return json_response({"success": False, "data": None, "logged_in": False})
    return json_response({
        "success": True,
        "logged_in": True,
        "data": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user["display_name"],
            "avatar_emoji": user["avatar_emoji"],
            "gender": user["gender"],
            "created_at": user["created_at"],
        }
    })


# ============================================================
# 档案 API
# ============================================================
@app.route("/api/profile", methods=["GET"])
@login_required
def get_profile_api():
    p = get_profile()
    if not p:
        return json_response({"error": "未找到档案"}, 404)
    # 追加由个人信息推算的代谢数据（基础代谢 / 每日总消耗 / 目标代谢）
    data = dict(p)
    data["bmr"] = calc_bmr(p)
    data["tdee_computed"] = calc_tdee(p)
    metabolism = calc_metabolism(p)
    data["target_calories"] = metabolism["target_calories"]
    data["deficit"] = metabolism["deficit"]
    return json_response({"success": True, "data": data})


@app.route("/api/profile", methods=["PUT"])
@login_required
def update_profile_api():
    data = request.get_json()
    if not data:
        return json_response({"error": "无数据"}, 400)

    allowed_fields = [
        "name", "gender", "age", "height_cm", "weight_kg", "body_fat_pct",
        "waist_cm", "thigh_cm", "calf_cm", "target_body_fat_pct",
        "target_waist_cm", "target_thigh_cm", "target_calf_cm",
        "cycle_length", "period_length", "last_period_start", "activity_level", "tdee"
    ]
    updates = {k: v for k, v in data.items() if k in allowed_fields}
    if not updates:
        return json_response({"error": "无有效字段"}, 400)

    # 数值字段：非法值拒绝，避免写入 NULL/极端值
    cleaned = {}
    for key, value in updates.items():
        if key in PROFILE_LIMITS:
            if value is None or to_float(value) is None:
                return json_response({"error": f"{key} 必须是数字"}, 400)
            low, high = PROFILE_LIMITS[key]
            cleaned[key] = clamp(value, low, high, low)
        elif key == "gender":
            if value not in ("female", "male"):
                return json_response({"error": "性别只能是 female 或 male"}, 400)
            cleaned[key] = value
        elif key == "last_period_start":
            if value in (None, ""):
                cleaned[key] = None
            elif not is_valid_date(value):
                return bad_date("上次月经日期")
            else:
                cleaned[key] = value
        elif key == "name":
            cleaned[key] = (value or "").strip()[:30]
        else:
            cleaned[key] = value

    if not cleaned:
        return json_response({"error": "无有效字段"}, 400)

    update_profile(get_current_user_id(), cleaned)
    return json_response({"success": True, "message": "档案已更新"})


# ============================================================
# 每日方案 API
# ============================================================
@app.route("/api/plan", methods=["GET"])
@login_required
def get_plan_api():
    target_date = request.args.get("date")
    if target_date:
        try:
            datetime.strptime(target_date, "%Y-%m-%d")
        except ValueError:
            return json_response({"error": "日期格式错误"}, 400)
    else:
        target_date = date.today()

    plan = generate_daily_plan(target_date, user_id=get_current_user_id())
    if "error" in plan:
        return json_response(plan, 404)
    return json_response({"success": True, "data": plan})


@app.route("/api/phase", methods=["GET"])
@login_required
def get_phase_api():
    target_date = request.args.get("date") or date.today().isoformat()
    if not is_valid_date(target_date):
        return bad_date()
    try:
        target_date = datetime.strptime(target_date, "%Y-%m-%d").date()
    except ValueError:
        return bad_date()
    profile = get_profile()
    info = get_phase_info(target_date, profile)
    return json_response({"success": True, "data": info})


# ============================================================
# 食物搜索 & 记录 API
# ============================================================
@app.route("/api/foods/search", methods=["GET"])
def search_foods_api():
    keyword = request.args.get("q", "").strip()
    if not keyword:
        return json_response({"success": True, "data": []})
    results = search_foods(keyword, limit=20)
    return json_response({"success": True, "data": results})


@app.route("/api/foods/all", methods=["GET"])
def get_all_foods_api():
    category = request.args.get("category")
    if category:
        foods = query("SELECT * FROM foods WHERE category=? ORDER BY name", (category,))
    else:
        foods = query("SELECT * FROM foods ORDER BY category, name")
    return json_response({"success": True, "data": foods})


@app.route("/api/food-logs", methods=["GET"])
@login_required
def get_food_logs_api():
    target_date = request.args.get("date") or date.today().isoformat()
    if not is_valid_date(target_date):
        return bad_date()
    logs = query(
        "SELECT * FROM food_logs WHERE date=? AND user_id=? ORDER BY created_at DESC",
        (target_date, get_current_user_id())
    )
    return json_response({"success": True, "data": logs})


@app.route("/api/food-logs", methods=["POST"])
@login_required
def add_food_log_api():
    data = request.get_json()
    if not data:
        return json_response({"error": "无数据"}, 400)

    food_name = (data.get("food_name") or "").strip()
    if not food_name:
        return json_response({"error": "缺少食物名称"}, 400)
    if len(food_name) > 50:
        return json_response({"error": "食物名称过长（最多 50 字）"}, 400)

    target_date = data.get("date") or date.today().isoformat()
    if not is_valid_date(target_date):
        return bad_date()
    amount = to_float(data.get("amount"), 100)
    if amount is None or amount <= 0 or amount > 100000:
        return json_response({"error": "数量必须大于 0"}, 400)
    unit = (data.get("unit") or "g").strip()[:10] or "g"
    meal_type = data.get("meal_type", "snack")
    if meal_type not in ("breakfast", "lunch", "dinner", "snack"):
        return json_response({"error": "无效的餐次"}, 400)
    notes = (data.get("notes") or "").strip()[:200]

    # 查找食物库
    food = query_one("SELECT * FROM foods WHERE name=?", (food_name,))
    if food:
        base_amount = food["amount"] or 100
        ratio = amount / base_amount if base_amount else 1
        # 食物库字段可能为 NULL，逐个容错
        def _nut(field):
            v = to_float(food.get(field))
            return round(v * ratio, 1) if v is not None else 0
        kcal = _nut("kcal")
        protein = _nut("protein")
        fat = _nut("fat")
        carbs = _nut("carbs")
    else:
        kcal = clamp(to_float(data.get("kcal"), 0), 0, 5000, 0)
        protein = clamp(to_float(data.get("protein"), 0), 0, 500, 0)
        fat = clamp(to_float(data.get("fat"), 0), 0, 300, 0)
        carbs = clamp(to_float(data.get("carbs"), 0), 0, 1000, 0)

    log_id = execute(
        """INSERT INTO food_logs
           (user_id, date, food_name, amount, unit, kcal, protein, fat, carbs, meal_type, notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (get_current_user_id(), target_date, food_name, amount, unit,
         kcal, protein, fat, carbs, meal_type, notes)
    )

    return json_response({
        "success": True,
        "message": "记录成功",
        "data": {"id": log_id, "kcal": kcal, "protein": protein, "fat": fat, "carbs": carbs}
    })


@app.route("/api/food-logs/<int:log_id>", methods=["DELETE"])
@login_required
def delete_food_log_api(log_id):
    # 只能删除自己的记录
    log = query_one("SELECT user_id FROM food_logs WHERE id=?", (log_id,))
    if not log or log["user_id"] != get_current_user_id():
        return json_response({"error": "无权操作"}, 403)
    execute("DELETE FROM food_logs WHERE id=?", (log_id,))
    return json_response({"success": True, "message": "已删除"})


@app.route("/api/food-logs/<int:log_id>", methods=["PUT"])
@login_required
def update_food_log_api(log_id):
    log = query_one("SELECT * FROM food_logs WHERE id=?", (log_id,))
    if not log or log["user_id"] != get_current_user_id():
        return json_response({"error": "无权操作"}, 403)

    data = request.get_json()
    if not data:
        return json_response({"error": "无数据"}, 400)

    food_name = (data.get("food_name") or log["food_name"] or "").strip()
    if not food_name:
        return json_response({"error": "缺少食物名称"}, 400)
    if len(food_name) > 50:
        return json_response({"error": "食物名称过长（最多 50 字）"}, 400)

    target_date = data.get("date") or log["date"]
    if not is_valid_date(target_date):
        return bad_date()
    amount = to_float(data.get("amount"), log["amount"])
    if amount is None or amount <= 0 or amount > 100000:
        return json_response({"error": "数量必须大于 0"}, 400)
    unit = (data.get("unit") or log["unit"] or "g").strip()[:10] or "g"
    meal_type = data.get("meal_type") or log["meal_type"]
    if meal_type not in ("breakfast", "lunch", "dinner", "snack"):
        return json_response({"error": "无效的餐次"}, 400)
    notes = (data.get("notes") if "notes" in data else log["notes"]) or ""
    notes = notes.strip()[:200]

    # 命中食物库时按克数比例重算营养（与新增逻辑一致）
    food = query_one("SELECT * FROM foods WHERE name=?", (food_name,))
    if food:
        base_amount = food["amount"] or 100
        ratio = amount / base_amount if base_amount else 1

        def _nut(field):
            v = to_float(food.get(field))
            return round(v * ratio, 1) if v is not None else 0

        kcal = _nut("kcal")
        protein = _nut("protein")
        fat = _nut("fat")
        carbs = _nut("carbs")
    else:
        kcal = clamp(to_float(data.get("kcal"), log["kcal"]), 0, 5000, 0)
        protein = clamp(to_float(data.get("protein"), log["protein"]), 0, 500, 0)
        fat = clamp(to_float(data.get("fat"), log["fat"]), 0, 300, 0)
        carbs = clamp(to_float(data.get("carbs"), log["carbs"]), 0, 1000, 0)

    execute(
        """UPDATE food_logs
           SET date=?, food_name=?, amount=?, unit=?, kcal=?, protein=?,
               fat=?, carbs=?, meal_type=?, notes=?, updated_at=CURRENT_TIMESTAMP
           WHERE id=?""",
        (target_date, food_name, amount, unit, kcal, protein, fat, carbs,
         meal_type, notes, log_id)
    )

    return json_response({
        "success": True,
        "message": "已更新",
        "data": {"id": log_id, "kcal": kcal, "protein": protein,
                  "fat": fat, "carbs": carbs}
    })


# ============================================================
# 运动搜索 & 记录 API
# ============================================================
@app.route("/api/exercises/search", methods=["GET"])
def search_exercises_api():
    keyword = request.args.get("q", "").strip()
    if not keyword:
        results = query("SELECT * FROM exercises ORDER BY category, name")
    else:
        results = search_exercises(keyword, limit=20)
    return json_response({"success": True, "data": results})


@app.route("/api/exercises/all", methods=["GET"])
def get_all_exercises_api():
    category = request.args.get("category")
    if category:
        exercises = query("SELECT * FROM exercises WHERE category=? ORDER BY name", (category,))
    else:
        exercises = query("SELECT * FROM exercises ORDER BY category, name")
    return json_response({"success": True, "data": exercises})


@app.route("/api/exercise-logs", methods=["GET"])
@login_required
def get_exercise_logs_api():
    target_date = request.args.get("date") or date.today().isoformat()
    if not is_valid_date(target_date):
        return bad_date()
    logs = query(
        "SELECT * FROM exercise_logs WHERE date=? AND user_id=? ORDER BY created_at DESC",
        (target_date, get_current_user_id())
    )
    return json_response({"success": True, "data": logs})


@app.route("/api/exercise-logs", methods=["POST"])
@login_required
def add_exercise_log_api():
    data = request.get_json()
    if not data:
        return json_response({"error": "无数据"}, 400)

    exercise_name = (data.get("exercise_name") or "").strip()
    if not exercise_name:
        return json_response({"error": "缺少运动名称"}, 400)
    if len(exercise_name) > 50:
        return json_response({"error": "运动名称过长（最多 50 字）"}, 400)

    target_date = data.get("date") or date.today().isoformat()
    if not is_valid_date(target_date):
        return bad_date()
    duration_min = to_float(data.get("duration_min"), 30)
    if duration_min is None or duration_min <= 0 or duration_min > 1440:
        return json_response({"error": "运动时长必须大于 0 且不超过 1440 分钟"}, 400)
    intensity = data.get("intensity", "medium")
    if intensity not in ("low", "medium", "high"):
        return json_response({"error": "无效的运动强度"}, 400)
    notes = (data.get("notes") or "").strip()[:200]

    profile = get_profile()
    weight = to_float(profile.get("weight_kg"), 52) if profile else 52
    if weight is None or weight <= 0:
        weight = 52

    # 查找运动库
    ex = query_one("SELECT * FROM exercises WHERE name=?", (exercise_name,))
    if ex:
        met = to_float(ex.get("met"), 5.0)
        if met is None or met <= 0:
            met = 5.0
    else:
        met = clamp(to_float(data.get("met"), 5.0), 1.0, 20.0, 5.0)

    # 强度修正
    intensity_factor = {"low": 0.85, "medium": 1.0, "high": 1.15}.get(intensity, 1.0)
    calories_burned = round(met * intensity_factor * weight * (duration_min / 60), 1)

    log_id = execute(
        """INSERT INTO exercise_logs
           (user_id, date, exercise_name, duration_min, calories_burned, intensity, notes)
           VALUES (?,?,?,?,?,?,?)""",
        (get_current_user_id(), target_date, exercise_name, duration_min,
         calories_burned, intensity, notes)
    )

    return json_response({
        "success": True,
        "message": "记录成功",
        "data": {"id": log_id, "calories_burned": calories_burned}
    })


@app.route("/api/exercise-logs/<int:log_id>", methods=["DELETE"])
@login_required
def delete_exercise_log_api(log_id):
    log = query_one("SELECT user_id FROM exercise_logs WHERE id=?", (log_id,))
    if not log or log["user_id"] != get_current_user_id():
        return json_response({"error": "无权操作"}, 403)
    execute("DELETE FROM exercise_logs WHERE id=?", (log_id,))
    return json_response({"success": True, "message": "已删除"})


@app.route("/api/exercise-logs/<int:log_id>", methods=["PUT"])
@login_required
def update_exercise_log_api(log_id):
    log = query_one("SELECT * FROM exercise_logs WHERE id=?", (log_id,))
    if not log or log["user_id"] != get_current_user_id():
        return json_response({"error": "无权操作"}, 403)

    data = request.get_json()
    if not data:
        return json_response({"error": "无数据"}, 400)

    exercise_name = (data.get("exercise_name") or log["exercise_name"] or "").strip()
    if not exercise_name:
        return json_response({"error": "缺少运动名称"}, 400)
    if len(exercise_name) > 50:
        return json_response({"error": "运动名称过长（最多 50 字）"}, 400)

    target_date = data.get("date") or log["date"]
    if not is_valid_date(target_date):
        return bad_date()
    duration_min = to_float(data.get("duration_min"), log["duration_min"])
    if duration_min is None or duration_min <= 0 or duration_min > 1440:
        return json_response({"error": "运动时长必须大于 0 且不超过 1440 分钟"}, 400)
    intensity = data.get("intensity") or log["intensity"] or "medium"
    if intensity not in ("low", "medium", "high"):
        return json_response({"error": "无效的运动强度"}, 400)
    notes = (data.get("notes") if "notes" in data else log["notes"]) or ""
    notes = notes.strip()[:200]

    # 按运动库/体重重算消耗（与新增逻辑一致）
    profile = get_profile()
    weight = to_float(profile.get("weight_kg"), 52) if profile else 52
    if weight is None or weight <= 0:
        weight = 52

    ex = query_one("SELECT * FROM exercises WHERE name=?", (exercise_name,))
    if ex:
        met = to_float(ex.get("met"), 5.0)
        if met is None or met <= 0:
            met = 5.0
    else:
        met = clamp(to_float(data.get("met"), log.get("met") or 5.0), 1.0, 20.0, 5.0)

    intensity_factor = {"low": 0.85, "medium": 1.0, "high": 1.15}.get(intensity, 1.0)
    calories_burned = round(met * intensity_factor * weight * (duration_min / 60), 1)

    execute(
        """UPDATE exercise_logs
           SET date=?, exercise_name=?, duration_min=?, calories_burned=?,
               intensity=?, notes=?, updated_at=CURRENT_TIMESTAMP
           WHERE id=?""",
        (target_date, exercise_name, duration_min, calories_burned,
         intensity, notes, log_id)
    )

    return json_response({
        "success": True,
        "message": "已更新",
        "data": {"id": log_id, "calories_burned": calories_burned}
    })


# ============================================================
# 每日汇总 API
# ============================================================
@app.route("/api/daily-summary", methods=["GET"])
@login_required
def get_daily_summary_api():
    target_date = request.args.get("date") or date.today().isoformat()
    if not is_valid_date(target_date):
        return bad_date()
    summary = get_daily_summary(target_date, get_current_user_id())

    plan = generate_daily_plan(target_date, user_id=get_current_user_id())
    target_cal = plan["diet"]["calorie_target"] if "diet" in plan else 1500

    intake = summary["intake"]
    burned = summary["exercise"]["total_burned"]

    return json_response({
        "success": True,
        "data": {
            "date": target_date,
            "target_calories": target_cal,
            "intake_kcal": intake["total_kcal"],
            "burned_kcal": burned,
            "net_kcal": intake["total_kcal"] - burned,
            "protein": intake["total_protein"],
            "fat": intake["total_fat"],
            "carbs": intake["total_carbs"],
            "remaining": target_cal - intake["total_kcal"],
            "exercise_min": summary["exercise"]["total_min"],
        }
    })


# ============================================================
# 历史记录 API
# ============================================================
@app.route("/api/history", methods=["GET"])
@login_required
def get_history_api():
    days = to_float(request.args.get("days"))
    if days is None:
        return json_response({"error": "days 必须是数字"}, 400)
    days = int(clamp(days, 1, 365, 7))
    start_date = (date.today() - timedelta(days=days - 1)).isoformat()
    uid = get_current_user_id()

    rows = query(
        """SELECT f.date,
                  COALESCE(SUM(f.kcal),0) AS intake_kcal,
                  COALESCE(SUM(f.protein),0) AS protein,
                  COALESCE(SUM(f.fat),0) AS fat,
                  COALESCE(SUM(f.carbs),0) AS carbs
           FROM food_logs f
           WHERE f.date >= ? AND f.user_id = ?
           GROUP BY f.date
           ORDER BY f.date""",
        (start_date, uid)
    )

    ex_rows = query(
        """SELECT date, COALESCE(SUM(calories_burned),0) AS burned_kcal,
                  COALESCE(SUM(duration_min),0) AS exercise_min
           FROM exercise_logs
           WHERE date >= ? AND user_id = ?
           GROUP BY date
           ORDER BY date""",
        (start_date, uid)
    )

    ex_map = {r["date"]: r for r in ex_rows}

    result = []
    for r in rows:
        ex = ex_map.get(r["date"], {})
        result.append({
            "date": r["date"],
            "intake_kcal": r["intake_kcal"],
            "burned_kcal": ex.get("burned_kcal", 0),
            "exercise_min": ex.get("exercise_min", 0),
            "protein": r["protein"],
            "fat": r["fat"],
            "carbs": r["carbs"],
            "net_kcal": r["intake_kcal"] - ex.get("burned_kcal", 0),
        })

    return json_response({"success": True, "data": result})


# ============================================================
# 体重/围度 API
# ============================================================
@app.route("/api/body-logs", methods=["GET"])
@login_required
def get_body_logs_api():
    logs = query(
        "SELECT * FROM body_logs WHERE user_id=? ORDER BY date DESC LIMIT 30",
        (get_current_user_id(),)
    )
    return json_response({"success": True, "data": logs})


@app.route("/api/body-logs", methods=["POST"])
@login_required
def add_body_log_api():
    data = request.get_json()
    if not data:
        return json_response({"error": "无数据"}, 400)

    uid = get_current_user_id()
    target_date = data.get("date") or date.today().isoformat()
    if not is_valid_date(target_date):
        return bad_date()

    # 各围度/体重均为可选，但填了就必须是合理数值
    body_limits = {
        "weight_kg": (25, 300), "body_fat_pct": (3, 70), "waist_cm": (40, 200),
        "thigh_cm": (25, 120), "calf_cm": (15, 100),
    }
    body_values = {}
    for field, (low, high) in body_limits.items():
        raw = data.get(field)
        if raw in (None, ""):
            body_values[field] = None
            continue
        v = to_float(raw)
        if v is None or v <= 0:
            return json_response({"error": f"{field} 必须是大于 0 的数字"}, 400)
        body_values[field] = clamp(v, low, high, low)

    # 至少填一项才有意义
    if all(v is None for v in body_values.values()):
        return json_response({"error": "请至少填写一项身体数据"}, 400)

    execute(
        """INSERT INTO body_logs (user_id, date, weight_kg, body_fat_pct, waist_cm, thigh_cm, calf_cm)
           VALUES (?,?,?,?,?,?,?)""",
        (uid, target_date, body_values["weight_kg"], body_values["body_fat_pct"],
         body_values["waist_cm"], body_values["thigh_cm"], body_values["calf_cm"])
    )

    # 同步更新 profile 最新值
    updates = {}
    for field in ["weight_kg", "body_fat_pct", "waist_cm", "thigh_cm", "calf_cm"]:
        if body_values.get(field) is not None:
            updates[field] = body_values[field]
    if updates:
        update_profile(uid, updates)

    return json_response({"success": True, "message": "记录成功"})


# ============================================================
# 每日反馈 API
# ============================================================
@app.route("/api/feedback", methods=["GET"])
@login_required
def get_feedback_api():
    target_date = request.args.get("date") or date.today().isoformat()
    if not is_valid_date(target_date):
        return bad_date()
    fb = query_one(
        "SELECT * FROM daily_feedback WHERE date=? AND user_id=?",
        (target_date, get_current_user_id())
    )
    return json_response({"success": True, "data": fb})


@app.route("/api/feedback", methods=["POST"])
@login_required
def add_feedback_api():
    data = request.get_json()
    if not data:
        return json_response({"error": "无数据"}, 400)

    uid = get_current_user_id()
    target_date = data.get("date") or date.today().isoformat()
    if not is_valid_date(target_date):
        return bad_date()

    # 各评分字段限制在 1-5，非法则丢弃
    def _level(key):
        v = to_float(data.get(key))
        return int(clamp(v, 1, 5, 1)) if v is not None else None

    existing = query_one(
        "SELECT id FROM daily_feedback WHERE date=? AND user_id=?",
        (target_date, uid)
    )
    if existing:
        execute(
            """UPDATE daily_feedback SET hunger_level=?, energy_level=?, mood_level=?,
               sleep_quality=?, sleep_hours=?, cravings=?, period_flow=?, notes=?
               WHERE date=? AND user_id=?""",
            (_level("hunger_level"), _level("energy_level"), _level("mood_level"),
             _level("sleep_quality"), _clamp_hours(data.get("sleep_hours")),
             (data.get("cravings") or "").strip()[:100], _level("period_flow"),
             (data.get("notes") or "").strip()[:200],
             target_date, uid)
        )
    else:
        execute(
            """INSERT INTO daily_feedback
               (user_id, date, hunger_level, energy_level, mood_level, sleep_quality,
                sleep_hours, cravings, period_flow, notes)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (uid, target_date, _level("hunger_level"), _level("energy_level"),
             _level("mood_level"), _level("sleep_quality"),
             _clamp_hours(data.get("sleep_hours")), (data.get("cravings") or "").strip()[:100],
             _level("period_flow"), (data.get("notes") or "").strip()[:200])
        )

    return json_response({"success": True, "message": "反馈已保存"})


# ============================================================
# 推荐反馈 API（用于个性化学习）
# ============================================================
@app.route("/api/recommendation-feedback", methods=["POST"])
@login_required
def add_recommendation_feedback_api():
    data = request.get_json()
    if not data:
        return json_response({"error": "无数据"}, 400)

    target_date = data.get("date") or date.today().isoformat()
    if not is_valid_date(target_date):
        return bad_date()
    fb_type = data.get("type")
    if fb_type not in ("diet", "exercise"):
        return json_response({"error": "反馈类型只能是 diet 或 exercise"}, 400)
    rating = to_float(data.get("rating"))
    if rating is not None:
        rating = int(clamp(rating, 1, 5, 1))
    execute(
        """INSERT INTO recommendation_feedback (user_id, date, type, rating, feedback, adjustments)
           VALUES (?,?,?,?,?,?)""",
        (get_current_user_id(), target_date, fb_type, rating,
         (data.get("feedback") or "").strip()[:200], (data.get("adjustments") or "").strip()[:200])
    )
    return json_response({"success": True, "message": "反馈已记录，方案将优化"})


# ============================================================
# 照片上传 + AI 识别 API
# ============================================================
@app.route("/api/upload", methods=["POST"])
@login_required
def upload_photo_api():
    """上传照片并触发 AI 识别"""
    if "photo" not in request.files:
        return json_response({"error": "无照片"}, 400)

    file = request.files["photo"]
    if file.filename == "":
        return json_response({"error": "未选择文件"}, 400)

    if file and allowed_file(file.filename):
        filename = secure_filename(f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}")
        filepath = os.path.join(UPLOAD_DIR, filename)
        file.save(filepath)

        # 触发 AI 识别
        recognizer = get_recognizer()
        recognition = recognizer.recognize(filepath)

        return json_response({
            "success": True,
            "message": "照片已上传并完成识别",
            "data": {
                "photo_path": filename,
                "recognition": recognition,
            }
        })

    return json_response({"error": "不支持的文件类型"}, 400)


@app.route("/api/recognize", methods=["POST"])
@login_required
def recognize_photo_api():
    """对已上传照片重新识别"""
    data = request.get_json() or {}
    photo_path = data.get("photo_path")
    if not photo_path:
        return json_response({"error": "缺少照片路径"}, 400)

    safe_name = secure_filename(photo_path)
    if not safe_name:
        return json_response({"error": "照片路径无效"}, 400)
    filepath = os.path.join(UPLOAD_DIR, safe_name)
    if not os.path.isfile(filepath):
        return json_response({"error": "照片不存在"}, 404)
    recognizer = get_recognizer()
    recognition = recognizer.recognize(filepath)

    return json_response({"success": True, "data": recognition})


# ============================================================
# 视觉识别配置 API
# ============================================================
@app.route("/api/vision-config", methods=["GET"])
def get_vision_config_api():
    """获取视觉识别配置（隐藏 api_key）"""
    cfg = load_vision_config()
    v = cfg["vision"]
    g = cfg["gemini"]
    return json_response({
        "success": True,
        "data": {
            "provider": v["provider"],
            "api_base": v["api_base"],
            "model": v["model"],
            "has_key": bool(v["api_key"]),
            "enabled": v["enabled"],
            "gemini_model": g["model"],
            "gemini_has_key": bool(g["api_key"]),
            "gemini_enabled": g["enabled"],
            "configured": bool(v["api_key"] or g["api_key"]),
        }
    })


@app.route("/api/vision-config", methods=["PUT"])
@login_required
def update_vision_config_api():
    """更新视觉识别配置"""
    data = request.get_json() or {}
    cfg = load_vision_config()

    v = cfg["vision"]
    g = cfg["gemini"]

    if "provider" in data:
        v["provider"] = data["provider"]
    if "api_key" in data:
        v["api_key"] = data["api_key"]
        v["enabled"] = bool(data["api_key"])
    if "api_base" in data:
        v["api_base"] = data["api_base"]
    if "model" in data:
        v["model"] = data["model"]

    if "gemini_api_key" in data:
        g["api_key"] = data["gemini_api_key"]
        g["enabled"] = bool(data["gemini_api_key"])
    if "gemini_model" in data:
        g["model"] = data["gemini_model"]

    save_vision_config(cfg)
    return json_response({"success": True, "message": "视觉识别配置已更新"})


@app.route("/api/vision-test", methods=["POST"])
def test_vision_api():
    """测试视觉识别是否可用"""
    recognizer = get_recognizer()
    configured = recognizer.is_configured()
    return json_response({
        "success": True,
        "data": {
            "configured": configured,
            "provider": recognizer.config["vision"]["provider"],
            "message": "视觉识别已就绪" if configured else "尚未配置 API Key，将使用 Mock 模式",
        }
    })


# ============================================================
# 偏好学习 API
# ============================================================
@app.route("/api/preferences", methods=["GET"])
@login_required
def get_preferences_api():
    """获取用户偏好摘要（每次重新加载最新数据）"""
    engine = get_preference_engine()
    engine.load_history(user_id=get_current_user_id(), force=True)
    summary = engine.get_preference_summary()
    suggestions = engine.get_adjustment_suggestions()
    return json_response({
        "success": True,
        "data": {
            "summary": summary,
            "suggestions": suggestions,
        }
    })


# ============================================================
# 经期记录 API
# ============================================================
@app.route("/api/period", methods=["POST"])
@login_required
def add_period_api():
    data = request.get_json()
    if not data:
        return json_response({"error": "无数据"}, 400)

    start_date = data.get("start_date")
    if not start_date:
        return json_response({"error": "缺少开始日期"}, 400)
    if not is_valid_date(start_date):
        return bad_date("开始日期")
    end_date = data.get("end_date")
    if end_date not in (None, ""):
        if not is_valid_date(end_date):
            return bad_date("结束日期")
    else:
        end_date = None
    flow_level = to_float(data.get("flow_level"))
    if flow_level is not None:
        flow_level = int(clamp(flow_level, 1, 5, 1))
    notes = (data.get("notes") or "").strip()[:200]

    uid = get_current_user_id()
    execute(
        """INSERT INTO period_logs (user_id, start_date, end_date, flow_level, notes)
           VALUES (?,?,?,?,?)""",
        (uid, start_date, end_date, flow_level, notes)
    )

    # 更新 profile 的 last_period_start
    update_profile(uid, {"last_period_start": start_date})

    return json_response({"success": True, "message": "经期记录已保存"})


@app.route("/api/period", methods=["GET"])
@login_required
def get_period_logs_api():
    logs = get_period_logs(get_current_user_id())
    return json_response({"success": True, "data": logs})


@app.route("/api/period/<int:log_id>", methods=["DELETE"])
@login_required
def delete_period_log_api(log_id):
    log = query_one("SELECT user_id FROM period_logs WHERE id=?", (log_id,))
    if not log or log["user_id"] != get_current_user_id():
        return json_response({"error": "无权操作"}, 403)
    execute("DELETE FROM period_logs WHERE id=?", (log_id,))
    return json_response({"success": True, "message": "已删除"})


# ============================================================
# 搭子/好友 API
# ============================================================
@app.route("/api/buddies", methods=["GET"])
@login_required
def get_buddies_api():
    """获取搭子列表"""
    buddies = get_buddies(get_current_user_id())
    return json_response({"success": True, "data": buddies})


@app.route("/api/buddies/add", methods=["POST"])
@login_required
def add_buddy_api():
    """通过用户名添加搭子"""
    data = request.get_json() or {}
    buddy_username = (data.get("username") or "").strip()
    if not buddy_username:
        return json_response({"error": "请输入对方用户名"}, 400)

    buddy = get_user_by_username(buddy_username)
    if not buddy:
        return json_response({"error": "用户不存在"}, 404)

    if buddy["id"] == get_current_user_id():
        return json_response({"error": "不能添加自己"}, 400)

    ok, msg = add_buddy(get_current_user_id(), buddy["id"])
    if not ok:
        return json_response({"error": msg}, 400)

    return json_response({"success": True, "message": "搭子添加成功", "data": {
        "id": buddy["id"],
        "username": buddy["username"],
        "display_name": buddy["display_name"],
        "avatar_emoji": buddy["avatar_emoji"],
    }})


@app.route("/api/buddies/<int:buddy_id>", methods=["DELETE"])
@login_required
def remove_buddy_api(buddy_id):
    remove_buddy(get_current_user_id(), buddy_id)
    return json_response({"success": True, "message": "已移除搭子"})


@app.route("/api/buddy-logs", methods=["GET"])
@login_required
def get_buddy_logs_api():
    """查看搭子某天的打卡记录"""
    buddy_id = request.args.get("buddy_id", type=int)
    target_date = request.args.get("date") or date.today().isoformat()
    if not buddy_id:
        return json_response({"error": "缺少搭子 ID"}, 400)

    # 验证是否为搭子关系
    buddies = get_buddies(get_current_user_id())
    if not any(b["id"] == buddy_id for b in buddies):
        return json_response({"error": "只能查看搭子的记录"}, 403)

    logs = get_buddy_logs(buddy_id, target_date)
    summary = get_buddy_summary(buddy_id, target_date)
    buddy = get_user_by_id(buddy_id)

    return json_response({
        "success": True,
        "data": {
            "buddy": {
                "id": buddy["id"],
                "username": buddy["username"],
                "display_name": buddy["display_name"],
                "avatar_emoji": buddy["avatar_emoji"],
                "gender": buddy["gender"],
            },
            "date": target_date,
            "summary": summary,
            "logs": logs,
        }
    })


# ============================================================
# 恋爱日历 API
# ============================================================
@app.route("/api/love-calendar", methods=["GET"])
@login_required
def get_love_calendar_api():
    """获取恋爱日历信息（含在一起天数计算）"""
    cal = get_love_calendar(get_current_user_id())
    if not cal:
        return json_response({"success": True, "data": None})

    today = date.today()
    try:
        anniversary = datetime.strptime(cal["anniversary_date"], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return json_response({"error": "恋爱日历日期数据异常"}, 500)
    days_together = (today - anniversary).days

    # 计算下一个月纪念日
    months_together = (today.year - anniversary.year) * 12 + (today.month - anniversary.month)
    if today.day < anniversary.day:
        months_together -= 1
    next_month_date = None
    days_to_next_month = None
    if anniversary.day <= 31:
        try:
            next_month = today.replace(day=anniversary.day) if today.day < anniversary.day else \
                (today.replace(day=1, month=today.month + 1) if today.month < 12 else
                 today.replace(day=1, month=1, year=today.year + 1)).replace(day=anniversary.day)
            next_month_date = next_month.isoformat()
            days_to_next_month = (next_month - today).days
        except ValueError:
            pass

    # 计算下一个周年
    try:
        next_anniv = anniversary.replace(year=today.year)
        if next_anniv <= today:
            next_anniv = anniversary.replace(year=today.year + 1)
        days_to_anniv = (next_anniv - today).days
    except ValueError:
        days_to_anniv = None

    return json_response({
        "success": True,
        "data": {
            "partner_name": cal["partner_name"],
            "anniversary_date": cal["anniversary_date"],
            "note": cal.get("note"),
            "days_together": days_together,
            "months_together": months_together,
            "next_month_anniversary": next_month_date,
            "days_to_next_month": days_to_next_month,
            "next_anniversary": next_anniv.isoformat() if days_to_anniv is not None else None,
            "days_to_next_anniversary": days_to_anniv,
        }
    })


@app.route("/api/love-calendar", methods=["POST"])
@login_required
def save_love_calendar_api():
    """设置/更新恋爱日历"""
    data = request.get_json() or {}
    anniversary_date = data.get("anniversary_date")
    if not anniversary_date:
        return json_response({"error": "请填写在一起日期"}, 400)
    try:
        datetime.strptime(anniversary_date, "%Y-%m-%d")
    except ValueError:
        return json_response({"error": "日期格式错误"}, 400)

    partner_name = (data.get("partner_name") or "宝贝").strip()
    note = (data.get("note") or "").strip() or None

    save_love_calendar(get_current_user_id(), partner_name, anniversary_date, note)
    return json_response({"success": True, "message": "恋爱日历已保存"})


# ============================================================
# 地图标记 API
# ============================================================
@app.route("/api/map-markers", methods=["GET"])
@login_required
def get_map_markers_api():
    """获取地图标记"""
    map_type = request.args.get("type", "beijing")
    if map_type not in ("beijing", "china"):
        return json_response({"error": "无效的地图类型"}, 400)
    markers = get_map_markers(get_current_user_id(), map_type)
    return json_response({"success": True, "data": markers})


@app.route("/api/map-markers", methods=["POST"])
@login_required
def add_map_marker_api():
    """添加地图标记"""
    data = request.get_json() or {}
    map_type = data.get("map_type", "beijing")
    if map_type not in ("beijing", "china"):
        return json_response({"error": "无效的地图类型"}, 400)
    lat = to_float(data.get("lat"))
    lng = to_float(data.get("lng"))
    name = (data.get("name") or "").strip()
    if lat is None or lng is None:
        return json_response({"error": "缺少坐标"}, 400)
    if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
        return json_response({"error": "坐标超出有效范围"}, 400)
    if not name:
        return json_response({"error": "请填写地点名称"}, 400)
    if len(name) > 50:
        return json_response({"error": "地点名称过长（最多 50 字）"}, 400)

    note = (data.get("note") or "").strip()[:200] or None
    emoji = (data.get("emoji") or "📍").strip()[:8] or "📍"
    visit_date = data.get("visit_date")
    if visit_date in (None, ""):
        visit_date = None
    elif not is_valid_date(visit_date):
        return bad_date("到访日期")

    marker_id = add_map_marker(get_current_user_id(), map_type, lat, lng,
                               name, note, emoji, visit_date)
    return json_response({"success": True, "message": "标记已添加", "data": {"id": marker_id}})


@app.route("/api/map-markers/<int:marker_id>", methods=["PUT"])
@login_required
def update_map_marker_api(marker_id):
    """修改地图标记（仅本人）"""
    data = request.get_json()
    if not data:
        return json_response({"error": "无数据"}, 400)

    # 先确认归属，避免越权修改
    existing = get_map_marker(marker_id, get_current_user_id())
    if not existing:
        return json_response({"error": "标记不存在或无权修改"}, 404)

    allowed = {"name", "note", "emoji", "lat", "lng", "visit_date"}
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return json_response({"error": "无有效字段"}, 400)

    if "name" in updates:
        name = (updates["name"] or "").strip()
        if not name:
            return json_response({"error": "请填写地点名称"}, 400)
        if len(name) > 50:
            return json_response({"error": "地点名称过长（最多 50 字）"}, 400)
        updates["name"] = name
    if "note" in updates:
        updates["note"] = (updates["note"] or "").strip()[:200] or None
    if "emoji" in updates:
        updates["emoji"] = (updates["emoji"] or "").strip()[:8] or "📍"
    if "lat" in updates or "lng" in updates:
        lat = to_float(updates.get("lat"), existing["lat"])
        lng = to_float(updates.get("lng"), existing["lng"])
        if lat is None or lng is None or not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            return json_response({"error": "坐标超出有效范围"}, 400)
        updates["lat"], updates["lng"] = lat, lng
    if "visit_date" in updates:
        vd = updates["visit_date"]
        if vd in (None, ""):
            updates["visit_date"] = None
        elif not is_valid_date(vd):
            return bad_date("到访日期")

    ok = update_map_marker(marker_id, get_current_user_id(), updates)
    if not ok:
        return json_response({"error": "标记不存在或无权修改"}, 404)
    return json_response({"success": True, "message": "标记已更新"})


@app.route("/api/map-markers/<int:marker_id>", methods=["DELETE"])
@login_required
def delete_map_marker_api(marker_id):
    """删除地图标记（仅本人）"""
    if not get_map_marker(marker_id, get_current_user_id()):
        return json_response({"error": "标记不存在或无权删除"}, 404)
    delete_map_marker(marker_id, get_current_user_id())
    return json_response({"success": True, "message": "标记已删除"})


# ============================================================
# 高德地图配置 API
# ============================================================
@app.route("/api/amap-config", methods=["GET"])
@login_required
def get_amap_config_api():
    """获取高德地图配置（JS API Key 需下发到浏览器才能加载地图 SDK）"""
    cfg = load_map_config()
    amap = cfg.get("amap", {})
    return json_response({
        "success": True,
        "data": {
            "configured": bool(amap.get("key")),
            "key": amap.get("key", ""),
            "security_code": amap.get("security_code", ""),
            "enabled": bool(amap.get("enabled")),
        }
    })


@app.route("/api/amap-config", methods=["PUT"])
@login_required
def update_amap_config_api():
    data = request.get_json() or {}
    cfg = load_map_config()

    amap = cfg.get("amap", {})
    if "key" in data:
        amap["key"] = str(data["key"] or "").strip()[:64]
        amap["enabled"] = bool(amap["key"])
    if "security_code" in data:
        amap["security_code"] = str(data["security_code"] or "").strip()[:64]

    save_map_config({"amap": amap})
    return json_response({"success": True, "message": "高德地图配置已更新", "data": {"configured": bool(amap["key"])}})


# ============================================================
# 全局错误处理
# ============================================================
@app.errorhandler(404)
def not_found(e):
    return json_response({"error": "接口不存在"}, 404)


@app.errorhandler(500)
def server_error(e):
    return json_response({"error": "服务器内部错误"}, 500)


# ============================================================
# 初始化
# ============================================================
init_db()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
