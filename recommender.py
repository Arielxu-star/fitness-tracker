# -*- coding: utf-8 -*-
"""
推荐引擎：基于月经周期四阶段 + 身体数据 + 反馈历史，生成每日饮食/运动方案
"""
from datetime import date, datetime, timedelta
from database import query_one, query, get_foods_by_tags, get_foods_by_categories
from data import PHASE_NUTRIENT_TAGS
from preference_engine import (get_engine as get_preference_engine,
                              MEAL_CATEGORY_AFFINITY)

# ============================================================
# 周期阶段判定
# ============================================================
PHASE_NAMES = {
    "menstrual": "月经期",
    "follicular": "卵泡期",
    "ovulation": "排卵期",
    "luteal": "黄体期",
}

PHASE_EMOJI = {
    "menstrual": "🩸",
    "follicular": "🌱",
    "ovulation": "✨",
    "luteal": "🌙",
}


def _parse_date(value):
    """容错解析 YYYY-MM-DD，失败返回 None"""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def get_cycle_day(target_date, profile):
    """计算 target_date 是月经周期的第几天（1-based）"""
    last_period = _parse_date(profile.get("last_period_start"))
    if not last_period:
        return None
    delta = (target_date - last_period).days
    cycle_length = profile.get("cycle_length") or 28
    try:
        cycle_length = int(cycle_length)
    except (TypeError, ValueError):
        cycle_length = 28
    if cycle_length <= 0:
        cycle_length = 28
    # 处理跨周期
    cycle_day = (delta % cycle_length) + 1
    return cycle_day


def get_phase(cycle_day, period_length=5):
    """根据周期天数判定阶段"""
    if cycle_day is None:
        return "unknown"
    if cycle_day <= period_length:
        return "menstrual"
    elif cycle_day <= 13:
        return "follicular"
    elif cycle_day <= 16:
        return "ovulation"
    else:
        return "luteal"


def get_phase_info(target_date, profile):
    """返回阶段完整信息"""
    cycle_day = get_cycle_day(target_date, profile)
    period_length = profile.get("period_length", 5) or 5
    phase = get_phase(cycle_day, period_length)
    return {
        "phase": phase,
        "phase_name": PHASE_NAMES.get(phase, "未知"),
        "phase_emoji": PHASE_EMOJI.get(phase, "❓"),
        "cycle_day": cycle_day,
        "days_until_period": None if cycle_day is None else (
            (profile.get("cycle_length", 28) or 28) - cycle_day + 1
        ),
    }


# ============================================================
# 热量目标计算
# ============================================================
PHASE_CALORIE_ADJUSTMENT = {
    "menstrual": -100,    # 经期小幅缺口（不宜过严）
    "follicular": -350,   # 减脂黄金期
    "ovulation": -350,    # 减脂黄金期
    "luteal": -150,       # 经前轻微赤字
    "unknown": -250,      # 未记录经期时的默认缺口
}


def calc_bmr(profile):
    """基础代谢率（Mifflin-St Jeor 公式）

    基于用户登记的身高/体重/年龄/性别计算，比手填的 TDEE 更准确。
    """
    # 极端值容错：非法/缺失时用默认值，并限制在生理合理区间
    def _num(key, default, low, high):
        try:
            v = float(profile.get(key))
        except (TypeError, ValueError):
            return float(default)
        if v <= 0:
            return float(default)
        return max(low, min(high, v))

    weight = _num("weight_kg", 52, 25, 300)
    height = _num("height_cm", 163, 100, 230)
    age = _num("age", 25, 10, 100)
    gender = profile.get("gender") or "female"

    if gender == "male":
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    return round(bmr)


def calc_tdee(profile):
    """每日总消耗 TDEE = 基础代谢 × 活动系数"""
    bmr = calc_bmr(profile)
    try:
        activity = float(profile.get("activity_level"))
    except (TypeError, ValueError):
        activity = 1.4
    if activity <= 0:
        activity = 1.4
    activity = max(1.0, min(2.5, activity))
    return round(bmr * activity)


def calc_calorie_target(profile, phase):
    """计算当日热量目标（基于个人信息推算的 TDEE 减去阶段热量缺口）"""
    tdee = calc_tdee(profile)
    adj = PHASE_CALORIE_ADJUSTMENT.get(phase, -250)
    target = tdee + adj
    # 安全下限
    if target < 1300:
        target = 1300
    return round(target)


