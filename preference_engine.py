# -*- coding: utf-8 -*-
"""
偏好学习引擎
分析用户历史饮食/运动记录 + 反馈评分，生成个性化偏好画像，用于推荐排序
"""
from datetime import date, datetime, timedelta
from collections import defaultdict

from database import query, query_one
from data import PHASE_NUTRIENT_TAGS


# ============================================================
# 餐次特征
# ============================================================
# 早/午/晚餐的类别偏好（分越高越适合该餐次）
MEAL_CATEGORY_AFFINITY = {
    "breakfast": {"主食": 8, "奶制品": 10, "饮品": 8, "水果": 7, "坚果": 6, "豆制品": 4, "肉蛋": 4},
    "lunch": {"主食": 8, "肉蛋": 10, "海鲜": 8, "蔬菜": 8, "豆制品": 6, "水果": 2},
    "dinner": {"蔬菜": 10, "海鲜": 8, "豆制品": 8, "肉蛋": 5, "主食": 2, "水果": 3},
    "snack": {"水果": 10, "奶制品": 8, "坚果": 8, "零食": 5, "饮品": 3},
}

# 每餐单份食物的建议热量区间（kcal），超出则降分
MEAL_KCAL_RANGE = {
    "breakfast": (80, 500),
    "lunch": (100, 600),
    "dinner": (80, 450),
    "snack": (30, 300),
}

