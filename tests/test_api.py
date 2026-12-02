# -*- coding: utf-8 -*-
"""
自测脚本：用 Flask test_client 覆盖 API 正常流程 + 边界/极端输入。
运行：python3 tests/test_api.py
"""
import os
import sys
import tempfile
import shutil

# 必须在导入 app 之前设置，database.py / app.py 在导入时读取
_TMP = tempfile.mkdtemp(prefix="fitness-test-")
os.environ["DATABASE_PATH"] = os.path.join(_TMP, "test.db")
os.environ["UPLOAD_DIR"] = os.path.join(_TMP, "uploads")
os.environ["DATA_DIR"] = _TMP
os.environ["SECRET_KEY"] = "test-secret-key"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

import app as app_module  # noqa: E402

client = app_module.app.test_client()

_PASSED = []
_FAILED = []


def check(name, cond, detail=""):
    if cond:
        _PASSED.append(name)
        print(f"  PASS  {name}")
    else:
        _FAILED.append((name, detail))
        print(f"  FAIL  {name}  {detail}")


def post(path, data, c=None):
    return (c or client).post(path, json=data)


def put(path, data, c=None):
    return (c or client).put(path, json=data)


def get(path, c=None):
    return (c or client).get(path)


def delete(path, c=None):
    return (c or client).delete(path)


def body(resp):
    return resp.get_json() or {}


