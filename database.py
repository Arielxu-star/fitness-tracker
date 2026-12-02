# -*- coding: utf-8 -*-
"""
数据库模块：SQLite 建表、初始化、CRUD（多用户版）
"""
import sqlite3
import os
from datetime import datetime, date
from data import FOODS, EXERCISES
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 数据库路径：优先读环境变量 DATABASE_PATH（生产环境挂载 Railway Volume 实现持久化）
DB_PATH = os.environ.get("DATABASE_PATH") or os.path.join(BASE_DIR, "fitness.db")

SCHEMA = """
-- ============================================================
-- 用户表
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE,
    password_hash TEXT NOT NULL,
    display_name TEXT,
    avatar_emoji TEXT DEFAULT '👤',
    gender TEXT DEFAULT 'female',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

-- 好友/搭子关系表
CREATE TABLE IF NOT EXISTS buddies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    buddy_id INTEGER NOT NULL,
    status TEXT DEFAULT 'accepted',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, buddy_id),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (buddy_id) REFERENCES users(id)
);

-- ============================================================
-- 用户档案（每个用户一条）
-- ============================================================
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL DEFAULT 1,
    name TEXT DEFAULT '用户',
    gender TEXT DEFAULT 'female',
    age INTEGER DEFAULT 25,
    height_cm REAL DEFAULT 163,
    weight_kg REAL DEFAULT 52,
    body_fat_pct REAL DEFAULT 25.6,
    waist_cm REAL DEFAULT 67,
    thigh_cm REAL DEFAULT 51,
    calf_cm REAL DEFAULT 31,
    target_body_fat_pct REAL DEFAULT 22.5,
    target_waist_cm REAL DEFAULT 63.5,
    target_thigh_cm REAL DEFAULT 49,
    target_calf_cm REAL DEFAULT 29,
    cycle_length INTEGER DEFAULT 28,
    period_length INTEGER DEFAULT 5,
    last_period_start DATE,
    activity_level REAL DEFAULT 1.4,
    tdee REAL DEFAULT 1800,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ============================================================
-- 食物库（全局共享）
-- ============================================================
CREATE TABLE IF NOT EXISTS foods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    category TEXT,
    unit TEXT DEFAULT 'g',
    amount REAL DEFAULT 100,
    kcal REAL,
    protein REAL,
    fat REAL,
    carbs REAL,
    tags TEXT
);

-- ============================================================
-- 运动库（全局共享）
-- ============================================================
CREATE TABLE IF NOT EXISTS exercises (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    category TEXT,
    met REAL,
    tags TEXT
);

-- ============================================================
-- 饮食记录（含 user_id）
-- ============================================================
CREATE TABLE IF NOT EXISTS food_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    date DATE NOT NULL,
    food_name TEXT,
    amount REAL,
    unit TEXT,
    kcal REAL,
    protein REAL,
    fat REAL,
    carbs REAL,
    meal_type TEXT,
    photo_path TEXT,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ============================================================
-- 运动记录（含 user_id）
-- ============================================================
CREATE TABLE IF NOT EXISTS exercise_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    date DATE NOT NULL,
    exercise_name TEXT,
    duration_min REAL,
    calories_burned REAL,
    intensity TEXT DEFAULT 'medium',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ============================================================
-- 每日体感反馈（含 user_id）
-- ============================================================
CREATE TABLE IF NOT EXISTS daily_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    date DATE NOT NULL,
    hunger_level INTEGER,
    energy_level INTEGER,
    mood_level INTEGER,
    sleep_quality INTEGER,
    sleep_hours REAL,
    cravings TEXT,
    period_flow INTEGER,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, date),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ============================================================
-- 体重/围度记录（含 user_id）
-- ============================================================
CREATE TABLE IF NOT EXISTS body_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    date DATE NOT NULL,
    weight_kg REAL,
    body_fat_pct REAL,
    waist_cm REAL,
    thigh_cm REAL,
    calf_cm REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ============================================================
-- 推荐反馈（含 user_id）
-- ============================================================
CREATE TABLE IF NOT EXISTS recommendation_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    date DATE NOT NULL,
    type TEXT,
    rating INTEGER,
    feedback TEXT,
    adjustments TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ============================================================
-- 经期记录（含 user_id）
-- ============================================================
CREATE TABLE IF NOT EXISTS period_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    start_date DATE NOT NULL,
    end_date DATE,
    flow_level INTEGER,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ============================================================
-- 恋爱日历（每用户一条）
-- ============================================================
CREATE TABLE IF NOT EXISTS love_calendar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    partner_name TEXT DEFAULT '宝贝',
    anniversary_date DATE NOT NULL,
    note TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ============================================================
-- 地图标记（北京地图 / 中国地图）
-- ============================================================
CREATE TABLE IF NOT EXISTS map_markers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    map_type TEXT NOT NULL DEFAULT 'beijing',
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    name TEXT NOT NULL,
    note TEXT,
    emoji TEXT DEFAULT '📍',
    visit_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
"""