def calc_metabolism(profile, phase="follicular"):
    """代谢概览：基础代谢 / 每日总消耗 / 目标代谢 / 热量缺口"""
    bmr = calc_bmr(profile)
    tdee = calc_tdee(profile)
    target = calc_calorie_target(profile, phase)
    return {
        "bmr": bmr,                       # 基础代谢
        "tdee": tdee,                     # 每日总消耗
        "target_calories": target,        # 目标代谢（建议摄入）
        "deficit": tdee - target,         # 每日热量缺口
        "activity_level": profile.get("activity_level") or 1.4,
    }


def calc_forecast(profile, deficit=None):
    """减脂预计时间与里程碑规划

    假设瘦体重不变，按目标体脂率反推目标体重；
    以各阶段平均热量缺口估算周期（1 kg 脂肪 ≈ 7700 kcal）。
    """
    def _num(key, default):
        try:
            v = float(profile.get(key))
        except (TypeError, ValueError):
            return float(default)
        return v if v > 0 else float(default)

    weight = _num("weight_kg", 52)
    body_fat = _num("body_fat_pct", 0)
    target_bf = _num("target_body_fat_pct", 0) or body_fat

    if body_fat <= 0 or target_bf <= 0 or target_bf >= body_fat or target_bf >= 100:
        return None

    # 平均每日热量缺口：取四个阶段的均值（未显式传入时）
    if deficit is None:
        adjs = [abs(v) for v in PHASE_CALORIE_ADJUSTMENT.values()]
        deficit = round(sum(adjs) / len(adjs))

    fat_mass = round(weight * body_fat / 100, 2)
    lean_mass = round(weight - fat_mass, 2)
    target_weight = round(lean_mass / (1 - target_bf / 100), 1)
    fat_to_lose = round(weight - target_weight, 1)

    weekly_deficit = deficit * 7
    if weekly_deficit <= 0:
        return None

    weekly_rate = round(weekly_deficit / 7700, 2)
    weeks = max(1, round(fat_to_lose * 7700 / weekly_deficit))
    days = weeks * 7
    end_date = (date.today() + timedelta(days=days)).isoformat()

    # 里程碑：25% / 50% / 75% / 100%
    milestones = []
    for pct in (25, 50, 75, 100):
        lost = round(fat_to_lose * pct / 100, 2)
        fat_now = round(fat_mass - lost, 2)
        weight_now = round(lean_mass + fat_now, 1)
        bf_now = round(fat_now / weight_now * 100, 1)
        milestones.append({
            "pct": pct,
            "weight_kg": weight_now,
            "body_fat_pct": bf_now,
            "fat_lost_kg": lost,
            "week": max(1, round(weeks * pct / 100)),
        })

    return {
        "current_weight_kg": weight,
        "current_body_fat_pct": body_fat,
        "target_weight_kg": target_weight,
        "target_body_fat_pct": target_bf,
        "fat_to_lose_kg": fat_to_lose,
        "lean_mass_kg": lean_mass,
        "daily_deficit": deficit,
        "weekly_rate_kg": weekly_rate,
        "estimated_weeks": weeks,
        "estimated_days": days,
        "estimated_end_date": end_date,
        "milestones": milestones,
    }


def calc_macro_target(profile, phase, calorie_target):
    """计算宏量营养素目标"""
    try:
        weight = float(profile.get("weight_kg"))
    except (TypeError, ValueError):
        weight = 52.0
    if weight <= 0:
        weight = 52.0
    weight = max(25, min(300, weight))

    try:
        calorie_target = float(calorie_target)
    except (TypeError, ValueError):
        calorie_target = 1500.0
    if calorie_target <= 0:
        calorie_target = 1500.0

    # 蛋白质：始终保肌
    protein = round(weight * 1.8)
    protein_kcal = protein * 4

    # 脂肪：经期不低于 0.8g/kg，其他阶段 0.9-1g/kg
    if phase == "menstrual":
        fat = round(weight * 0.9)
    elif phase == "luteal":
        fat = round(weight * 0.9)
    else:
        fat = round(weight * 0.85)
    fat_kcal = fat * 9

    # 碳水：剩余热量
    carbs_kcal = calorie_target - protein_kcal - fat_kcal
    carbs = round(carbs_kcal / 4)
    if carbs < 100:
        carbs = 100  # 安全下限

    return {
        "calories": calorie_target,
        "protein": protein,
        "fat": fat,
        "carbs": carbs,
        "protein_pct": round(protein_kcal / calorie_target * 100) if calorie_target else 0,
        "fat_pct": round(fat_kcal / calorie_target * 100) if calorie_target else 0,
        "carbs_pct": round(max(0, carbs_kcal) / calorie_target * 100) if calorie_target else 0,
    }


