# 🌿 好好生活计划

基于女性身体节律（含经期四阶段）的智能饮食运动管理工具。支持多用户注册，搭子互相查看打卡。

> **智能饮食运动管理**

## 📱 微信小程序

项目包含微信小程序版本（`wechat-miniprogram/` 目录），连接同一后端 API，支持：
- 登录/注册
- 今日概览（摄入/消耗/营养素）
- 饮食记录
- 运动记录
- 恋爱日历

### 使用步骤
1. 注册微信小程序账号：https://mp.weixin.qq.com
2. 下载微信开发者工具：https://developers.weixin.qq.com/miniprogram/dev/devtools/download.html
3. 导入项目，选择 `wechat-miniprogram/` 目录
4. 修改 `app.js` 中的 `baseUrl` 为你的后端地址
5. 开发阶段勾选「不校验合法域名」
6. 上线前需在微信后台配置服务器域名白名单

## ✨ 功能特性

### 👥 多用户系统
- **注册/登录**：用户名密码注册，Session 会话管理
- **数据隔离**：每个用户的饮食/运动/体测数据完全独立
- **搭子系统**：添加搭子后可查看彼此的每日打卡记录
- **用户信息**：支持自定义昵称、性别（影响默认档案）

### 📋 每日方案推荐
- 根据**月经周期阶段**（经期/卵泡期/排卵期/黄体期）自动调整热量目标
- 经期：维持热量（1700-1800 kcal），补铁抗炎暖宫
- 卵泡期：减脂赤字（1450-1550 kcal），高蛋白高纤维
- 排卵期：维持赤字，巅峰表现期可加强训练
- 黄体期：轻微赤字（1550-1650 kcal），稳情绪抗水肿
- 每阶段自动推荐对应食物和运动

### 🍽️ 饮食记录
- 内置 **158 种**中式常见食物数据库
- 搜索食物名称自动匹配热量
- 支持按餐次（早/午/晚/加餐）分类
- **AI 拍照识别**：接入视觉模型 API，自动识别食物并填充表单
- 自动统计蛋白质/脂肪/碳水

### 🏃 运动记录
- 内置 **43 种**运动及 MET 值
- 自动计算运动消耗（基于体重 + MET + 时长）
- 支持强度修正（低/中/高）

### 📈 历史趋势
- 摄入 vs 消耗柱状图
- 体重/围度变化追踪
- 7/14/30 天历史切换

### 🤖 个性化学习
- **偏好学习引擎**：自动分析历史饮食/运动偏好
- 常吃食物优先推荐，同时保持多样性
- 对每日方案进行星级评价，持续优化推荐
- 记录体感反馈（饥饿度/精力/情绪/睡眠）

### 🩸 经期管理
- 记录经期开始/结束日期
- 自动推算周期阶段
- 自定义周期长度和经期长度

### 👯 搭子打卡
- 通过用户名添加搭子（双向关系）
- 查看搭子某天的饮食和运动打卡记录
- 互相监督和鼓励

## 🚀 快速启动

### 开发模式
```bash
cd fitness-tracker
bash start.sh
```
浏览器访问 **http://localhost:5000**

默认账号：`user` / `user123`

### 生产模式
```bash
bash start.sh prod
```

### Docker 部署
```bash
cp .env.example .env
# 编辑 .env 设置 SECRET_KEY
docker-compose up -d
```

详见 [部署指南](deploy/README.md)

## 📁 项目结构

```
fitness-tracker/
├── app.py              # Flask 后端（API 路由 + 认证）
├── database.py         # SQLite 数据库（多用户版）
├── data.py             # 食物库 + 运动库数据
├── recommender.py      # 推荐引擎（经期四阶段节律）
├── preference_engine.py # 偏好学习引擎
├── vision_recognition.py # AI 视觉识别模块
├── wsgi.py             # WSGI 入口（生产部署）
├── start.sh            # 启动脚本
├── Dockerfile          # Docker 镜像
├── docker-compose.yml  # Docker Compose
├── requirements.txt    # Python 依赖
├── deploy/
│   └── README.md       # 部署指南
├── fitness.db          # SQLite 数据库文件（自动生成）
├── uploads/            # 上传的照片
├── static/
│   ├── css/style.css   # 样式
│   └── js/
│       ├── app.js      # 前端逻辑
│       └── chart.umd.min.js
└── templates/
    ├── index.html      # 主页面
    └── login.html      # 登录/注册页面
```

## 🔧 技术栈

- **后端**: Python 3 + Flask 3.1 + Werkzeug（密码哈希）
- **数据库**: SQLite（多用户数据隔离）
- **前端**: 原生 HTML/CSS/JS + Chart.js
- **AI 识别**: OpenAI 兼容 API（GPT-4o / 智谱 GLM-4V / Moonshot）/ Google Gemini
- **部署**: Gunicorn / Docker / Nginx

## 🔒 安全说明

- 密码使用 `werkzeug.security` 进行哈希存储
- 生产环境务必修改 `SECRET_KEY`
- 建议配合 HTTPS 和 Nginx 反向代理
- 数据库文件建议定期备份

## ⚠️ 注意事项

- 数据仅存储在本地 SQLite 数据库中
- 家用体脂秤数据误差较大，建议看趋势而非绝对值
- 经期体重波动 0.5-1.5 kg 属正常水钠潴留
- 如有月经紊乱等健康问题，请及时就医