def get_conn():
    # 确保数据库所在目录存在（挂载卷首次启动时为空目录）
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)

    # ---- 迁移旧数据（单用户 → 多用户） ----
    _migrate_legacy(conn)

    # ---- 初始化食物库 ----
    food_count = conn.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
    if food_count == 0:
        for f in FOODS:
            tags = ",".join(f.get("tags", []))
            conn.execute(
                """INSERT OR IGNORE INTO foods
                   (name, category, unit, amount, kcal, protein, fat, carbs, tags)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (f["name"], f["category"], f["unit"], f["amount"],
                 f["kcal"], f["protein"], f["fat"], f["carbs"], tags)
            )

    # ---- 初始化运动库 ----
    ex_count = conn.execute("SELECT COUNT(*) FROM exercises").fetchone()[0]
    if ex_count == 0:
        for e in EXERCISES:
            tags = ",".join(e.get("tags", []))
            conn.execute(
                """INSERT OR IGNORE INTO exercises (name, category, met, tags)
                   VALUES (?,?,?,?)""",
                (e["name"], e["category"], e["met"], tags)
            )

    # ---- 确保默认用户存在 ----
    user = conn.execute("SELECT id FROM users WHERE id=1").fetchone()
    if not user:
        conn.execute(
            """INSERT INTO users (id, username, email, password_hash, display_name, avatar_emoji, gender)
               VALUES (1, 'user', NULL, ?, '用户', '👤', 'female')""",
            (generate_password_hash("user123"),)
        )

    # ---- 确保默认 profile 存在 ----
    prof = conn.execute("SELECT id FROM profile WHERE user_id=1").fetchone()
    if not prof:
        conn.execute(
            """INSERT INTO profile
               (user_id, name, gender, age, height_cm, weight_kg, body_fat_pct,
                waist_cm, thigh_cm, calf_cm, target_body_fat_pct,
                target_waist_cm, target_thigh_cm, target_calf_cm,
                cycle_length, period_length, last_period_start, activity_level, tdee)
               VALUES (1,'用户','female',25,163,52,25.6,67,51,31,22.5,63.5,49,29,28,5,'2026-11-30',1.4,1800)"""
        )

    # ---- 确保默认恋爱日历存在 ----
    cal = conn.execute("SELECT id FROM love_calendar WHERE user_id=1").fetchone()
    if not cal:
        conn.execute(
            """INSERT INTO love_calendar (user_id, partner_name, anniversary_date, note)
               VALUES (1, '宝贝', '2026-07-26', NULL)"""
        )

    conn.commit()
    conn.close()


def _migrate_legacy(conn):
    """兼容旧版单用户数据库：为已有表添加 user_id 列"""
    # 检查 profile 表结构（旧版是 id=1，没有 user_id）
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(profile)").fetchall()]
    if "user_id" not in cols:
        # 旧版 profile：把 id 改名为 user_id 太复杂，直接加列
        try:
            conn.execute("ALTER TABLE profile ADD COLUMN user_id INTEGER DEFAULT 1")
        except sqlite3.OperationalError:
            pass  # 列已存在

    # 为其他表添加 user_id
    tables_with_user = [
        "food_logs", "exercise_logs", "daily_feedback",
        "body_logs", "recommendation_feedback", "period_logs"
    ]
    for table in tables_with_user:
        cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        if "user_id" not in cols:
            try:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER DEFAULT 1")
            except sqlite3.OperationalError:
                pass

    # 旧版 daily_feedback 的 UNIQUE 约束可能只有 date，需要迁移
    # SQLite 不支持修改约束，如果旧数据有重复就保留

    # 后续新增字段的迁移（仅对旧库补列）
    # 注意：SQLite 在表中已有数据行时，不允许 ADD COLUMN 使用非恒定默认值
    # （如 CURRENT_TIMESTAMP），会报 "Cannot add a column with non-constant
    # default"。因此迁移时用普通 TIMESTAMP（可为 NULL），
    # 写入时间由对应的 update_* 函数显式赋值。
    extra_columns = {
        "map_markers": (("visit_date", "DATE"), ("updated_at", "TIMESTAMP")),
        "food_logs": (("updated_at", "TIMESTAMP"),),
        "exercise_logs": (("updated_at", "TIMESTAMP"),),
    }
    for table, col_defs in extra_columns.items():
        existing = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        for col, ddl in col_defs:
            if col in existing:
                continue
            try:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
            except sqlite3.OperationalError as e:
                # 只有"列已存在"才算正常，其他错误必须抛出，避免静默漏迁移
                if "duplicate column name" not in str(e).lower():
                    raise


# ============================================================
# 查询辅助
# ============================================================
def query(sql, params=()):
    conn = get_conn()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def query_one(sql, params=()):
    conn = get_conn()
    row = conn.execute(sql, params).fetchone()
    conn.close()
    return dict(row) if row else None


def execute(sql, params=()):
    conn = get_conn()
    cur = conn.execute(sql, params)
    conn.commit()
    last_id = cur.lastrowid
    conn.close()
    return last_id


def search_foods(keyword, limit=20):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM foods WHERE name LIKE ? ORDER BY category, name LIMIT ?",
        (f"%{keyword}%", limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_exercises(keyword, limit=20):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM exercises WHERE name LIKE ? OR tags LIKE ? ORDER BY category, name LIMIT ?",
        (f"%{keyword}%", f"%{keyword}%", limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_foods_by_tags(tags, limit=30):
    """按标签搜索食物（任一标签匹配）"""
    conn = get_conn()
    results = []
    seen = set()
    for tag in tags:
        rows = conn.execute(
            "SELECT * FROM foods WHERE tags LIKE ?", (f"%{tag}%",)
        ).fetchall()
        for r in rows:
            d = dict(r)
            if d["id"] not in seen:
                seen.add(d["id"])
                results.append(d)
            if len(results) >= limit:
                break
        if len(results) >= limit:
            break
    conn.close()
    return results


def get_foods_by_categories(categories, limit=80):
    """按类别获取食物（用于早/午/晚餐的类别偏好）"""
    cats = [c for c in (categories or ()) if c]
    if not cats:
        return []
    conn = get_conn()
    placeholders = ",".join("?" for _ in cats)
    rows = conn.execute(
        f"SELECT * FROM foods WHERE category IN ({placeholders}) ORDER BY id LIMIT ?",
        (*cats, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_period_logs(user_id, limit=12):
    """获取用户经期记录（按开始日期倒序）"""
    return query(
        "SELECT * FROM period_logs WHERE user_id=? ORDER BY start_date DESC, id DESC LIMIT ?",
        (user_id, limit),
    )


def get_daily_summary(target_date, user_id=1):
    """获取某用户某日汇总"""
    food = query_one(
        "SELECT COALESCE(SUM(kcal),0) AS total_kcal, "
        "COALESCE(SUM(protein),0) AS total_protein, "
        "COALESCE(SUM(fat),0) AS total_fat, "
        "COALESCE(SUM(carbs),0) AS total_carbs "
        "FROM food_logs WHERE date=? AND user_id=?",
        (target_date, user_id)
    )
    exercise = query_one(
        "SELECT COALESCE(SUM(calories_burned),0) AS total_burned, "
        "COALESCE(SUM(duration_min),0) AS total_min "
        "FROM exercise_logs WHERE date=? AND user_id=?",
        (target_date, user_id)
    )
    return {
        "intake": food,
        "exercise": exercise,
        "net": (food["total_kcal"] if food else 0) - (exercise["total_burned"] if exercise else 0)
    }


# ============================================================
# 用户相关
# ============================================================
def get_user_by_username(username):
    return query_one("SELECT * FROM users WHERE username=?", (username,))


def get_user_by_id(user_id):
    return query_one("SELECT * FROM users WHERE id=?", (user_id,))


def create_user(username, email, password_hash, display_name=None, gender="female"):
    """创建用户，同时创建默认 profile"""
    conn = get_conn()
    try:
        cur = conn.execute(
            """INSERT INTO users (username, email, password_hash, display_name, avatar_emoji, gender)
               VALUES (?,?,?,?,?,?)""",
            (username, email, password_hash, display_name or username,
             "👤" if gender == "female" else "👨", gender)
        )
        user_id = cur.lastrowid

        # 创建默认 profile
        if gender == "female":
            # 女性默认值（用户本人）
            conn.execute(
                """INSERT INTO profile
                   (user_id, name, gender, age, height_cm, weight_kg, body_fat_pct,
                    waist_cm, thigh_cm, calf_cm, target_body_fat_pct,
                    target_waist_cm, target_thigh_cm, target_calf_cm,
                    cycle_length, period_length, last_period_start, activity_level, tdee)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (user_id, display_name or username, "female", 25, 163, 52, 25.6,
                 67, 51, 31, 22.5, 63.5, 49, 29, 28, 5, None, 1.4, 1800)
            )
        else:
            # 男性默认值
            conn.execute(
                """INSERT INTO profile
                   (user_id, name, gender, age, height_cm, weight_kg, body_fat_pct,
                    waist_cm, thigh_cm, calf_cm, target_body_fat_pct,
                    target_waist_cm, target_thigh_cm, target_calf_cm,
                    cycle_length, period_length, last_period_start, activity_level, tdee)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (user_id, display_name or username, "male", 25, 175, 70, 18.0,
                 80, 55, 36, 15.0, 75, 52, 34, 28, 5, None, 1.4, 2200)
            )

        conn.commit()
        return user_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_last_login(user_id):
    conn = get_conn()
    conn.execute(
        "UPDATE users SET last_login=CURRENT_TIMESTAMP WHERE id=?", (user_id,)
    )
    conn.commit()
    conn.close()


def get_profile_by_user(user_id):
    return query_one("SELECT * FROM profile WHERE user_id=?", (user_id,))


# profile 表允许写入的列（防止通过构造 key 进行 SQL 注入）
PROFILE_COLUMNS = {
    "name", "gender", "age", "height_cm", "weight_kg", "body_fat_pct",
    "waist_cm", "thigh_cm", "calf_cm", "target_body_fat_pct",
    "target_waist_cm", "target_thigh_cm", "target_calf_cm",
    "cycle_length", "period_length", "last_period_start",
    "activity_level", "tdee",
}


def update_profile(user_id, updates):
    if not updates:
        return
    # 过滤非法列名，只保留白名单内的字段
    updates = {k: v for k, v in updates.items() if k in PROFILE_COLUMNS}
    if not updates:
        return
    set_clause = ", ".join(f"{k}=?" for k in updates)
    # 注意：SET 占位符 + WHERE user_id=? 的占位符都要有值
    values = list(updates.values()) + [user_id]
    execute(f"UPDATE profile SET {set_clause} WHERE user_id=?", values)


# ============================================================
# 搭子/好友相关
# ============================================================
def add_buddy(user_id, buddy_id):
    """添加搭子（双向）"""
    if user_id == buddy_id:
        return False, "不能添加自己"
    conn = get_conn()
    try:
        # 检查是否已存在
        existing = conn.execute(
            "SELECT id FROM buddies WHERE user_id=? AND buddy_id=?",
            (user_id, buddy_id)
        ).fetchone()
        if existing:
            conn.close()
            return False, "已经是搭子了"

        conn.execute(
            "INSERT INTO buddies (user_id, buddy_id) VALUES (?,?)",
            (user_id, buddy_id)
        )
        conn.execute(
            "INSERT INTO buddies (user_id, buddy_id) VALUES (?,?)",
            (buddy_id, user_id)
        )
        conn.commit()
        return True, "搭子添加成功"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()


def get_buddies(user_id):
    """获取搭子列表（含用户信息）"""
    return query(
        """SELECT u.id, u.username, u.display_name, u.avatar_emoji, u.gender,
                  u.last_login, b.created_at as buddy_since
           FROM buddies b
           JOIN users u ON u.id = b.buddy_id
           WHERE b.user_id=?
           ORDER BY b.created_at DESC""",
        (user_id,)
    )


def remove_buddy(user_id, buddy_id):
    conn = get_conn()
    conn.execute("DELETE FROM buddies WHERE user_id=? AND buddy_id=?", (user_id, buddy_id))
    conn.execute("DELETE FROM buddies WHERE user_id=? AND buddy_id=?", (buddy_id, user_id))
    conn.commit()
    conn.close()


def get_buddy_logs(buddy_id, target_date):
    """获取搭子某日的打卡记录"""
    food_logs = query(
        "SELECT * FROM food_logs WHERE user_id=? AND date=? ORDER BY created_at DESC",
        (buddy_id, target_date)
    )
    exercise_logs = query(
        "SELECT * FROM exercise_logs WHERE user_id=? AND date=? ORDER BY created_at DESC",
        (buddy_id, target_date)
    )
    feedback = query_one(
        "SELECT * FROM daily_feedback WHERE user_id=? AND date=?",
        (buddy_id, target_date)
    )
    return {
        "food_logs": food_logs,
        "exercise_logs": exercise_logs,
        "feedback": feedback,
    }


def get_buddy_summary(buddy_id, target_date):
    """获取搭子某日汇总"""
    return get_daily_summary(target_date, buddy_id)


# ============================================================
# 恋爱日历相关
# ============================================================
def get_love_calendar(user_id):
    return query_one("SELECT * FROM love_calendar WHERE user_id=?", (user_id,))


def save_love_calendar(user_id, partner_name, anniversary_date, note=None):
    existing = get_love_calendar(user_id)
    if existing:
        execute(
            """UPDATE love_calendar SET partner_name=?, anniversary_date=?, note=?,
               updated_at=CURRENT_TIMESTAMP WHERE user_id=?""",
            (partner_name, anniversary_date, note, user_id)
        )
    else:
        execute(
            """INSERT INTO love_calendar (user_id, partner_name, anniversary_date, note)
               VALUES (?,?,?,?)""",
            (user_id, partner_name, anniversary_date, note)
        )


# ============================================================
# 地图标记相关
# ============================================================
def get_map_markers(user_id, map_type):
    return query(
        """SELECT * FROM map_markers WHERE user_id=? AND map_type=?
           ORDER BY created_at DESC""",
        (user_id, map_type)
    )


def add_map_marker(user_id, map_type, lat, lng, name, note=None, emoji='📍', visit_date=None):
    return execute(
        """INSERT INTO map_markers (user_id, map_type, lat, lng, name, note, emoji, visit_date)
           VALUES (?,?,?,?,?,?,?,?)""",
        (user_id, map_type, lat, lng, name, note, emoji, visit_date)
    )


def get_map_marker(marker_id, user_id):
    """获取单个标记（仅本人可见）"""
    return query_one(
        "SELECT * FROM map_markers WHERE id=? AND user_id=?", (marker_id, user_id)
    )


# map_markers 允许更新的列
MAP_MARKER_COLUMNS = {"name", "note", "emoji", "lat", "lng", "visit_date"}


def update_map_marker(marker_id, user_id, updates):
    """更新标记，仅本人可改。返回是否命中记录。"""
    if not updates:
        return False
    updates = {k: v for k, v in updates.items() if k in MAP_MARKER_COLUMNS}
    if not updates:
        return False
    set_clause = ", ".join(f"{k}=?" for k in updates)
    values = list(updates.values()) + [marker_id, user_id]
    conn = get_conn()
    cur = conn.execute(
        f"UPDATE map_markers SET {set_clause}, updated_at=CURRENT_TIMESTAMP "
        f"WHERE id=? AND user_id=?",
        values
    )
    conn.commit()
    rowcount = cur.rowcount
    conn.close()
    return rowcount > 0


def delete_map_marker(marker_id, user_id):
    execute("DELETE FROM map_markers WHERE id=? AND user_id=?", (marker_id, user_id))


if __name__ == "__main__":
    init_db()
    print("DB initialized at", DB_PATH)