print("== 1. 注册 / 登录 ==")
r = post("/api/register", {"username": "u1", "password": "123456", "gender": "female"})
check("注册成功", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")

r = post("/api/register", {"username": "u1", "password": "123456"})
check("重复用户名 409", r.status_code == 409, f"{r.status_code}")

r = post("/api/register", {"username": "a", "password": "123456"})
check("用户名过短 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/register", {"username": "u2", "password": "123"})
check("密码过短 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/register", {"username": "u2", "password": "123456", "email": "bad@@x"})
check("邮箱格式 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/register", {"username": "u2", "password": "123456", "gender": "x"})
check("非法性别 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/register", {"username": "u2", "password": "123456", "email": "u2@x.com"})
check("第二个用户注册成功", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")

r = get("/api/me")
check("已登录 me", body(r).get("logged_in") is True, f"{body(r)}")

# 未登录访问
anon = app_module.app.test_client()
r = get("/api/profile", c=anon)
check("未登录 401", r.status_code == 401, f"{r.status_code}")

print("== 2. 档案 ==")
r = get("/api/profile")
d = body(r).get("data") or {}
check("档案默认存在", r.status_code == 200 and d.get("id") is not None, f"{r.status_code} {body(r)}")
check("档案含 bmr/tdee", d.get("bmr") and d.get("tdee_computed"), f"{d.get('bmr')} {d.get('tdee_computed')}")

r = put("/api/profile", {"height_cm": 170, "weight_kg": 60, "name": "小语"})
check("档案更新成功", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")

r = get("/api/profile")
d = body(r).get("data") or {}
check("档案已生效", d.get("height_cm") == 170 and d.get("weight_kg") == 60, f"{d.get('height_cm')} {d.get('weight_kg')}")

r = put("/api/profile", {"height_cm": "abc"})
check("非数字身高 400", r.status_code == 400, f"{r.status_code} {body(r)}")

r = put("/api/profile", {"height_cm": 9999})
check("身高被钳制", r.status_code == 200, f"{r.status_code} {body(r)}")
d = body(get("/api/profile")).get("data") or {}
check("身高上限 230", d.get("height_cm") == 230, f"{d.get('height_cm')}")

r = put("/api/profile", {"gender": "unknown"})
check("非法性别 400", r.status_code == 400, f"{r.status_code}")

r = put("/api/profile", {"last_period_start": "2026-13-01"})
check("非法日期 400", r.status_code == 400, f"{r.status_code}")

r = put("/api/profile", {"last_period_start": ""})
check("清空日期 OK", r.status_code == 200, f"{r.status_code} {body(r)}")

r = put("/api/profile", {"last_period_start": "2026-02-01"})
check("合法日期 OK", r.status_code == 200, f"{r.status_code}")

r = put("/api/profile", {"id": 999, "user_id": 1, "password_hash": "x", "height_cm": 160})
check("非法字段被忽略", r.status_code == 200, f"{r.status_code} {body(r)}")
d = body(get("/api/profile")).get("data") or {}
check("非法字段未写入", d.get("height_cm") == 160 and "password_hash" not in d, f"{d.get('height_cm')}")

print("== 3. 饮食记录 ==")
r = post("/api/food-logs", {"food_name": "鸡胸肉", "amount": 150, "meal_type": "lunch"})
check("添加记录成功", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")

r = post("/api/food-logs", {"food_name": ""})
check("空名称 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/food-logs", {"food_name": "x" * 51})
check("超长名称 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/food-logs", {"food_name": "测试", "date": "2026-02-30"})
check("不存在日期 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/food-logs", {"food_name": "测试", "date": "2026-1-1"})
check("非标准日期 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/food-logs", {"food_name": "测试", "amount": 0})
check("数量为 0 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/food-logs", {"food_name": "测试", "amount": -5})
check("负数量 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/food-logs", {"food_name": "测试", "amount": "abc"})
check("非数字数量用默认值", r.status_code == 200, f"{r.status_code} {body(r)}")

r = post("/api/food-logs", {"food_name": "测试", "meal_type": "midnight"})
check("非法餐次 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/food-logs", {"food_name": "不存在的食物XYZ", "kcal": 100, "protein": 5})
check("库外食物回退热量", r.status_code == 200 and body(r)["data"]["kcal"] == 100, f"{r.status_code} {body(r)}")

r = get("/api/food-logs")
check("查询记录成功", r.status_code == 200 and isinstance(body(r).get("data"), list), f"{r.status_code}")
log_id = (body(r).get("data") or [{}])[0].get("id")
check("有记录可删", log_id is not None, f"{log_id}")

r = get("/api/food-logs?date=bad")
check("查询非法日期 400", r.status_code == 400, f"{r.status_code}")

r = delete(f"/api/food-logs/{log_id}")
check("删除自己的记录", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")

r = delete("/api/food-logs/999999")
check("删除不存在 403", r.status_code == 403, f"{r.status_code}")

# 编辑饮食记录
r = post("/api/food-logs", {"food_name": "米饭", "amount": 200, "meal_type": "lunch"})
edit_food_id = body(r).get("data", {}).get("id")
check("准备可编辑记录", edit_food_id is not None, f"{edit_food_id}")

r = put(f"/api/food-logs/{edit_food_id}", {"amount": 300, "meal_type": "dinner", "notes": "改了"})
check("编辑饮食记录 200", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")

foods = body(get("/api/food-logs")).get("data") or []
edited = next((f for f in foods if f.get("id") == edit_food_id), None)
check("编辑后数量生效", edited and abs(edited.get("amount") - 300) < 1e-6, f"{edited}")
check("编辑后餐次生效", edited and edited.get("meal_type") == "dinner", f"{edited}")
check("编辑后备注生效", edited and edited.get("notes") == "改了", f"{edited}")
check("编辑后热量重算", edited and edited.get("kcal") == 348, f"{edited}")
check("编辑后 updated_at 存在", edited and edited.get("updated_at"), f"{edited}")

r = put(f"/api/food-logs/{edit_food_id}", {"amount": 0})
check("编辑数量 0 400", r.status_code == 400, f"{r.status_code}")

r = put(f"/api/food-logs/{edit_food_id}", {"date": "bad"})
check("编辑非法日期 400", r.status_code == 400, f"{r.status_code}")

r = put(f"/api/food-logs/{edit_food_id}", {"meal_type": "midnight"})
check("编辑非法餐次 400", r.status_code == 400, f"{r.status_code}")

r = put("/api/food-logs/999999", {"amount": 100})
check("编辑不存在 403", r.status_code == 403, f"{r.status_code}")

r = put(f"/api/food-logs/{edit_food_id}", {"amount": 100}, c=anon)
check("未登录编辑 401", r.status_code == 401, f"{r.status_code}")

print("== 4. 运动记录 ==")
r = post("/api/exercise-logs", {"exercise_name": "跑步", "duration_min": 30})
check("添加运动成功", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")

r = post("/api/exercise-logs", {"exercise_name": "跑步", "duration_min": 0})
check("时长 0 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/exercise-logs", {"exercise_name": "跑步", "duration_min": 2000})
check("时长超限 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/exercise-logs", {"exercise_name": "跑步", "intensity": "ultra"})
check("非法强度 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/exercise-logs", {"exercise_name": "跑步", "date": "bad"})
check("非法日期 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/exercise-logs", {"exercise_name": "未知运动", "met": 0})
check("MET 非法回退", r.status_code == 200, f"{r.status_code} {body(r)}")

# 编辑运动记录
r = post("/api/exercise-logs", {"exercise_name": "跑步", "duration_min": 30})
edit_ex_id = body(r).get("data", {}).get("id")
check("准备可编辑运动", edit_ex_id is not None, f"{edit_ex_id}")

r = put(f"/api/exercise-logs/{edit_ex_id}", {"duration_min": 60, "intensity": "high"})
check("编辑运动记录 200", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")

exs = body(get("/api/exercise-logs")).get("data") or []
edited_ex = next((e for e in exs if e.get("id") == edit_ex_id), None)
check("编辑后时长生效", edited_ex and abs(edited_ex.get("duration_min") - 60) < 1e-6, f"{edited_ex}")
check("编辑后强度生效", edited_ex and edited_ex.get("intensity") == "high", f"{edited_ex}")
check("编辑后消耗重算", edited_ex and edited_ex.get("calories_burned") > 0, f"{edited_ex}")
check("运动编辑后 updated_at 存在", edited_ex and edited_ex.get("updated_at"), f"{edited_ex}")

r = put(f"/api/exercise-logs/{edit_ex_id}", {"duration_min": 0})
check("编辑时长 0 400", r.status_code == 400, f"{r.status_code}")

r = put(f"/api/exercise-logs/{edit_ex_id}", {"intensity": "ultra"})
check("编辑非法强度 400", r.status_code == 400, f"{r.status_code}")

r = put("/api/exercise-logs/999999", {"duration_min": 10})
check("编辑不存在运动 403", r.status_code == 403, f"{r.status_code}")

r = put(f"/api/exercise-logs/{edit_ex_id}", {"duration_min": 10}, c=anon)
check("未登录编辑运动 401", r.status_code == 401, f"{r.status_code}")

print("== 5. 身体数据 ==")
r = post("/api/body-logs", {})
check("全空 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/body-logs", {"weight_kg": -1})
check("负体重 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/body-logs", {"weight_kg": "abc"})
check("非数字体重 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/body-logs", {"weight_kg": 58.5, "waist_cm": 66})
check("有效数据 200", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")

d = body(get("/api/profile")).get("data") or {}
check("体重同步到档案", d.get("weight_kg") == 58.5, f"{d.get('weight_kg')}")

r = post("/api/body-logs", {"weight_kg": 5000})
check("体重被钳制 200", r.status_code == 200, f"{r.status_code}")

print("== 6. 每日反馈 ==")
r = post("/api/feedback", {"date": "bad"})
check("非法日期 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/feedback", {"hunger_level": 9, "energy_level": -3, "sleep_hours": 30})
check("评分被钳制 200", r.status_code == 200, f"{r.status_code} {body(r)}")
fb = body(get("/api/feedback")).get("data") or {}
check("hunger 上限 5", fb.get("hunger_level") == 5, f"{fb.get('hunger_level')}")
check("energy 下限 1", fb.get("energy_level") == 1, f"{fb.get('energy_level')}")
check("睡眠上限 24", fb.get("sleep_hours") == 24, f"{fb.get('sleep_hours')}")

r = post("/api/feedback", {"hunger_level": 3})
check("同日更新 200", r.status_code == 200, f"{r.status_code}")
fb = body(get("/api/feedback")).get("data") or {}
check("更新后 hunger=3", fb.get("hunger_level") == 3, f"{fb.get('hunger_level')}")

print("== 7. 推荐反馈 ==")
r = post("/api/recommendation-feedback", {"type": "bad"})
check("非法类型 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/recommendation-feedback", {"type": "diet", "date": "bad"})
check("非法日期 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/recommendation-feedback", {"type": "diet", "rating": 99})
check("评分钳制 200", r.status_code == 200, f"{r.status_code} {body(r)}")

print("== 8. 经期 ==")
r = post("/api/period", {})
check("缺开始日期 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/period", {"start_date": "bad"})
check("非法日期 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/period", {"start_date": "2026-03-01", "end_date": "2026-03-05", "flow_level": 9})
check("经期记录 200", r.status_code == 200, f"{r.status_code} {body(r)}")

d = body(get("/api/profile")).get("data") or {}
check("last_period_start 同步", d.get("last_period_start") == "2026-03-01", f"{d.get('last_period_start')}")

# 经期记录列表 / 删除
r = get("/api/period")
periods = body(r).get("data") or []
check("查询经期记录 200", r.status_code == 200 and len(periods) == 1, f"{r.status_code} {periods}")
check("经期记录内容正确", periods and periods[0].get("start_date") == "2026-03-01", f"{periods}")
check("经期记录含结束日期", periods and periods[0].get("end_date") == "2026-03-05", f"{periods}")

period_id = periods[0].get("id") if periods else None
r = delete(f"/api/period/{period_id}")
check("删除经期记录 200", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")
r = get("/api/period")
check("删除后经期列表为空", len(body(r).get("data") or []) == 0, f"{body(r)}")
r = delete("/api/period/999999")
check("删除不存在经期 403", r.status_code == 403, f"{r.status_code}")

print("== 9. 地图足迹 ==")
r = post("/api/map-markers", {"map_type": "beijing", "lat": 39.9, "lng": 116.4, "name": "故宫", "visit_date": "2026-05-01", "emoji": "❤️"})
check("添加标记 200", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")
mid = body(r).get("data", {}).get("id")
check("返回 id", mid is not None, f"{mid}")

r = post("/api/map-markers", {"map_type": "beijing", "lat": 91, "lng": 116.4, "name": "x"})
check("纬度越界 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/map-markers", {"map_type": "beijing", "lat": 39.9, "lng": 200, "name": "x"})
check("经度越界 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/map-markers", {"map_type": "beijing", "lat": 39.9, "lng": 116.4})
check("缺名称 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/map-markers", {"map_type": "beijing", "lat": 39.9, "lng": 116.4, "name": "x", "visit_date": "bad"})
check("非法到访日期 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/map-markers", {"map_type": "mars", "lat": 1, "lng": 1, "name": "x"})
check("非法地图类型 400", r.status_code == 400, f"{r.status_code}")

r = get("/api/map-markers?type=beijing")
markers = body(r).get("data") or []
check("查询到 1 个标记", len(markers) == 1, f"{len(markers)}")
check("标记含 visit_date", markers and markers[0].get("visit_date") == "2026-05-01", f"{markers}")

r = get("/api/map-markers?type=bad")
check("查询非法类型 400", r.status_code == 400, f"{r.status_code}")

# 编辑
r = put(f"/api/map-markers/{mid}", {"name": "故宫博物院", "visit_date": "2026-06-01", "lat": 39.9163, "lng": 116.3972})
check("编辑标记 200", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")
markers = body(get("/api/map-markers?type=beijing")).get("data") or []
check("名称已改", markers and markers[0].get("name") == "故宫博物院", f"{markers}")
check("日期已改", markers and markers[0].get("visit_date") == "2026-06-01", f"{markers}")
check("坐标已改", markers and abs(markers[0].get("lat") - 39.9163) < 1e-6, f"{markers}")
check("有 updated_at", markers and markers[0].get("updated_at"), f"{markers}")

r = put(f"/api/map-markers/{mid}", {"visit_date": "bad"})
check("编辑非法日期 400", r.status_code == 400, f"{r.status_code}")

r = put(f"/api/map-markers/{mid}", {"name": ""})
check("编辑空名称 400", r.status_code == 400, f"{r.status_code}")

r = put(f"/api/map-markers/{mid}", {"id": 1, "user_id": 2})
check("编辑非法字段被忽略→无有效字段 400", r.status_code == 400, f"{r.status_code} {body(r)}")

r = put("/api/map-markers/999999", {"name": "x"})
check("编辑不存在 404", r.status_code == 404, f"{r.status_code}")

r = put(f"/api/map-markers/{mid}", {"name": "hack"}, c=anon)
check("未登录编辑 401", r.status_code == 401, f"{r.status_code}")

# 删除
r = delete(f"/api/map-markers/{mid}")
check("删除标记 200", r.status_code == 200, f"{r.status_code} {body(r)}")
r = delete(f"/api/map-markers/{mid}")
check("重复删除 404", r.status_code == 404, f"{r.status_code}")

print("== 10. 恋爱日历 ==")
r = post("/api/love-calendar", {})
check("缺日期 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/love-calendar", {"anniversary_date": "bad"})
check("非法日期 400", r.status_code == 400, f"{r.status_code}")

r = post("/api/love-calendar", {"anniversary_date": "2024-02-14", "partner_name": "宝贝"})
check("保存 200", r.status_code == 200, f"{r.status_code} {body(r)}")

r = get("/api/love-calendar")
d = body(r).get("data") or {}
check("查询成功", r.status_code == 200 and d.get("anniversary_date") == "2024-02-14", f"{r.status_code} {d}")
check("天数已计算", isinstance(d.get("days_together"), int), f"{d.get('days_together')}")

print("== 11. 汇总 / 历史 / 阶段 / 方案 ==")
r = get("/api/daily-summary")
check("汇总 200", r.status_code == 200 and "data" in body(r), f"{r.status_code} {body(r)}")

r = get("/api/daily-summary?date=bad")
check("汇总非法日期 400", r.status_code == 400, f"{r.status_code}")

r = get("/api/history?days=0")
check("days=0 不报错", r.status_code == 200, f"{r.status_code}")
r = get("/api/history?days=999999")
check("days 超大不报错", r.status_code == 200, f"{r.status_code}")
r = get("/api/history?days=abc")
check("days 非数字 400", r.status_code == 400, f"{r.status_code}")

r = get("/api/phase")
check("阶段 200", r.status_code == 200 and "data" in body(r), f"{r.status_code} {body(r)}")
r = get("/api/phase?date=bad")
check("阶段非法日期 400", r.status_code == 400, f"{r.status_code}")

r = get("/api/plan")
check("方案 200", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")
plan = body(r).get("data") or {}
check("方案含 diet", "diet" in plan, f"{list(plan.keys())}")
r = get("/api/plan?date=bad")
check("方案非法日期 400", r.status_code == 400, f"{r.status_code}")

print("== 12. 搭子 ==")
r = post("/api/buddies/add", {"username": "nobody"})
check("加不存在用户 404", r.status_code == 404, f"{r.status_code}")
r = post("/api/buddies/add", {"username": "u2"})
check("加自己 400", r.status_code == 400, f"{r.status_code} {body(r)}")
r = post("/api/buddies/add", {"username": "u1"})
check("加搭子成功", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")
r = get("/api/buddies")
check("搭子列表 1 人", len(body(r).get("data") or []) == 1, f"{body(r)}")
r = get("/api/buddy-logs?buddy_id=999")
check("非搭子 403", r.status_code == 403, f"{r.status_code}")
r = get("/api/buddy-logs")
check("缺 buddy_id 400", r.status_code == 400, f"{r.status_code}")

print("== 13. 搜索 / 路由 ==")
r = get("/api/foods/search?q=")
check("空搜索返回空", body(r).get("data") == [], f"{body(r)}")
r = get("/api/foods/search?q=%27%20OR%201%3D1--")
check("SQL 注入式搜索不崩", r.status_code == 200, f"{r.status_code}")
r = get("/api/foods/all?category=不存在")
check("空分类返回空", body(r).get("data") == [], f"{body(r)}")
r = get("/api/exercises/all")
check("运动库 200", r.status_code == 200, f"{r.status_code}")

r = get("/api/nonexistent")
check("404 处理", r.status_code == 404, f"{r.status_code}")

print("== 14. 上传 ==")
r = post("/api/upload", {})
check("无文件 400", r.status_code == 400, f"{r.status_code}")

print("== 15. 高德地图配置 ==")
r = get("/api/amap-config")
check("查询配置 200", r.status_code == 200 and "data" in body(r), f"{r.status_code} {body(r)}")
check("默认未配置", body(r).get("data", {}).get("configured") is False, f"{body(r)}")

r = put("/api/amap-config", {"key": "test-key-123", "security_code": "sec-1"})
check("保存配置 200", r.status_code == 200 and body(r).get("success"), f"{r.status_code} {body(r)}")

r = get("/api/amap-config")
d = body(r).get("data") or {}
check("已配置", d.get("configured") is True, f"{d}")
check("Key 回显", d.get("key") == "test-key-123", f"{d.get('key')}")
check("安全密钥回显", d.get("security_code") == "sec-1", f"{d.get('security_code')}")

r = put("/api/amap-config", {"key": ""})
check("清空 Key 200", r.status_code == 200, f"{r.status_code} {body(r)}")
r = get("/api/amap-config")
check("清空后未配置", body(r).get("data", {}).get("configured") is False, f"{body(r)}")

r = put("/api/amap-config", {"key": "x"}, c=anon)
check("未登录保存 401", r.status_code == 401, f"{r.status_code}")

print("== 16. 推荐餐次差异 ==")
import recommender as _rec
from datetime import date as _date
_profile = {"weight_kg": 52, "height_cm": 163, "age": 28, "gender": "female",
            "activity_level": 1.4, "cycle_length": 28, "period_length": 5,
            "last_period_start": _date.today().isoformat()}
_plan = _rec.recommend_diet(_date.today(), _profile,
                            {"phase": "menstrual", "cycle_day": 1}, user_id=1)
_meal_sets = [set(f["name"] for f in _plan["meals"].get(k, []))
              for k in ("breakfast", "lunch", "dinner")]
check("早/午/晚餐均非空", all(len(s) >= 2 for s in _meal_sets), f"{_meal_sets}")
_no_overlap = (not (_meal_sets[0] & _meal_sets[1])
               and not (_meal_sets[1] & _meal_sets[2])
               and not (_meal_sets[0] & _meal_sets[2]))
check("早/午/晚餐互不重复", _no_overlap, f"{_meal_sets}")

print()
print(f"通过 {len(_PASSED)} 项，失败 {len(_FAILED)} 项")
if _FAILED:
    print("\n失败明细：")
    for name, detail in _FAILED:
        print(f"  - {name}: {detail}")
    shutil.rmtree(_TMP, ignore_errors=True)
    sys.exit(1)
shutil.rmtree(_TMP, ignore_errors=True)
print("全部通过 ✅")