MEAL_NAMES = {
    "breakfast": "早餐",
    "lunch": "午餐",
    "dinner": "晚餐",
    "snack": "加餐",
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


class PreferenceEngine:
    def __init__(self):
        self.food_history = {}      # food_name -> {count, last_date, rating_sum, rating_count}
        self.exercise_history = {}   # exercise_name -> {count, last_date, rating_sum, rating_count}
        self.craving_patterns = {}   #  craving keyword -> count
        self.meal_time_patterns = defaultdict(list)  # meal_type -> [food_names]
        self.loaded = False

    # ============================================================
    # 数据加载
    # ============================================================
    def load_history(self, days=60, force=False, user_id=1):
        """加载历史记录（按用户）"""
        if self.loaded and not force:
            return
        start_date = (date.today() - timedelta(days=days)).isoformat()

        # 饮食记录
        food_rows = query(
            "SELECT food_name, date, meal_type, kcal FROM food_logs WHERE date >= ? AND user_id=?",
            (start_date, user_id)
        )
        food_counts = defaultdict(lambda: {"count": 0, "last_date": None, "dates": []})
        meal_map = defaultdict(list)

        for row in food_rows:
            name = row["food_name"]
            food_counts[name]["count"] += 1
            food_counts[name]["dates"].append(row["date"])
            if food_counts[name]["last_date"] is None or row["date"] > food_counts[name]["last_date"]:
                food_counts[name]["last_date"] = row["date"]
            meal_map[row["meal_type"]].append(name)

        self.food_history = dict(food_counts)
        self.meal_time_patterns = dict(meal_map)

        # 运动记录
        ex_rows = query(
            "SELECT exercise_name, date, duration_min, calories_burned FROM exercise_logs WHERE date >= ? AND user_id=?",
            (start_date, user_id)
        )
        ex_counts = defaultdict(lambda: {"count": 0, "last_date": None, "total_duration": 0})
        for row in ex_rows:
            name = row["exercise_name"]
            ex_counts[name]["count"] += 1
            ex_counts[name]["total_duration"] += row["duration_min"] or 0
            if ex_counts[name]["last_date"] is None or row["date"] > ex_counts[name]["last_date"]:
                ex_counts[name]["last_date"] = row["date"]

        self.exercise_history = dict(ex_counts)

        # 推荐反馈评分
        feedback_rows = query(
            """SELECT type, rating, date FROM recommendation_feedback
               WHERE date >= ? AND user_id=? ORDER BY date DESC""",
            (start_date, user_id)
        )
        # 将评分关联到对应日期推荐的食物/运动（简化：整体平均）
        self.diet_ratings = [f["rating"] for f in feedback_rows if f["type"] == "diet" and f["rating"]]
        self.exercise_ratings = [f["rating"] for f in feedback_rows if f["type"] == "exercise" and f["rating"]]

        # 体感反馈中的 cravings
        craving_rows = query(
            "SELECT cravings, date FROM daily_feedback WHERE date >= ? AND cravings IS NOT NULL AND user_id=?",
            (start_date, user_id)
        )
        self.craving_keywords = defaultdict(int)
        for row in craving_rows:
            if row["cravings"]:
                for kw in str(row["cravings"]).split(","):
                    kw = kw.strip()
                    if kw:
                        self.craving_keywords[kw] += 1

        self.loaded = True

    # ============================================================
    # 食物评分
    # ============================================================
    def score_food(self, food, phase, recent_foods=None, meal_type=None, used_foods=None):
        """
        综合评分一个食物的推荐优先级
        分数越高越推荐
        """
        if not self.loaded:
            self.load_history()

        name = food["name"]
        score = 50.0  # 基础分
        reasons = []

        # 1. 历史食用频率（正相关，权重提高）
        hist = self.food_history.get(name)
        if hist:
            freq = hist["count"]
            score += min(freq * 4, 20)  # 最多 +20
            if freq >= 3:
                score += 5  # 常吃奖励
                reasons.append("常吃")

            # 最近吃过 → 轻微多样性惩罚（不重罚）
            last = hist.get("last_date")
            last_date = _parse_date(last)
            if last_date:
                days_since = (date.today() - last_date).days
                if days_since < 1:
                    score -= 5  # 昨天刚吃过，轻微降权
                    reasons.append("刚吃过")
                elif days_since > 5:
                    score += 5  # 很久没吃，鼓励回归
                    reasons.append("久未吃")
        else:
            # 从未吃过 → 轻微鼓励尝试新食物
            score += 2
            reasons.append("新食物")

        # 2. 营养素标签与阶段匹配（权重降低，避免过度主导）
        tags = food.get("tags", "")
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]
        phase_tags = PHASE_NUTRIENT_TAGS.get(phase, [])
        tag_match = len(set(tags) & set(phase_tags))
        score += tag_match * 3
        if tag_match >= 2:
            reasons.append("阶段匹配")

        # 3. 餐次适配：类别偏好 + 热量区间
        kcal = food.get("kcal", 0) or 0
        if meal_type:
            cat_boost = MEAL_CATEGORY_AFFINITY.get(meal_type, {}).get(food.get("category"))
            if cat_boost:
                score += cat_boost
                if cat_boost >= 8:
                    reasons.append(MEAL_NAMES.get(meal_type, "") + "适宜")
            low, high = MEAL_KCAL_RANGE.get(meal_type, (0, 99999))
            if kcal > high:
                score -= 8
                reasons.append("该餐次热量偏高")
            elif kcal < low:
                score -= 3

        # 4. 反馈关键词惩罚
        # 如果用户曾反馈"饿"，优先推荐高蛋白高纤维
        all_cravings = dict(self.craving_keywords)
        if "饿" in all_cravings or "hungry" in str(all_cravings).lower():
            if "high-protein" in tags or "high-fiber" in tags:
                score += 5
                reasons.append("高饱腹")

        # 5. 多样性：最近推荐过的降分
        if recent_foods and name in recent_foods:
            score -= 8

        # 5b. 同一日其它餐次已选过的，避免早/午/晚餐雷同
        if used_foods and name in used_foods:
            score -= 15
            reasons.append("其它餐次已选")

        # 6. 烹饪复杂度惩罚（推荐更简单的食物）
        # 通过 category 粗估
        simple_cats = ["水果", "奶制品", "豆制品", "饮品"]
        if food.get("category") in simple_cats:
            score += 2

        return round(score, 1), reasons

    def rank_foods(self, foods, phase, meal_type=None, recent_foods=None, used_foods=None, top_n=None):
        """对食物列表评分排序"""
        scored = []
        for food in foods:
            score, reasons = self.score_food(food, phase, recent_foods, meal_type, used_foods)
            scored.append({**food, "_score": score, "_reasons": reasons})

        scored.sort(key=lambda x: x["_score"], reverse=True)
        if top_n:
            scored = scored[:top_n]
        return scored

    # ============================================================
    # 运动评分
    # ============================================================
    def score_exercise(self, exercise, phase, recent_exercises=None):
        """综合评分一个运动的推荐优先级"""
        if not self.loaded:
            self.load_history()

        name = exercise["name"]
        score = 50.0
        reasons = []

        # 1. 历史做过的频率
        hist = self.exercise_history.get(name)
        if hist:
            freq = hist["count"]
            score += min(freq * 4, 20)
            if freq >= 3:
                score += 5  # 常练奖励
                reasons.append("常练")

            last = hist.get("last_date")
            last_date = _parse_date(last)
            if last_date:
                days_since = (date.today() - last_date).days
                if days_since < 1:
                    score -= 5  # 昨天刚做，轻微降权
                    reasons.append("刚做过")
                elif days_since > 5:
                    score += 5
                    reasons.append("久未做")
        else:
            score += 2
            reasons.append("新尝试")

        # 2. 强度与阶段匹配
        tags = exercise.get("tags", "")
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]

        # 经期避免高强度
        if phase == "menstrual":
            if "high-intensity" in tags:
                score -= 25
                reasons.append("经期避免")
            if "low-intensity" in tags or "relax" in tags or "flexibility" in tags:
                score += 15
                reasons.append("经期适宜")
        elif phase == "follicular":
            if "strength" in tags or "cardio" in tags:
                score += 8
                reasons.append("卵泡期适宜")
        elif phase == "ovulation":
            if "high-intensity" in tags or "strength" in tags:
                score += 10
                reasons.append("巅峰期适宜")
        elif phase == "luteal":
            if "high-intensity" in tags:
                score -= 10
                reasons.append("黄体期降低强度")
            if "relax" in tags or "flexibility" in tags:
                score += 8
                reasons.append("黄体期舒缓")

        # 3. 用户反馈"太累" → 降低高强度推荐
        avg_ex_rating = (
            sum(self.exercise_ratings) / len(self.exercise_ratings)
            if self.exercise_ratings else 3.0
        )
        if avg_ex_rating < 2.5 and "high-intensity" in tags:
            score -= 15
            reasons.append("历史评分低")

        # 4. 多样性
        if recent_exercises and name in recent_exercises:
            score -= 10

        return round(score, 1), reasons

    def rank_exercises(self, exercises, phase, recent_exercises=None, top_n=None):
        """对运动列表评分排序"""
        scored = []
        for ex in exercises:
            score, reasons = self.score_exercise(ex, phase, recent_exercises)
            scored.append({**ex, "_score": score, "_reasons": reasons})

        scored.sort(key=lambda x: x["_score"], reverse=True)
        if top_n:
            scored = scored[:top_n]
        return scored

    # ============================================================
    # 偏好摘要
    # ============================================================
    def get_preference_summary(self):
        """生成偏好摘要（用于前端展示）"""
        if not self.loaded:
            self.load_history()

        # 最爱食物 Top 5
        favorite_foods = sorted(
            self.food_history.items(),
            key=lambda x: x[1]["count"],
            reverse=True
        )[:5]

        # 常做运动 Top 5
        favorite_exercises = sorted(
            self.exercise_history.items(),
            key=lambda x: x[1]["count"],
            reverse=True
        )[:5]

        # 平均评分
        avg_diet_rating = (
            round(sum(self.diet_ratings) / len(self.diet_ratings), 1)
            if self.diet_ratings else None
        )
        avg_ex_rating = (
            round(sum(self.exercise_ratings) / len(self.exercise_ratings), 1)
            if self.exercise_ratings else None
        )

        # 偏好标签（从常吃食物提取）
        favorite_tags = defaultdict(int)
        for name, hist in self.food_history.items():
            food = query_one("SELECT tags FROM foods WHERE name=?", (name,))
            if food and food["tags"]:
                for t in food["tags"].split(","):
                    t = t.strip()
                    if t:
                        favorite_tags[t] += hist["count"]

        top_tags = sorted(favorite_tags.items(), key=lambda x: x[1], reverse=True)[:8]

        # 渴望模式
        top_cravings = sorted(self.craving_keywords.items(), key=lambda x: x[1], reverse=True)[:5]

        # 各餐次偏好
        meal_prefs = {}
        for meal_type, foods in self.meal_time_patterns.items():
            counts = defaultdict(int)
            for f in foods:
                counts[f] += 1
            meal_prefs[meal_type] = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:3]

        return {
            "favorite_foods": [
                {"name": name, "count": info["count"], "last_date": info.get("last_date")}
                for name, info in favorite_foods
            ],
            "favorite_exercises": [
                {"name": name, "count": info["count"], "total_duration": info.get("total_duration", 0)}
                for name, info in favorite_exercises
            ],
            "avg_diet_rating": avg_diet_rating,
            "avg_exercise_rating": avg_ex_rating,
            "top_food_tags": [{"tag": t, "count": c} for t, c in top_tags],
            "top_cravings": [{"keyword": k, "count": c} for k, c in top_cravings],
            "meal_preferences": meal_prefs,
            "total_food_logs": sum(h["count"] for h in self.food_history.values()),
            "total_exercise_logs": sum(h["count"] for h in self.exercise_history.values()),
        }

    def get_adjustment_suggestions(self):
        """基于偏好生成调整建议"""
        if not self.loaded:
            self.load_history()

        suggestions = []

        # 食物多样性
        total_food_logs = sum(h["count"] for h in self.food_history.values())
        unique_foods = len(self.food_history)
        if total_food_logs > 0:
            diversity = unique_foods / total_food_logs
            if diversity < 0.3:
                suggestions.append("🍽️ 食物多样性偏低，建议尝试更多种类")
            elif diversity > 0.7:
                suggestions.append("🍽️ 食物种类丰富，继续保持")

        # 蛋白质偏好
        protein_rich = sum(1 for name in self.food_history
                          if query_one("SELECT tags FROM foods WHERE name=?", (name,))
                          and "high-protein" in (query_one("SELECT tags FROM foods WHERE name=?", (name,))["tags"] or ""))
        if self.food_history and protein_rich / len(self.food_history) < 0.3:
            suggestions.append("🥩 高蛋白食物占比偏低，可适当增加")

        # 运动频率
        total_ex = sum(h["count"] for h in self.exercise_history.values())
        if total_ex < 5:
            suggestions.append("🏃 运动频率偏低，建议逐步增加")
        elif total_ex > 20:
            suggestions.append("🏃 运动频率较高，注意休息恢复")

        # 评分反馈
        avg_diet = (sum(self.diet_ratings) / len(self.diet_ratings)) if self.diet_ratings else None
        if avg_diet is not None:
            if avg_diet >= 4:
                suggestions.append("✅ 饮食方案满意度高")
            elif avg_diet <= 2.5:
                suggestions.append("⚠️ 饮食方案需调整，建议放宽或增加种类")

        avg_ex = (sum(self.exercise_ratings) / len(self.exercise_ratings)) if self.exercise_ratings else None
        if avg_ex is not None:
            if avg_ex >= 4:
                suggestions.append("✅ 运动方案满意度高")
            elif avg_ex <= 2.5:
                suggestions.append("⚠️ 运动方案需调整，建议降低强度")

        if not suggestions:
            suggestions.append("📊 继续记录，系统将更了解你的偏好")

        return suggestions


# ============================================================
# 单例
# ============================================================
_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = PreferenceEngine()
    return _engine


if __name__ == "__main__":
    from database import init_db
    init_db()
    engine = PreferenceEngine()
    engine.load_history()
    import json
    print("=== 偏好摘要 ===")
    print(json.dumps(engine.get_preference_summary(), ensure_ascii=False, indent=2, default=str))
    print("\n=== 调整建议 ===")
    for s in engine.get_adjustment_suggestions():
        print(s)
