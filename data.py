# -*- coding: utf-8 -*-
"""
食物数据库 & 运动数据库
热量单位：kcal/100g（或标注单位）；蛋白/脂肪/碳水：g/100g
"""

# ============================================================
# 食物数据库
# 字段: name, category, unit, amount, kcal, protein, fat, carbs, tags
# tags: high-iron, high-magnesium, high-calcium, high-protein,
#       warm, anti-inflammatory, complex-carb, light, etc.
# ============================================================
FOODS = [
    # ---------- 主食类 ----------
    {"name": "米饭", "category": "主食", "unit": "g", "amount": 100, "kcal": 116, "protein": 2.6, "fat": 0.3, "carbs": 25.9, "tags": ["complex-carb"]},
    {"name": "糙米", "category": "主食", "unit": "g", "amount": 100, "kcal": 111, "protein": 2.6, "fat": 0.9, "carbs": 23.5, "tags": ["complex-carb", "high-magnesium"]},
    {"name": "杂粮饭", "category": "主食", "unit": "g", "amount": 100, "kcal": 115, "protein": 3.0, "fat": 0.8, "carbs": 23.0, "tags": ["complex-carb", "high-magnesium"]},
    {"name": "面条(煮)", "category": "主食", "unit": "g", "amount": 100, "kcal": 110, "protein": 3.9, "fat": 0.4, "carbs": 22.0, "tags": []},
    {"name": "馒头", "category": "主食", "unit": "g", "amount": 100, "kcal": 223, "protein": 7.0, "fat": 1.1, "carbs": 47.0, "tags": []},
    {"name": "燕麦", "category": "主食", "unit": "g", "amount": 100, "kcal": 377, "protein": 15.0, "fat": 6.7, "carbs": 66.0, "tags": ["complex-carb", "high-magnesium", "high-fiber"]},
    {"name": "红薯", "category": "主食", "unit": "g", "amount": 100, "kcal": 90, "protein": 1.6, "fat": 0.2, "carbs": 21.0, "tags": ["complex-carb", "high-fiber"]},
    {"name": "紫薯", "category": "主食", "unit": "g", "amount": 100, "kcal": 106, "protein": 1.4, "fat": 0.2, "carbs": 24.0, "tags": ["complex-carb", "high-fiber"]},
    {"name": "玉米", "category": "主食", "unit": "g", "amount": 100, "kcal": 112, "protein": 4.0, "fat": 1.2, "carbs": 22.8, "tags": ["complex-carb"]},
    {"name": "全麦面包", "category": "主食", "unit": "g", "amount": 100, "kcal": 246, "protein": 9.0, "fat": 3.5, "carbs": 42.0, "tags": ["complex-carb"]},
    {"name": "贝果", "category": "主食", "unit": "g", "amount": 100, "kcal": 250, "protein": 9.0, "fat": 1.5, "carbs": 50.0, "tags": []},
    {"name": "泡面(干)", "category": "主食", "unit": "g", "amount": 100, "kcal": 460, "protein": 9.5, "fat": 21.0, "carbs": 60.0, "tags": ["high-sodium"]},
    {"name": "土豆", "category": "主食", "unit": "g", "amount": 100, "kcal": 81, "protein": 2.6, "fat": 0.2, "carbs": 17.8, "tags": ["complex-carb"]},
    {"name": "山药", "category": "主食", "unit": "g", "amount": 100, "kcal": 57, "protein": 1.9, "fat": 0.1, "carbs": 12.4, "tags": ["warm", "complex-carb"]},
    {"name": "芋头", "category": "主食", "unit": "g", "amount": 100, "kcal": 80, "protein": 2.2, "fat": 0.2, "carbs": 17.0, "tags": ["complex-carb"]},
    {"name": "南瓜", "category": "主食", "unit": "g", "amount": 100, "kcal": 26, "protein": 0.7, "fat": 0.1, "carbs": 6.5, "tags": ["warm", "light"]},
    {"name": "小米粥", "category": "主食", "unit": "g", "amount": 100, "kcal": 46, "protein": 1.4, "fat": 0.5, "carbs": 9.0, "tags": ["warm", "light"]},
    {"name": "粥(白米)", "category": "主食", "unit": "g", "amount": 100, "kcal": 46, "protein": 1.1, "fat": 0.3, "carbs": 10.0, "tags": ["light"]},
    {"name": "饺子(猪肉)", "category": "主食", "unit": "个", "amount": 20, "kcal": 50, "protein": 2.0, "fat": 2.0, "carbs": 5.5, "tags": []},
    {"name": "包子(肉)", "category": "主食", "unit": "个", "amount": 80, "kcal": 180, "protein": 6.0, "fat": 6.0, "carbs": 25.0, "tags": []},

    # ---------- 肉蛋类 ----------
    {"name": "鸡胸肉", "category": "肉蛋", "unit": "g", "amount": 100, "kcal": 133, "protein": 24.0, "fat": 2.0, "carbs": 0, "tags": ["high-protein", "low-fat"]},
    {"name": "鸡腿肉(去皮)", "category": "肉蛋", "unit": "g", "amount": 100, "kcal": 146, "protein": 20.0, "fat": 7.0, "carbs": 0, "tags": ["high-protein"]},
    {"name": "牛肉(瘦)", "category": "肉蛋", "unit": "g", "amount": 100, "kcal": 125, "protein": 22.0, "fat": 4.2, "carbs": 0, "tags": ["high-protein", "high-iron"]},
    {"name": "牛腩", "category": "肉蛋", "unit": "g", "amount": 100, "kcal": 250, "protein": 17.0, "fat": 20.0, "carbs": 0, "tags": ["high-iron"]},
    {"name": "猪里脊", "category": "肉蛋", "unit": "g", "amount": 100, "kcal": 155, "protein": 20.0, "fat": 7.9, "carbs": 0, "tags": ["high-protein"]},
    {"name": "猪瘦肉", "category": "肉蛋", "unit": "g", "amount": 100, "kcal": 143, "protein": 20.0, "fat": 6.2, "carbs": 1.5, "tags": ["high-protein"]},
    {"name": "羊肉", "category": "肉蛋", "unit": "g", "amount": 100, "kcal": 139, "protein": 20.0, "fat": 5.8, "carbs": 0, "tags": ["high-iron", "warm"]},
    {"name": "鸭肉", "category": "肉蛋", "unit": "g", "amount": 100, "kcal": 133, "protein": 15.5, "fat": 7.5, "carbs": 0, "tags": []},
    {"name": "猪肝", "category": "肉蛋", "unit": "g", "amount": 100, "kcal": 129, "protein": 19.3, "fat": 3.5, "carbs": 5.0, "tags": ["high-iron"]},
    {"name": "鸭血", "category": "肉蛋", "unit": "g", "amount": 100, "kcal": 50, "protein": 13.6, "fat": 0.5, "carbs": 0, "tags": ["high-iron", "low-cal"]},
    {"name": "鸡蛋", "category": "肉蛋", "unit": "个", "amount": 55, "kcal": 75, "protein": 6.5, "fat": 5.0, "carbs": 0.5, "tags": ["high-protein"]},
    {"name": "鹌鹑蛋", "category": "肉蛋", "unit": "个", "amount": 10, "kcal": 18, "protein": 1.4, "fat": 1.0, "carbs": 0.1, "tags": ["high-protein"]},
    {"name": "鸭蛋", "category": "肉蛋", "unit": "个", "amount": 65, "kcal": 105, "protein": 9.0, "fat": 7.5, "carbs": 0.5, "tags": []},
    {"name": "皮蛋", "category": "肉蛋", "unit": "个", "amount": 50, "kcal": 80, "protein": 6.0, "fat": 6.0, "carbs": 1.5, "tags": ["high-sodium"]},

    # ---------- 海鲜类 ----------
    {"name": "三文鱼", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 139, "protein": 17.2, "fat": 7.8, "carbs": 0, "tags": ["high-protein", "anti-inflammatory", "omega3"]},
    {"name": "鲈鱼", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 105, "protein": 18.6, "fat": 3.4, "carbs": 0, "tags": ["high-protein", "low-fat"]},
    {"name": "鳕鱼", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 88, "protein": 20.0, "fat": 0.5, "carbs": 0, "tags": ["high-protein", "low-fat"]},
    {"name": "虾", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 93, "protein": 18.6, "fat": 0.8, "carbs": 2.8, "tags": ["high-protein", "low-fat"]},
    {"name": "基围虾", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 101, "protein": 18.2, "fat": 1.4, "carbs": 3.9, "tags": ["high-protein"]},
    {"name": "金枪鱼", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 132, "protein": 28.0, "fat": 1.3, "carbs": 0, "tags": ["high-protein", "omega3"]},
    {"name": "带鱼", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 127, "protein": 17.7, "fat": 4.9, "carbs": 3.1, "tags": ["omega3"]},
    {"name": "黄花鱼", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 97, "protein": 17.7, "fat": 2.5, "carbs": 0, "tags": ["high-protein"]},
    {"name": "扇贝", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 60, "protein": 11.1, "fat": 0.6, "carbs": 2.6, "tags": ["high-protein", "low-fat"]},
    {"name": "鱿鱼", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 84, "protein": 17.4, "fat": 1.6, "carbs": 0, "tags": ["high-protein"]},
    {"name": "海带", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 13, "protein": 1.2, "fat": 0.1, "carbs": 2.1, "tags": ["high-iron", "low-cal", "warm"]},
    {"name": "紫菜", "category": "海鲜", "unit": "g", "amount": 100, "kcal": 250, "protein": 26.7, "fat": 1.1, "carbs": 44.1, "tags": ["high-iron", "high-magnesium"]},

    # ---------- 蔬菜类 ----------
    {"name": "西兰花", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 36, "protein": 4.1, "fat": 0.6, "carbs": 4.3, "tags": ["high-fiber", "high-calcium"]},
    {"name": "菠菜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 28, "protein": 2.6, "fat": 0.3, "carbs": 4.5, "tags": ["high-iron", "high-magnesium", "high-fiber"]},
    {"name": "油麦菜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 15, "protein": 1.4, "fat": 0.4, "carbs": 2.2, "tags": ["low-cal", "light"]},
    {"name": "生菜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 15, "protein": 1.4, "fat": 0.2, "carbs": 2.0, "tags": ["low-cal", "light"]},
    {"name": "小白菜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 15, "protein": 1.5, "fat": 0.1, "carbs": 2.7, "tags": ["low-cal", "light"]},
    {"name": "空心菜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 19, "protein": 2.2, "fat": 0.3, "carbs": 3.6, "tags": ["high-iron", "high-magnesium"]},
    {"name": "芹菜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 16, "protein": 0.8, "fat": 0.1, "carbs": 3.9, "tags": ["high-fiber", "low-cal"]},
    {"name": "韭菜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 26, "protein": 2.4, "fat": 0.4, "carbs": 4.6, "tags": ["warm", "high-fiber"]},
    {"name": "茼蒿", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 21, "protein": 3.0, "fat": 0.3, "carbs": 3.2, "tags": ["high-magnesium"]},
    {"name": "番茄", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 20, "protein": 0.9, "fat": 0.2, "carbs": 4.0, "tags": ["light", "anti-inflammatory"]},
    {"name": "黄瓜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 16, "protein": 0.8, "fat": 0.2, "carbs": 2.9, "tags": ["low-cal", "light"]},
    {"name": "胡萝卜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 39, "protein": 1.0, "fat": 0.2, "carbs": 8.8, "tags": []},
    {"name": "白萝卜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 21, "protein": 0.9, "fat": 0.1, "carbs": 5.0, "tags": ["warm", "low-cal"]},
    {"name": "冬瓜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 12, "protein": 0.4, "fat": 0.2, "carbs": 2.6, "tags": ["low-cal", "light"]},
    {"name": "丝瓜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 20, "protein": 1.0, "fat": 0.2, "carbs": 4.2, "tags": ["low-cal", "light"]},
    {"name": "苦瓜", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 19, "protein": 1.0, "fat": 0.1, "carbs": 4.0, "tags": ["low-cal"]},
    {"name": "茄子", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 23, "protein": 1.1, "fat": 0.2, "carbs": 4.9, "tags": ["low-cal"]},
    {"name": "青椒", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 22, "protein": 1.0, "fat": 0.2, "carbs": 5.2, "tags": ["high-vitamin-c"]},
    {"name": "彩椒", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 26, "protein": 1.0, "fat": 0.3, "carbs": 6.0, "tags": ["high-vitamin-c", "anti-inflammatory"]},
    {"name": "香菇", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 26, "protein": 2.2, "fat": 0.3, "carbs": 5.2, "tags": ["high-fiber"]},
    {"name": "木耳", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 27, "protein": 1.5, "fat": 0.2, "carbs": 6.0, "tags": ["high-iron", "high-fiber"]},
    {"name": "豆芽", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 18, "protein": 2.1, "fat": 0.1, "carbs": 2.8, "tags": ["low-cal"]},
    {"name": "莲藕", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 47, "protein": 1.2, "fat": 0.2, "carbs": 11.5, "tags": ["complex-carb"]},
    {"name": "玉米笋", "category": "蔬菜", "unit": "g", "amount": 100, "kcal": 26, "protein": 1.9, "fat": 0.2, "carbs": 4.8, "tags": ["low-cal"]},

    # ---------- 水果类 ----------
    {"name": "苹果", "category": "水果", "unit": "g", "amount": 100, "kcal": 53, "protein": 0.4, "fat": 0.2, "carbs": 13.5, "tags": ["light"]},
    {"name": "香蕉", "category": "水果", "unit": "g", "amount": 100, "kcal": 93, "protein": 1.4, "fat": 0.2, "carbs": 22.0, "tags": ["high-magnesium", "complex-carb"]},
    {"name": "橙子", "category": "水果", "unit": "g", "amount": 100, "kcal": 48, "protein": 0.8, "fat": 0.2, "carbs": 11.1, "tags": ["high-vitamin-c"]},
    {"name": "猕猴桃", "category": "水果", "unit": "g", "amount": 100, "kcal": 61, "protein": 0.8, "fat": 0.6, "carbs": 14.5, "tags": ["high-vitamin-c"]},
    {"name": "蓝莓", "category": "水果", "unit": "g", "amount": 100, "kcal": 57, "protein": 0.7, "fat": 0.3, "carbs": 14.5, "tags": ["anti-inflammatory", "light"]},
    {"name": "草莓", "category": "水果", "unit": "g", "amount": 100, "kcal": 32, "protein": 1.0, "fat": 0.2, "carbs": 7.1, "tags": ["low-cal", "high-vitamin-c"]},
    {"name": "葡萄", "category": "水果", "unit": "g", "amount": 100, "kcal": 45, "protein": 0.5, "fat": 0.2, "carbs": 10.3, "tags": []},
    {"name": "西瓜", "category": "水果", "unit": "g", "amount": 100, "kcal": 31, "protein": 0.6, "fat": 0.2, "carbs": 7.6, "tags": ["low-cal", "light"]},
    {"name": "火龙果", "category": "水果", "unit": "g", "amount": 100, "kcal": 55, "protein": 1.1, "fat": 0.2, "carbs": 13.0, "tags": ["high-fiber"]},
    {"name": "梨", "category": "水果", "unit": "g", "amount": 100, "kcal": 51, "protein": 0.4, "fat": 0.2, "carbs": 13.0, "tags": ["light"]},
    {"name": "桃子", "category": "水果", "unit": "g", "amount": 100, "kcal": 48, "protein": 0.9, "fat": 0.1, "carbs": 12.2, "tags": []},
    {"name": "柚子", "category": "水果", "unit": "g", "amount": 100, "kcal": 42, "protein": 0.8, "fat": 0.2, "carbs": 9.5, "tags": ["high-vitamin-c"]},
    {"name": "芒果", "category": "水果", "unit": "g", "amount": 100, "kcal": 35, "protein": 0.6, "fat": 0.2, "carbs": 8.3, "tags": []},
    {"name": "榴莲", "category": "水果", "unit": "g", "amount": 100, "kcal": 150, "protein": 1.5, "fat": 5.3, "carbs": 28.3, "tags": []},
    {"name": "红枣(干)", "category": "水果", "unit": "g", "amount": 100, "kcal": 276, "protein": 3.2, "fat": 0.5, "carbs": 67.8, "tags": ["warm", "high-iron"]},
    {"name": "桂圆干", "category": "水果", "unit": "g", "amount": 100, "kcal": 277, "protein": 5.0, "fat": 0.2, "carbs": 64.8, "tags": ["warm", "high-iron"]},

    # ---------- 豆制品类 ----------
    {"name": "豆腐", "category": "豆制品", "unit": "g", "amount": 100, "kcal": 76, "protein": 8.1, "fat": 3.7, "carbs": 4.2, "tags": ["high-protein", "high-calcium"]},
    {"name": "北豆腐", "category": "豆制品", "unit": "g", "amount": 100, "kcal": 98, "protein": 12.2, "fat": 4.8, "carbs": 2.0, "tags": ["high-protein", "high-calcium"]},
    {"name": "内酯豆腐", "category": "豆制品", "unit": "g", "amount": 100, "kcal": 50, "protein": 5.0, "fat": 1.9, "carbs": 2.9, "tags": ["high-protein", "low-cal"]},
    {"name": "豆皮", "category": "豆制品", "unit": "g", "amount": 100, "kcal": 262, "protein": 24.5, "fat": 16.0, "carbs": 18.6, "tags": ["high-protein"]},
    {"name": "腐竹", "category": "豆制品", "unit": "g", "amount": 100, "kcal": 461, "protein": 44.6, "fat": 21.7, "carbs": 22.3, "tags": ["high-protein"]},
    {"name": "豆浆(无糖)", "category": "豆制品", "unit": "ml", "amount": 100, "kcal": 31, "protein": 3.0, "fat": 1.6, "carbs": 1.2, "tags": ["high-protein", "light"]},
    {"name": "豆浆(有糖)", "category": "豆制品", "unit": "ml", "amount": 100, "kcal": 40, "protein": 1.8, "fat": 0.8, "carbs": 4.9, "tags": ["light"]},
    {"name": "鹰嘴豆", "category": "豆制品", "unit": "g", "amount": 100, "kcal": 164, "protein": 9.0, "fat": 2.6, "carbs": 27.4, "tags": ["high-protein", "complex-carb", "high-fiber"]},
    {"name": "毛豆", "category": "豆制品", "unit": "g", "amount": 100, "kcal": 131, "protein": 13.1, "fat": 5.0, "carbs": 10.5, "tags": ["high-protein", "complex-carb"]},
    {"name": "黑豆", "category": "豆制品", "unit": "g", "amount": 100, "kcal": 401, "protein": 36.0, "fat": 15.9, "carbs": 33.6, "tags": ["high-protein", "high-iron"]},
    {"name": "红豆", "category": "豆制品", "unit": "g", "amount": 100, "kcal": 324, "protein": 20.2, "fat": 0.6, "carbs": 63.4, "tags": ["high-iron", "complex-carb"]},
    {"name": "绿豆", "category": "豆制品", "unit": "g", "amount": 100, "kcal": 329, "protein": 21.6, "fat": 0.8, "carbs": 62.0, "tags": ["complex-carb"]},

    # ---------- 奶制品类 ----------
    {"name": "纯牛奶", "category": "奶制品", "unit": "ml", "amount": 250, "kcal": 135, "protein": 8.0, "fat": 8.0, "carbs": 10.0, "tags": ["high-calcium", "high-protein"]},
    {"name": "高钙纯牛奶", "category": "奶制品", "unit": "ml", "amount": 200, "kcal": 130, "protein": 8.0, "fat": 8.0, "carbs": 10.0, "tags": ["high-calcium", "high-protein"]},
    {"name": "低脂牛奶", "category": "奶制品", "unit": "ml", "amount": 250, "kcal": 100, "protein": 8.0, "fat": 2.5, "carbs": 10.0, "tags": ["high-calcium", "high-protein", "low-fat"]},
    {"name": "脱脂牛奶", "category": "奶制品", "unit": "ml", "amount": 250, "kcal": 88, "protein": 8.5, "fat": 0.5, "carbs": 12.0, "tags": ["high-calcium", "high-protein", "low-fat"]},
    {"name": "酸奶(无糖)", "category": "奶制品", "unit": "g", "amount": 100, "kcal": 72, "protein": 3.5, "fat": 3.0, "carbs": 9.0, "tags": ["high-protein", "high-calcium"]},
    {"name": "希腊酸奶(无糖)", "category": "奶制品", "unit": "g", "amount": 100, "kcal": 97, "protein": 9.0, "fat": 5.0, "carbs": 3.9, "tags": ["high-protein", "high-calcium"]},
    {"name": "奶酪", "category": "奶制品", "unit": "g", "amount": 100, "kcal": 328, "protein": 25.7, "fat": 23.5, "carbs": 3.5, "tags": ["high-calcium", "high-protein"]},
    {"name": "芝士片", "category": "奶制品", "unit": "片", "amount": 20, "kcal": 60, "protein": 4.0, "fat": 5.0, "carbs": 0.5, "tags": ["high-calcium"]},

    # ---------- 坚果类 ----------
    {"name": "杏仁", "category": "坚果", "unit": "g", "amount": 100, "kcal": 578, "protein": 21.0, "fat": 50.0, "carbs": 20.0, "tags": ["high-magnesium", "high-vitamin-e"]},
    {"name": "核桃", "category": "坚果", "unit": "g", "amount": 100, "kcal": 646, "protein": 14.9, "fat": 58.8, "carbs": 19.1, "tags": ["omega3", "anti-inflammatory"]},
    {"name": "腰果", "category": "坚果", "unit": "g", "amount": 100, "kcal": 559, "protein": 17.0, "fat": 44.0, "carbs": 30.0, "tags": ["high-magnesium"]},
    {"name": "南瓜子", "category": "坚果", "unit": "g", "amount": 100, "kcal": 559, "protein": 30.0, "fat": 49.0, "carbs": 10.0, "tags": ["high-magnesium", "high-iron", "zinc"]},
    {"name": "奇亚籽", "category": "坚果", "unit": "g", "amount": 100, "kcal": 486, "protein": 17.0, "fat": 31.0, "carbs": 42.0, "tags": ["omega3", "high-fiber"]},
    {"name": "亚麻籽", "category": "坚果", "unit": "g", "amount": 100, "kcal": 534, "protein": 18.0, "fat": 42.0, "carbs": 29.0, "tags": ["omega3", "high-fiber"]},
    {"name": "花生", "category": "坚果", "unit": "g", "amount": 100, "kcal": 567, "protein": 25.8, "fat": 49.2, "carbs": 16.1, "tags": []},
    {"name": "混合坚果", "category": "坚果", "unit": "g", "amount": 30, "kcal": 180, "protein": 6.0, "fat": 15.0, "carbs": 8.0, "tags": ["high-magnesium", "omega3"]},

    # ---------- 零食/其他 ----------
    {"name": "栗子", "category": "零食", "unit": "g", "amount": 100, "kcal": 200, "protein": 4.2, "fat": 0.7, "carbs": 44.0, "tags": ["complex-carb", "warm"]},
    {"name": "黑巧克力(85%)", "category": "零食", "unit": "g", "amount": 100, "kcal": 540, "protein": 9.0, "fat": 38.0, "carbs": 45.0, "tags": ["high-magnesium", "anti-inflammatory"]},
    {"name": "牛奶巧克力", "category": "零食", "unit": "g", "amount": 100, "kcal": 535, "protein": 7.7, "fat": 30.0, "carbs": 59.0, "tags": []},
    {"name": "糖葫芦", "category": "零食", "unit": "串", "amount": 1, "kcal": 150, "protein": 0.5, "fat": 0.2, "carbs": 36.0, "tags": ["sugar"]},
    {"name": "蛋糕(奶油)", "category": "零食", "unit": "块", "amount": 80, "kcal": 320, "protein": 4.0, "fat": 18.0, "carbs": 38.0, "tags": ["sugar", "high-fat"]},
    {"name": "饼干", "category": "零食", "unit": "g", "amount": 100, "kcal": 480, "protein": 8.0, "fat": 20.0, "carbs": 70.0, "tags": ["sugar"]},
    {"name": "薯片", "category": "零食", "unit": "g", "amount": 100, "kcal": 548, "protein": 7.0, "fat": 36.0, "carbs": 50.0, "tags": ["sugar", "high-fat", "high-sodium"]},
    {"name": "冰淇淋", "category": "零食", "unit": "个", "amount": 80, "kcal": 180, "protein": 3.0, "fat": 9.0, "carbs": 22.0, "tags": ["sugar", "high-fat"]},
    {"name": "红豆沙", "category": "零食", "unit": "碗", "amount": 200, "kcal": 180, "protein": 4.0, "fat": 0.5, "carbs": 40.0, "tags": ["sugar", "warm"]},
    {"name": "汤圆", "category": "零食", "unit": "个", "amount": 20, "kcal": 50, "protein": 1.0, "fat": 2.0, "carbs": 8.0, "tags": ["sugar"]},
    {"name": "月饼", "category": "零食", "unit": "个", "amount": 100, "kcal": 420, "protein": 8.0, "fat": 18.0, "carbs": 58.0, "tags": ["sugar", "high-fat"]},

    # ---------- 饮品类 ----------
    {"name": "橙汁(鲜榨)", "category": "饮品", "unit": "ml", "amount": 250, "kcal": 120, "protein": 1.0, "fat": 0.3, "carbs": 28.0, "tags": ["high-vitamin-c"]},
    {"name": "橙汁(瓶装)", "category": "饮品", "unit": "ml", "amount": 250, "kcal": 110, "protein": 0.5, "fat": 0, "carbs": 26.0, "tags": ["high-vitamin-c", "sugar"]},
    {"name": "奶茶(全糖)", "category": "饮品", "unit": "ml", "amount": 500, "kcal": 350, "protein": 2.0, "fat": 10.0, "carbs": 60.0, "tags": ["sugar", "high-fat"]},
    {"name": "奶茶(三分糖)", "category": "饮品", "unit": "ml", "amount": 500, "kcal": 220, "protein": 2.0, "fat": 10.0, "carbs": 35.0, "tags": ["sugar"]},
    {"name": "美式咖啡", "category": "饮品", "unit": "ml", "amount": 350, "kcal": 5, "protein": 0.3, "fat": 0, "carbs": 0.5, "tags": ["low-cal"]},
    {"name": "拿铁", "category": "饮品", "unit": "ml", "amount": 350, "kcal": 150, "protein": 6.0, "fat": 8.0, "carbs": 12.0, "tags": ["high-calcium"]},
    {"name": "可乐", "category": "饮品", "unit": "ml", "amount": 330, "kcal": 140, "protein": 0, "fat": 0, "carbs": 35.0, "tags": ["sugar"]},
    {"name": "气泡水(无糖)", "category": "饮品", "unit": "ml", "amount": 330, "kcal": 0, "protein": 0, "fat": 0, "carbs": 0, "tags": ["low-cal"]},
    {"name": "红糖姜茶", "category": "饮品", "unit": "杯", "amount": 250, "kcal": 40, "protein": 0, "fat": 0, "carbs": 10.0, "tags": ["warm"]},
    {"name": "红枣枸杞茶", "category": "饮品", "unit": "杯", "amount": 250, "kcal": 30, "protein": 0.5, "fat": 0.1, "carbs": 7.0, "tags": ["warm", "high-iron"]},
    {"name": "洋甘菊茶", "category": "饮品", "unit": "杯", "amount": 250, "kcal": 2, "protein": 0, "fat": 0, "carbs": 0, "tags": ["warm", "sleep-aid"]},

    # ---------- 油脂/调料 ----------
    {"name": "橄榄油", "category": "油脂", "unit": "g", "amount": 10, "kcal": 90, "protein": 0, "fat": 10.0, "carbs": 0, "tags": ["anti-inflammatory"]},
    {"name": "花生油", "category": "油脂", "unit": "g", "amount": 10, "kcal": 90, "protein": 0, "fat": 10.0, "carbs": 0, "tags": []},
    {"name": "芝麻油", "category": "油脂", "unit": "g", "amount": 10, "kcal": 90, "protein": 0, "fat": 10.0, "carbs": 0, "tags": []},
    {"name": "酱油", "category": "调料", "unit": "ml", "amount": 10, "kcal": 8, "protein": 1.0, "fat": 0, "carbs": 1.0, "tags": ["high-sodium"]},
    {"name": "盐", "category": "调料", "unit": "g", "amount": 5, "kcal": 0, "protein": 0, "fat": 0, "carbs": 0, "tags": ["high-sodium"]},
    {"name": "白糖", "category": "调料", "unit": "g", "amount": 10, "kcal": 40, "protein": 0, "fat": 0, "carbs": 10.0, "tags": ["sugar"]},
    {"name": "蜂蜜", "category": "调料", "unit": "g", "amount": 10, "kcal": 32, "protein": 0, "fat": 0, "carbs": 8.0, "tags": ["sugar"]},

    # ---------- 外卖/餐厅 ----------
    {"name": "麻辣烫(一碗)", "category": "餐厅", "unit": "份", "amount": 500, "kcal": 450, "protein": 15.0, "fat": 12.0, "carbs": 60.0, "tags": ["high-sodium"]},
    {"name": "麻辣香锅", "category": "餐厅", "unit": "份", "amount": 500, "kcal": 650, "protein": 20.0, "fat": 35.0, "carbs": 45.0, "tags": ["high-fat", "high-sodium"]},
    {"name": "黄焖鸡米饭", "category": "餐厅", "unit": "份", "amount": 600, "kcal": 600, "protein": 25.0, "fat": 20.0, "carbs": 75.0, "tags": ["high-sodium"]},
    {"name": "沙县小吃(拌面+蒸饺)", "category": "餐厅", "unit": "份", "amount": 500, "kcal": 550, "protein": 18.0, "fat": 15.0, "carbs": 80.0, "tags": ["high-sodium"]},
    {"name": "兰州拉面", "category": "餐厅", "unit": "份", "amount": 550, "kcal": 520, "protein": 20.0, "fat": 12.0, "carbs": 80.0, "tags": ["high-sodium"]},
    {"name": "麦当劳(巨无霸套餐)", "category": "餐厅", "unit": "份", "amount": 1, "kcal": 950, "protein": 30.0, "fat": 40.0, "carbs": 100.0, "tags": ["high-fat", "high-sodium"]},
    {"name": "肯德基(香辣鸡腿堡套餐)", "category": "餐厅", "unit": "份", "amount": 1, "kcal": 850, "protein": 25.0, "fat": 35.0, "carbs": 90.0, "tags": ["high-fat", "high-sodium"]},
    {"name": "赛百味(鸡肉三明治)", "category": "餐厅", "unit": "份", "amount": 1, "kcal": 400, "protein": 25.0, "fat": 10.0, "carbs": 45.0, "tags": ["high-protein"]},
    {"name": "寿司(6个)", "category": "餐厅", "unit": "份", "amount": 300, "kcal": 350, "protein": 15.0, "fat": 5.0, "carbs": 60.0, "tags": ["light"]},
    {"name": "轻食沙拉(鸡胸肉)", "category": "餐厅", "unit": "份", "amount": 350, "kcal": 300, "protein": 28.0, "fat": 8.0, "carbs": 25.0, "tags": ["high-protein", "light", "anti-inflammatory"]},
    {"name": "奈雪(霸气橙子)", "category": "餐厅", "unit": "杯", "amount": 500, "kcal": 200, "protein": 1.0, "fat": 0, "carbs": 48.0, "tags": ["sugar", "high-vitamin-c"]},
    {"name": "奈雪(霸气草莓)", "category": "餐厅", "unit": "杯", "amount": 500, "kcal": 220, "protein": 1.0, "fat": 0, "carbs": 52.0, "tags": ["sugar"]},
    {"name": "帕雀斯(牛肉芝士贝果)", "category": "餐厅", "unit": "个", "amount": 120, "kcal": 400, "protein": 18.0, "fat": 15.0, "carbs": 48.0, "tags": ["high-protein"]},
    {"name": "星巴克(馥芮白)", "category": "餐厅", "unit": "杯", "amount": 470, "kcal": 180, "protein": 10.0, "fat": 9.0, "carbs": 15.0, "tags": ["high-calcium"]},
    {"name": "星巴克(星冰乐)", "category": "餐厅", "unit": "杯", "amount": 470, "kcal": 320, "protein": 5.0, "fat": 12.0, "carbs": 50.0, "tags": ["sugar", "high-fat"]},
]

# ============================================================
# 运动数据库 (MET 值)
# 热量 = MET × 体重(kg) × 时长(h)
# ============================================================
EXERCISES = [
    # ---------- 日常活动 ----------
    {"name": "散步", "category": "日常", "met": 3.0, "tags": ["low-intensity"]},
    {"name": "快走", "category": "日常", "met": 4.3, "tags": ["low-intensity", "cardio"]},
    {"name": "爬楼梯", "category": "日常", "met": 8.0, "tags": ["cardio"]},
    {"name": "家务", "category": "日常", "met": 3.0, "tags": ["low-intensity"]},
    {"name": "站立办公", "category": "日常", "met": 1.8, "tags": ["low-intensity"]},
    {"name": "骑车(通勤)", "category": "日常", "met": 4.0, "tags": ["cardio"]},

    # ---------- 有氧运动 ----------
    {"name": "慢跑", "category": "有氧", "met": 7.0, "tags": ["cardio"]},
    {"name": "跑步(8km/h)", "category": "有氧", "met": 8.3, "tags": ["cardio"]},
    {"name": "跑步(10km/h)", "category": "有氧", "met": 10.0, "tags": ["cardio"]},
    {"name": "跳绳", "category": "有氧", "met": 11.0, "tags": ["cardio", "high-intensity"]},
    {"name": "游泳(休闲)", "category": "有氧", "met": 6.0, "tags": ["cardio", "full-body"]},
    {"name": "游泳(蛙泳)", "category": "有氧", "met": 8.0, "tags": ["cardio", "full-body"]},
    {"name": "动感单车", "category": "有氧", "met": 7.0, "tags": ["cardio"]},
    {"name": "椭圆机", "category": "有氧", "met": 5.0, "tags": ["cardio", "low-impact"]},
    {"name": "划船机", "category": "有氧", "met": 7.0, "tags": ["cardio", "full-body"]},
    {"name": "有氧操", "category": "有氧", "met": 6.0, "tags": ["cardio"]},
    {"name": "健身操(中强度)", "category": "有氧", "met": 5.0, "tags": ["cardio"]},
    {"name": "HIIT", "category": "有氧", "met": 8.0, "tags": ["cardio", "high-intensity"]},
    {"name": "跳舞", "category": "有氧", "met": 5.0, "tags": ["cardio"]},
    {"name": "爬坡走", "category": "有氧", "met": 5.5, "tags": ["cardio"]},
    {"name": "登山", "category": "有氧", "met": 6.0, "tags": ["cardio"]},

    # ---------- 力量训练 ----------
    {"name": "力量训练(全身)", "category": "力量", "met": 5.0, "tags": ["strength", "full-body"]},
    {"name": "力量训练(上肢)", "category": "力量", "met": 5.0, "tags": ["strength"]},
    {"name": "力量训练(下肢)", "category": "力量", "met": 5.5, "tags": ["strength"]},
    {"name": "深蹲", "category": "力量", "met": 5.5, "tags": ["strength", "lower-body"]},
    {"name": "硬拉", "category": "力量", "met": 5.5, "tags": ["strength", "full-body"]},
    {"name": "卧推", "category": "力量", "met": 5.0, "tags": ["strength", "upper-body"]},
    {"name": "哑铃训练", "category": "力量", "met": 5.0, "tags": ["strength"]},
    {"name": "弹力带训练", "category": "力量", "met": 4.5, "tags": ["strength", "low-impact"]},
    {"name": "引体向上", "category": "力量", "met": 6.0, "tags": ["strength", "upper-body"]},
    {"name": "臀桥/臀推", "category": "力量", "met": 5.0, "tags": ["strength", "lower-body"]},
    {"name": "平板支撑", "category": "力量", "met": 3.8, "tags": ["strength", "core"]},
    {"name": "核心训练", "category": "力量", "met": 4.0, "tags": ["strength", "core"]},
    {"name": "壶铃训练", "category": "力量", "met": 6.0, "tags": ["strength", "full-body"]},
    {"name": "普拉提", "category": "力量", "met": 3.0, "tags": ["strength", "core", "low-impact"]},
    {"name": "CrossFit", "category": "力量", "met": 8.0, "tags": ["strength", "high-intensity"]},

    # ---------- 柔韧/恢复 ----------
    {"name": "瑜伽", "category": "柔韧", "met": 2.5, "tags": ["flexibility", "low-intensity", "relax"]},
    {"name": "阴瑜伽", "category": "柔韧", "met": 2.0, "tags": ["flexibility", "low-intensity", "relax"]},
    {"name": "拉伸", "category": "柔韧", "met": 2.3, "tags": ["flexibility", "low-intensity", "recover"]},
    {"name": "泡沫轴放松", "category": "柔韧", "met": 2.5, "tags": ["flexibility", "recover"]},
    {"name": "冥想", "category": "柔韧", "met": 1.5, "tags": ["relax", "sleep-aid"]},
    {"name": "八段锦", "category": "柔韧", "met": 3.0, "tags": ["flexibility", "warm", "low-intensity"]},
    {"name": "太极", "category": "柔韧", "met": 3.0, "tags": ["flexibility", "low-intensity", "relax"]},
]

# 经期各阶段饮食营养重点标签
PHASE_NUTRIENT_TAGS = {
    "menstrual": ["high-iron", "high-magnesium", "anti-inflammatory", "omega3", "warm", "complex-carb", "high-calcium"],
    "follicular": ["high-protein", "high-fiber", "anti-inflammatory", "complex-carb", "high-vitamin-c"],
    "ovulation": ["high-protein", "anti-inflammatory", "high-fiber", "omega3", "high-vitamin-c"],
    "luteal": ["high-magnesium", "complex-carb", "high-iron", "anti-inflammatory", "high-calcium", "warm"],
}