# ============================================================
# 饮食推荐
# ============================================================
PHASE_MEAL_TEMPLATES = {
    "menstrual": {
        "focus": "补铁 · 抗炎 · 暖宫 · 稳情绪",
        "tips": [
            "🧣 经期以温热食物为主，避免生冷",
            "🩸 补铁优先：瘦红肉、鸭血、深绿叶菜",
            "🍫 镁+黑巧缓解痛经、助眠",
            "🐟 Omega-3 减轻炎症和痛经",
            "🍚 复合碳水稳情绪，别断碳",
            "☕ 咖啡因减量，影响睡眠和加重不适",
        ],
        "breakfast_tags": ["warm", "high-iron", "complex-carb", "high-protein"],
        "lunch_tags": ["high-iron", "high-protein", "anti-inflammatory"],
        "dinner_tags": ["omega3", "high-magnesium", "complex-carb", "warm"],
        "snack_tags": ["high-magnesium", "warm", "high-iron"],
        "avoid_tags": ["high-sodium", "sugar"],
    },
    "follicular": {
        "focus": "减脂黄金期 · 高蛋白 · 抗炎",
        "tips": [
            "🌱 雌激素上升，精力好，减脂效率最高",
            "💪 蛋白拉满，保肌减脂",
            "🥦 大量蔬菜，高纤维促代谢",
            "🏃 逐步加强训练强度",
            "🍊 维C 丰富水果，促铁吸收",
            "📉 这一阶段是掉体脂的关键窗口",
        ],
        "breakfast_tags": ["high-protein", "complex-carb", "high-vitamin-c"],
        "lunch_tags": ["high-protein", "high-fiber", "anti-inflammatory"],
        "dinner_tags": ["high-protein", "light", "high-fiber"],
        "snack_tags": ["high-vitamin-c", "light", "high-protein"],
        "avoid_tags": ["high-sodium"],
    },
    "ovulation": {
        "focus": "状态巅峰 · 抗氧化 · 维持",
        "tips": [
            "✨ 雌激素峰值，体能和恢复力最强",
            "🏋️ 可以上大重量、高强度",
            "🫐 抗氧化食物：莓果、深色蔬菜",
            "🐟 Omega-3 维持激素平衡",
            "🥗 清淡为主，为黄体期做准备",
        ],
        "breakfast_tags": ["high-protein", "anti-inflammatory", "complex-carb"],
        "lunch_tags": ["high-protein", "high-fiber", "anti-inflammatory"],
        "dinner_tags": ["high-protein", "light", "omega3"],
        "snack_tags": ["anti-inflammatory", "high-vitamin-c", "light"],
        "avoid_tags": [],
    },
    "luteal": {
        "focus": "稳情绪 · 补镁 · 抗水肿",
        "tips": [
            "🌙 孕激素上升，容易水肿和情绪波动",
            "🍫 镁+黑巧对抗 PMS 和食欲",
            "🍠 复合碳水稳定血清素",
            "🧂 控盐防水肿",
            "🫘 补铁为下次经期储备",
            "🧘 训练强度可适当降低",
        ],
        "breakfast_tags": ["complex-carb", "high-magnesium", "warm"],
        "lunch_tags": ["high-protein", "high-fiber", "warm"],
        "dinner_tags": ["complex-carb", "high-magnesium", "warm", "high-iron"],
        "snack_tags": ["high-magnesium", "complex-carb", "warm"],
        "avoid_tags": ["high-sodium", "sugar"],
    },
}


def recommend_diet(target_date, profile, phase_info, user_id=1):
    """生成当日饮食推荐（集成偏好学习排序）"""
    phase = phase_info["phase"]
    template = PHASE_MEAL_TEMPLATES.get(phase, PHASE_MEAL_TEMPLATES["follicular"])
    calorie_target = calc_calorie_target(profile, phase)
    macros = calc_macro_target(profile, phase, calorie_target)

    # 初始化偏好引擎（每次重新加载，按用户）
    engine = get_preference_engine()
    engine.load_history(user_id=user_id, force=True)

    # 获取最近吃过的食物（用于多样性惩罚）
    recent_foods = set()
    recent_date = (target_date - timedelta(days=2)).isoformat()
    recent_logs = query(
        "SELECT DISTINCT food_name FROM food_logs WHERE date >= ? AND user_id=?",
        (recent_date, user_id)
    )
    for r in recent_logs:
        recent_foods.add(r["food_name"])

    # 按阶段标签推荐食物 + 偏好排序
    meal_type_map = {
        "breakfast": "breakfast",
        "lunch": "lunch",
        "dinner": "dinner",
        "snack": "snack",
    }

    def pick_foods(tags, limit=4, meal_type=None, used_foods=None):
        # 候选池 = 阶段标签命中 + 该餐次偏好的类别，保证早/午/晚餐各有侧重
        candidates = get_foods_by_tags(tags, limit=limit * 20)
        seen_ids = {c["id"] for c in candidates}
        for extra in get_foods_by_categories(
                MEAL_CATEGORY_AFFINITY.get(meal_type, {}).keys(), limit=limit * 20):
            if extra["id"] not in seen_ids:
                seen_ids.add(extra["id"])
                candidates.append(extra)
        if not candidates:
            return []
        ranked = engine.rank_foods(candidates, phase, meal_type=meal_type,
                                    recent_foods=recent_foods,
                                    used_foods=used_foods, top_n=limit)
        return ranked

    meals = {}
    used_foods = set()
    for key in ["breakfast", "lunch", "dinner", "snack"]:
        picked = pick_foods(template[f"{key}_tags"],
                            3 if key == "snack" else 4,
                            meal_type=meal_type_map[key],
                            used_foods=used_foods)
        meals[key] = picked
        used_foods.update(f["name"] for f in picked)

    recommendations = {
        "calorie_target": calorie_target,
        "macros": macros,
        "focus": template["focus"],
        "tips": template["tips"],
        "meals": meals,
        "avoid_tags": template["avoid_tags"],
        "_preference_applied": True,
    }
    return recommendations


# ============================================================
# 运动推荐
# ============================================================
PHASE_EXERCISE_PLAN = {
    "menstrual": {
        "intensity": "low",
        "focus": "舒缓 · 拉伸 · 散步 · 轻柔瑜伽",
        "max_heart_rate_pct": 0.6,
        "recommended": [
            {"name": "散步", "duration": "30-40 分钟", "note": "户外慢走，放松身心"},
            {"name": "阴瑜伽", "duration": "20-30 分钟", "note": "缓解痛经和腰背酸胀"},
            {"name": "拉伸", "duration": "15-20 分钟", "note": "重点髋部、下背部"},
            {"name": "八段锦", "duration": "15 分钟", "note": "温和调理气血"},
        ],
        "avoid": ["HIIT", "大重量深蹲硬拉", "高强度间歇", "长时间倒立"],
        "note": "🩸 经期前 2-3 天以休息为主，第 3-4 天起可恢复轻中等训练",
    },
    "follicular": {
        "intensity": "moderate-high",
        "focus": "渐进加强 · 力量为主 · 有氧配合",
        "max_heart_rate_pct": 0.8,
        "recommended": [
            {"name": "力量训练(全身)", "duration": "45-60 分钟", "note": "复合动作为主，渐进加重"},
            {"name": "快走", "duration": "30-40 分钟", "note": "有氧燃脂"},
            {"name": "椭圆机", "duration": "30 分钟", "note": "低冲击有氧"},
            {"name": "核心训练", "duration": "15 分钟", "note": "平板支撑、死虫等"},
        ],
        "avoid": ["过度训练", "连续多日高强度"],
        "note": "🌱 雌激素上升，恢复力强，是增肌减脂的黄金期",
    },
    "ovulation": {
        "intensity": "high",
        "focus": "巅峰表现 · 高强度 · 大重量",
        "max_heart_rate_pct": 0.85,
        "recommended": [
            {"name": "力量训练(下肢)", "duration": "50-60 分钟", "note": "深蹲、硬拉、臀推"},
            {"name": "HIIT", "duration": "20 分钟", "note": "每周最多 1-2 次"},
            {"name": "游泳(蛙泳)", "duration": "30-40 分钟", "note": "全身有氧"},
            {"name": "跳绳", "duration": "15 分钟", "note": "高效燃脂"},
        ],
        "avoid": ["过度训练"],
        "note": "✨ 体能巅峰期，可以挑战个人最好成绩",
    },
    "luteal": {
        "intensity": "moderate",
        "focus": "适度维持 · 力量保持 · 避免过劳",
        "max_heart_rate_pct": 0.7,
        "recommended": [
            {"name": "力量训练(上肢)", "duration": "40-50 分钟", "note": "中等重量，保持肌肉"},
            {"name": "瑜伽", "duration": "30 分钟", "note": "缓解 PMS 和情绪波动"},
            {"name": "快走", "duration": "30 分钟", "note": "低强度有氧"},
            {"name": "普拉提", "duration": "30 分钟", "note": "核心+柔韧"},
        ],
        "avoid": ["高强度 HIIT", "大重量冲击"],
        "note": "🌙 经前可能水肿疲劳，强度适当降低，别硬撑",
    },
}


def recommend_exercise(target_date, profile, phase_info, user_id=1):
    """生成当日运动推荐（集成偏好学习排序）"""
    phase = phase_info["phase"]
    plan = PHASE_EXERCISE_PLAN.get(phase, PHASE_EXERCISE_PLAN["follicular"])
    weight = profile.get("weight_kg", 52) or 52

    # 初始化偏好引擎（每次重新加载，按用户）
    engine = get_preference_engine()
    engine.load_history(user_id=user_id, force=True)

    # 获取最近做过的运动
    recent_exercises = set()
    recent_date = (target_date - timedelta(days=2)).isoformat()
    recent_logs = query(
        "SELECT DISTINCT exercise_name FROM exercise_logs WHERE date >= ? AND user_id=?",
        (recent_date, user_id)
    )
    for r in recent_logs:
        recent_exercises.add(r["exercise_name"])

    # 将推荐运动转为可评分对象
    candidates = []
    for item in plan["recommended"]:
        ex = query_one("SELECT * FROM exercises WHERE name=?", (item["name"],))
        if ex:
            # 计算预估消耗
            dur_str = item["duration"]
            try:
                if "-" in dur_str:
                    parts = dur_str.replace("分钟", "").split("-")
                    mins = (int(parts[0]) + int(parts[1])) / 2
                else:
                    mins = int(dur_str.replace("分钟", ""))
            except (ValueError, IndexError):
                mins = 30
            item["est_kcal"] = round(ex["met"] * weight * (mins / 60))
            candidates.append({**ex, "_duration": item["duration"], "_note": item.get("note", ""),
                               "_est_kcal": item["est_kcal"]})
        else:
            candidates.append({
                "name": item["name"], "category": "", "met": 5.0, "tags": "",
                "_duration": item["duration"], "_note": item.get("note", ""),
                "_est_kcal": None
            })

    # 偏好排序
    ranked = engine.rank_exercises(candidates, phase, recent_exercises=recent_exercises)

    # 转换回输出格式
    plan["recommended"] = [
        {
            "name": r["name"],
            "duration": r["_duration"],
            "note": r["_note"],
            "est_kcal": r["_est_kcal"],
            "_score": r.get("_score"),
            "_reasons": r.get("_reasons", []),
        }
        for r in ranked
    ]
    plan["weight_kg"] = weight
    plan["_preference_applied"] = True
    return plan


# ============================================================
# 反馈学习与个性化调整
# ============================================================
def get_feedback_adjustments(user_id=1):
    """根据历史反馈 + 偏好学习生成个性化调整建议"""
    # 使用偏好引擎（每次重新加载，按用户）
    engine = get_preference_engine()
    engine.load_history(user_id=user_id, force=True)

    summary = engine.get_preference_summary()
    suggestions = engine.get_adjustment_suggestions()

    # 兼容旧格式
    feedbacks = query(
        "SELECT * FROM recommendation_feedback WHERE user_id=? ORDER BY date DESC LIMIT 30",
        (user_id,)
    )

    return {
        "avg_diet_rating": summary.get("avg_diet_rating"),
        "avg_exercise_rating": summary.get("avg_exercise_rating"),
        "total_feedback": len(feedbacks),
        "adjustments": suggestions,
        "preference_summary": summary,
    }


# ============================================================
# 每日完整方案
# ============================================================
def generate_daily_plan(target_date=None, user_id=1):
    """生成完整每日方案"""
    if target_date is None:
        target_date = date.today()
    if isinstance(target_date, str):
        target_date = datetime.strptime(target_date, "%Y-%m-%d").date()

    profile = query_one("SELECT * FROM profile WHERE user_id=?", (user_id,))
    if not profile:
        return {"error": "未找到用户档案"}

    phase_info = get_phase_info(target_date, profile)
    diet = recommend_diet(target_date, profile, phase_info, user_id=user_id)
    exercise = recommend_exercise(target_date, profile, phase_info, user_id=user_id)
    feedback_adj = get_feedback_adjustments(user_id=user_id)

    return {
        "date": target_date.isoformat(),
        "profile": profile,
        "phase": phase_info,
        "metabolism": calc_metabolism(profile, phase_info["phase"]),
        "forecast": calc_forecast(profile),
        "diet": diet,
        "exercise": exercise,
        "feedback_adjustments": feedback_adj,
    }


if __name__ == "__main__":
    from database import init_db
    init_db()
    plan = generate_daily_plan()
    import json
    print(json.dumps(plan, ensure_ascii=False, indent=2, default=str))
