// ============================================================
// 好好生活计划 - 前端逻辑（多用户版）
// ============================================================

const API_BASE = '';
let currentUser = null;

// ============================================================
// 工具函数
// ============================================================
// HTML 转义：所有用户输入在写入 innerHTML 前都必须经过它，防止 XSS
function escapeHtml(str) {
    if (str === null || str === undefined) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

// 本地时区日期（toISOString 是 UTC，东八区午夜会差一天）
function formatDate(d) {
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${y}-${m}-${day}`;
}

function today() {
    return formatDate(new Date());
}

function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type} show`;
    setTimeout(() => {
        toast.className = 'toast';
    }, 3000);
}

// 安全解析响应 JSON，非 JSON（如 500 HTML）时返回友好错误
async function parseJson(res) {
    try {
        return await res.json();
    } catch (e) {
        return { error: '服务器响应异常，请稍后重试', need_auth: res.status === 401 };
    }
}

function handleAuth(res, data) {
    if (res.status === 401 && data && data.need_auth) {
        window.location.href = '/login';
        return true;
    }
    return false;
}

async function apiGet(url) {
    const res = await fetch(url);
    const data = await parseJson(res);
    if (handleAuth(res, data)) return null;
    return data;
}

async function apiPost(url, data) {
    const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });
    const result = await parseJson(res);
    if (handleAuth(res, result)) return null;
    return result;
}

async function apiPut(url, data) {
    const res = await fetch(url, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });
    const result = await parseJson(res);
    if (handleAuth(res, result)) return null;
    return result;
}

async function apiDelete(url) {
    const res = await fetch(url, { method: 'DELETE' });
    const result = await parseJson(res);
    if (handleAuth(res, result)) return null;
    return result;
}

// ============================================================
// 标签页切换
// ============================================================
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(`tab-${btn.dataset.tab}`).classList.add('active');

        // 加载对应数据
        if (btn.dataset.tab === 'diet') loadFoodLogs();
        if (btn.dataset.tab === 'exercise') loadExerciseLogs();
        if (btn.dataset.tab === 'history') { loadHistory(7); loadBodyLogs(); }
        if (btn.dataset.tab === 'buddy') loadBuddies();
        if (btn.dataset.tab === 'love') loadLoveCalendar();
        if (btn.dataset.tab === 'map') loadMapTab();
        if (btn.dataset.tab === 'profile') { loadProfile(); loadPeriodLogs(); }
    });
});

// ============================================================
// 用户认证
// ============================================================
async function checkAuth() {
    const data = await fetch('/api/me').then(r => r.json());
    if (!data.logged_in) {
        window.location.href = '/login';
        return false;
    }
    currentUser = data.data;
    updateUserDisplay();
    return true;
}

function updateUserDisplay() {
    if (currentUser) {
        document.getElementById('userAvatar').textContent = currentUser.avatar_emoji || '👤';
        document.getElementById('userName').textContent = currentUser.display_name || currentUser.username;
    }
}

async function handleLogout() {
    if (!confirm('确定要退出登录吗？')) return;
    await apiPost('/api/logout', {});
    window.location.href = '/login';
}

// ============================================================
// 搭子系统
// ============================================================
async function loadBuddies() {
    const data = await apiGet('/api/buddies');
    if (!data || !data.success) return;
    const list = document.getElementById('buddyList');
    if (!data.data || data.data.length === 0) {
        list.innerHTML = '<div class="empty-state">还没有搭子，点击上方按钮添加</div>';
        return;
    }
    // 存一份列表，供按 id 取名字（避免把用户名拼进 onclick 造成注入）
    window._buddyList = data.data;
    list.innerHTML = data.data.map(b => `
        <div class="buddy-card">
            <div class="buddy-avatar">${escapeHtml(b.avatar_emoji || '👤')}</div>
            <div class="buddy-info">
                <div class="buddy-name">${escapeHtml(b.display_name || b.username)}</div>
                <div class="buddy-username">@${escapeHtml(b.username)}</div>
            </div>
            <div class="buddy-actions">
                <button class="btn btn-sm btn-primary" onclick="viewBuddyLogs(${b.id})">查看打卡</button>
                <button class="btn btn-sm btn-secondary" onclick="removeBuddy(${b.id})">移除</button>
            </div>
        </div>
    `).join('');
}

async function viewBuddyLogs(buddyId) {
    const buddy = (window._buddyList || []).find(b => b.id === buddyId);
    const buddyName = buddy ? (buddy.display_name || buddy.username) : '搭子';
    const date = today();
    const data = await apiGet(`/api/buddy-logs?buddy_id=${buddyId}&date=${date}`);
    if (!data || !data.success) {
        showToast(data?.error || '加载失败', 'error');
        return;
    }
    const section = document.getElementById('buddyLogsSection');
    const title = document.getElementById('buddyLogsTitle');
    const content = document.getElementById('buddyLogsContent');
    section.style.display = 'block';
    title.textContent = `${buddyName} 的 ${date} 打卡`;

    const logs = data.data.logs;
    const summary = data.data.summary;
    let html = '';

    // 汇总卡片
    html += `
        <div class="buddy-summary">
            <div class="summary-item">
                <span class="summary-label">摄入</span>
                <span class="summary-value">${summary.intake.total_kcal} kcal</span>
            </div>
            <div class="summary-item">
                <span class="summary-label">运动消耗</span>
                <span class="summary-value">${summary.exercise.total_burned} kcal</span>
            </div>
            <div class="summary-item">
                <span class="summary-label">运动时长</span>
                <span class="summary-value">${summary.exercise.total_min} 分钟</span>
            </div>
        </div>
    `;

    // 饮食记录
    if (logs.food_logs.length > 0) {
        html += '<div class="section-subtitle">🍽️ 饮食记录</div>';
        html += logs.food_logs.map(f => `
            <div class="buddy-log-item">
                <span class="log-food">${escapeHtml(f.food_name)}</span>
                <span class="log-amount">${escapeHtml(f.amount)}${escapeHtml(f.unit)}</span>
                <span class="log-kcal">${escapeHtml(f.kcal)} kcal</span>
            </div>
        `).join('');
    }

    // 运动记录
    if (logs.exercise_logs.length > 0) {
        html += '<div class="section-subtitle">🏃 运动记录</div>';
        html += logs.exercise_logs.map(e => `
            <div class="buddy-log-item">
                <span class="log-food">${escapeHtml(e.exercise_name)}</span>
                <span class="log-amount">${escapeHtml(e.duration_min)}分钟</span>
                <span class="log-kcal">${escapeHtml(e.calories_burned)} kcal</span>
            </div>
        `).join('');
    }

    if (logs.food_logs.length === 0 && logs.exercise_logs.length === 0) {
        html += '<div class="empty-state">这一天还没有打卡记录</div>';
    }

    content.innerHTML = html;
}

async function removeBuddy(buddyId) {
    if (!confirm('确定要移除这个搭子吗？')) return;
    const data = await apiDelete(`/api/buddies/${buddyId}`);
    if (data && data.success) {
        showToast('已移除搭子');
        loadBuddies();
        document.getElementById('buddyLogsSection').style.display = 'none';
    }
}

function openAddBuddyModal() {
    document.getElementById('buddyUsername').value = '';
    document.getElementById('buddyMessage').className = 'auth-message';
    document.getElementById('buddyMessage').textContent = '';
    document.getElementById('addBuddyModal').classList.add('active');
}

async function submitAddBuddy() {
    const username = document.getElementById('buddyUsername').value.trim();
    if (!username) {
        showBuddyMessage('请输入用户名', 'error');
        return;
    }
    const data = await apiPost('/api/buddies/add', { username });
    if (data && data.success) {
        closeModal('addBuddyModal');
        showToast('搭子添加成功');
        loadBuddies();
    } else {
        showBuddyMessage(data?.error || '添加失败', 'error');
    }
}

function showBuddyMessage(msg, type) {
    const el = document.getElementById('buddyMessage');
    el.textContent = msg;
    el.className = 'auth-message ' + type;
}

// ============================================================
// 初始化
// ============================================================
document.addEventListener('DOMContentLoaded', async () => {
    const authed = await checkAuth();
    if (!authed) return;

    document.getElementById('dateDisplay').textContent = new Date().toLocaleDateString('zh-CN', {
        year: 'numeric', month: 'long', day: 'numeric', weekday: 'long'
    });
    loadDailyPlan();
    loadDailySummary();
    loadFoodLogs();
    loadExerciseLogs();
    loadProfile();
    setupRatingStars();
    setupSearchSelect();
});

// ============================================================
// 代谢概览 & 减脂路线图
// ============================================================
function renderMetabolism(m) {
    const grid = document.getElementById('metabolismGrid');
    if (!m) {
        grid.innerHTML = '<div class="empty-state">请先在「我的档案」完善身高体重信息</div>';
        return;
    }
    const items = [
        { label: '基础代谢 BMR', value: m.bmr, desc: '静息状态维持生命的最低消耗' },
        { label: '每日总消耗 TDEE', value: m.tdee, desc: 'BMR × 活动系数 ' + m.activity_level },
        { label: '目标代谢（建议摄入）', value: m.target_calories, desc: '今日饮食热量目标', highlight: true },
        { label: '每日热量缺口', value: m.deficit, desc: 'TDEE − 目标摄入', highlight: true },
    ];
    grid.innerHTML = items.map(it => `
        <div class="metabolism-item${it.highlight ? ' highlight' : ''}">
            <div class="metabolism-label">${it.label}</div>
            <div class="metabolism-value">${it.value}<small> kcal</small></div>
            <div class="metabolism-desc">${it.desc}</div>
        </div>
    `).join('');
}

function renderForecast(f) {
    const card = document.getElementById('forecastCard');
    if (!f) {
        card.style.display = 'none';
        return;
    }
    card.style.display = '';

    document.getElementById('forecastSummary').innerHTML = `
        <div class="forecast-row">
            <div class="forecast-item">
                <span class="forecast-label">当前</span>
                <span class="forecast-value">${f.current_weight_kg} kg · 体脂 ${f.current_body_fat_pct}%</span>
            </div>
            <div class="forecast-arrow">→</div>
            <div class="forecast-item">
                <span class="forecast-label">目标</span>
                <span class="forecast-value">${f.target_weight_kg} kg · 体脂 ${f.target_body_fat_pct}%</span>
            </div>
        </div>
        <div class="forecast-meta">
            <span>🔥 需减脂肪 <strong>${f.fat_to_lose_kg} kg</strong></span>
            <span>⏱️ 预计 <strong>${f.estimated_weeks} 周</strong>（约 ${f.estimated_days} 天）</span>
            <span>📅 目标日期 <strong>${f.estimated_end_date}</strong></span>
            <span>⚖️ 每周 ${f.weekly_rate_kg} kg</span>
        </div>
    `;

    document.getElementById('milestoneList').innerHTML = f.milestones.map(m => `
        <div class="milestone-item">
            <div class="milestone-pct">${m.pct}%</div>
            <div class="milestone-info">
                <div class="milestone-weight">${m.weight_kg} kg · 体脂 ${m.body_fat_pct}%</div>
                <div class="milestone-note">第 ${m.week} 周 · 已减 ${m.fat_lost_kg} kg 脂肪</div>
            </div>
        </div>
    `).join('');
}

// ============================================================
// 每日方案
// ============================================================
async function loadDailyPlan() {
    try {
        const data = await apiGet('/api/plan');
        if (!data || !data.success) return;

        const plan = data.data;
        const phase = plan.phase;
        const diet = plan.diet;
        const exercise = plan.exercise;

        // 代谢概览 + 减脂路线图
        renderMetabolism(plan.metabolism);
        renderForecast(plan.forecast);

        // 阶段徽章
        document.getElementById('phaseEmoji').textContent = phase.phase_emoji || '❓';
        document.getElementById('phaseText').textContent = phase.phase_name || '未知';
        document.getElementById('phaseDay').textContent = phase.cycle_day ? `Day ${phase.cycle_day}` : '';

        // 饮食方案
        document.getElementById('dietFocus').textContent = diet.focus;
        document.getElementById('dietTips').innerHTML = diet.tips.map(t => `<li>${escapeHtml(t)}</li>`).join('');

        // 饮食推荐餐（含偏好排序原因）
        const meals = diet.meals;
        const mealLabels = { breakfast: '🌅 早餐', lunch: '☀️ 午餐', dinner: '🌙 晚餐', snack: '🍎 加餐' };
        let mealsHtml = '';
        let foodIndex = 0;
        window._mealFoods = [];
        for (const [key, foods] of Object.entries(meals)) {
            if (foods && foods.length > 0) {
                mealsHtml += `
                    <div class="meal-block">
                        <div class="meal-label">${mealLabels[key] || key}</div>
                        <div class="meal-foods">
                            ${foods.map(f => {
                                const idx = foodIndex++;
                                window._mealFoods.push(f);
                                const reasons = (f._reasons && f._reasons.length > 0) ? ` [${escapeHtml(f._reasons.join(', '))}]` : '';
                                const title = `${escapeHtml(f.kcal)}kcal/${escapeHtml(f.amount)}${escapeHtml(f.unit)}${reasons}`;
                                return `<span class="food-chip" onclick="quickAddFood(${idx})" title="${title}">
                                    ${escapeHtml(f.name)} <small>${escapeHtml(f.kcal)}</small>
                                </span>`;
                            }).join('')}
                        </div>
                    </div>
                `;
            }
        }
        document.getElementById('dietMeals').innerHTML = mealsHtml;

        // 运动方案（含偏好排序原因）
        document.getElementById('exerciseFocus').textContent = exercise.focus;
        const exList = document.getElementById('exerciseList');
        exList.innerHTML = exercise.recommended.map((ex, i) => {
            const reasons = (ex._reasons && ex._reasons.length > 0) ? ` · ${escapeHtml(ex._reasons.join('、'))}` : '';
            return `
            <div class="exercise-item">
                <div class="exercise-num">${i + 1}</div>
                <div class="exercise-info">
                    <div class="exercise-name">${escapeHtml(ex.name)}</div>
                    <div class="exercise-note">${escapeHtml(ex.duration)} · ${escapeHtml(ex.note || '')}${reasons}</div>
                </div>
                <div class="exercise-kcal">${ex.est_kcal ? escapeHtml(ex.est_kcal) + ' kcal' : ''}</div>
            </div>
        `;
        }).join('');

        const avoidDiv = document.getElementById('exerciseAvoid');
        if (exercise.avoid && exercise.avoid.length > 0) {
            avoidDiv.innerHTML = `<strong>⚠️ 避免：</strong>${escapeHtml(exercise.avoid.join('、'))}<br><small style="color:var(--text-muted)">${escapeHtml(exercise.note || '')}</small>`;
        } else {
            avoidDiv.innerHTML = `<small style="color:var(--text-muted)">${escapeHtml(exercise.note || '')}</small>`;
        }

        // 个性化调整
        const adj = plan.feedback_adjustments;
        let adjHtml = (adj.adjustments || []).map(a => `<li>${escapeHtml(a)}</li>`).join('');
        if (diet._preference_applied) {
            adjHtml += `<li>🧠 偏好学习已启用：推荐基于你的历史记录智能排序</li>`;
        }
        document.getElementById('adjustmentsList').innerHTML = adjHtml;

        // 更新营养素目标显示
        updateMacroTargets(diet.macros);

    } catch (err) {
        console.error('加载方案失败', err);
    }
}

// ============================================================
// 每日汇总
// ============================================================
async function loadDailySummary() {
    try {
        const data = await apiGet('/api/daily-summary');
        if (!data || !data.success) return;

        const s = data.data;
        document.getElementById('intakeKcal').textContent = Math.round(s.intake_kcal);
        document.getElementById('targetKcal').textContent = s.target_calories;
        document.getElementById('burnedKcal').textContent = Math.round(s.burned_kcal);
        document.getElementById('remainingKcal').textContent = Math.round(s.remaining);

        // 营养素进度
        const plan = await apiGet('/api/plan');
        if (plan && plan.success) {
            const macros = plan.data.diet.macros;
            updateMacroBars(s.protein, s.fat, s.carbs, macros.protein, macros.fat, macros.carbs);
        }
    } catch (err) {
        console.error('加载汇总失败', err);
    }
}

function updateMacroTargets(macros) {
    document.getElementById('proteinText').textContent = `0 / ${macros.protein} g`;
    document.getElementById('fatText').textContent = `0 / ${macros.fat} g`;
    document.getElementById('carbsText').textContent = `0 / ${macros.carbs} g`;
}

function updateMacroBars(protein, fat, carbs, targetP, targetF, targetC) {
    document.getElementById('proteinText').textContent = `${Math.round(protein)} / ${targetP} g`;
    document.getElementById('fatText').textContent = `${Math.round(fat)} / ${targetF} g`;
    document.getElementById('carbsText').textContent = `${Math.round(carbs)} / ${targetC} g`;

    document.getElementById('proteinBar').style.width = Math.min(100, (protein / targetP) * 100) + '%';
    document.getElementById('fatBar').style.width = Math.min(100, (fat / targetF) * 100) + '%';
    document.getElementById('carbsBar').style.width = Math.min(100, (carbs / targetC) * 100) + '%';
}

// ============================================================
// 饮食记录
// ============================================================
let foodLogsCache = [];
let exerciseLogsCache = [];

async function loadFoodLogs() {
    try {
        const logs = await apiGet(`/api/food-logs?date=${today()}`);
        if (!logs.success) return;

        foodLogsCache = Array.isArray(logs.data) ? logs.data : [];
        const list = document.getElementById('foodLogList');
        if (foodLogsCache.length === 0) {
            list.innerHTML = '<div class="empty-state">暂无记录，点击上方按钮添加</div>';
            return;
        }

        const mealIcons = { breakfast: '🌅', lunch: '☀️', dinner: '🌙', snack: '🍎' };
        const mealNames = { breakfast: '早餐', lunch: '午餐', dinner: '晚餐', snack: '加餐' };

        list.innerHTML = foodLogsCache.map(log => `
            <div class="log-item">
                <div class="log-icon">${mealIcons[log.meal_type] || '🍽️'}</div>
                <div class="log-info">
                    <div class="log-name">${escapeHtml(log.food_name)}</div>
                    <div class="log-meta">${mealNames[log.meal_type] || ''} · ${escapeHtml(log.amount)}${escapeHtml(log.unit)} · ${Math.round(log.kcal)} kcal</div>
                </div>
                <div class="log-kcal">${Math.round(log.kcal)}</div>
                <div class="log-actions">
                    <button class="log-edit" onclick="openEditFoodLog(${log.id})" title="编辑">✏️</button>
                    <button class="log-delete" onclick="deleteFoodLog(${log.id})" title="删除">✕</button>
                </div>
            </div>
        `).join('');
    } catch (err) {
        console.error('加载饮食记录失败', err);
    }
}

function openEditFoodLog(id) {
    const log = (foodLogsCache || []).find(l => l.id === id);
    if (!log) {
        showToast('记录不存在，请刷新后重试', 'error');
        return;
    }
    document.getElementById('editFoodId').value = log.id;
    document.getElementById('editFoodDate').value = log.date || today();
    document.getElementById('editMealType').value = log.meal_type || 'snack';
    document.getElementById('editFoodName').value = log.food_name || '';
    document.getElementById('editFoodAmount').value = log.amount ?? 100;
    document.getElementById('editFoodUnit').value = log.unit || 'g';
    openModal('editFoodModal');
}

async function submitEditFoodLog() {
    const id = parseInt(document.getElementById('editFoodId').value);
    if (!id) return;
    const name = document.getElementById('editFoodName').value.trim();
    if (!name) {
        showToast('请输入食物名称', 'error');
        return;
    }
    const data = {
        food_name: name,
        amount: parseFloat(document.getElementById('editFoodAmount').value) || 100,
        unit: document.getElementById('editFoodUnit').value,
        meal_type: document.getElementById('editMealType').value,
        date: document.getElementById('editFoodDate').value || today(),
    };

    const result = await apiPut(`/api/food-logs/${id}`, data);
    if (!result) return;
    if (result.success) {
        showToast('饮食记录已更新');
        closeModal('editFoodModal');
        loadFoodLogs();
        loadDailySummary();
    } else {
        showToast(result.error || '更新失败', 'error');
    }
}

async function deleteFoodLog(id) {
    if (!confirm('确定删除这条记录？')) return;
    await apiDelete(`/api/food-logs/${id}`);
    showToast('已删除');
    loadFoodLogs();
    loadDailySummary();
}

// ============================================================
// 运动记录
// ============================================================
async function loadExerciseLogs() {
    try {
        const logs = await apiGet(`/api/exercise-logs?date=${today()}`);
        if (!logs.success) return;

        exerciseLogsCache = Array.isArray(logs.data) ? logs.data : [];
        const list = document.getElementById('exerciseLogList');
        if (exerciseLogsCache.length === 0) {
            list.innerHTML = '<div class="empty-state">暂无记录，点击上方按钮添加</div>';
            return;
        }

        list.innerHTML = exerciseLogsCache.map(log => `
            <div class="log-item">
                <div class="log-icon">🏃</div>
                <div class="log-info">
                    <div class="log-name">${escapeHtml(log.exercise_name)}</div>
                    <div class="log-meta">${escapeHtml(log.duration_min)} 分钟 · ${log.intensity === 'low' ? '低' : log.intensity === 'high' ? '高' : '中'}强度 · ${Math.round(log.calories_burned)} kcal</div>
                </div>
                <div class="log-kcal">${Math.round(log.calories_burned)}</div>
                <div class="log-actions">
                    <button class="log-edit" onclick="openEditExerciseLog(${log.id})" title="编辑">✏️</button>
                    <button class="log-delete" onclick="deleteExerciseLog(${log.id})" title="删除">✕</button>
                </div>
            </div>
        `).join('');
    } catch (err) {
        console.error('加载运动记录失败', err);
    }
}

function openEditExerciseLog(id) {
    const log = (exerciseLogsCache || []).find(l => l.id === id);
    if (!log) {
        showToast('记录不存在，请刷新后重试', 'error');
        return;
    }
    document.getElementById('editExerciseId').value = log.id;
    document.getElementById('editExerciseDate').value = log.date || today();
    document.getElementById('editExerciseIntensity').value = log.intensity || 'medium';
    document.getElementById('editExerciseName').value = log.exercise_name || '';
    document.getElementById('editExerciseDuration').value = log.duration_min ?? 30;
    openModal('editExerciseModal');
}

async function submitEditExerciseLog() {
    const id = parseInt(document.getElementById('editExerciseId').value);
    if (!id) return;
    const name = document.getElementById('editExerciseName').value.trim();
    if (!name) {
        showToast('请输入运动名称', 'error');
        return;
    }
    const data = {
        exercise_name: name,
        duration_min: parseFloat(document.getElementById('editExerciseDuration').value) || 30,
        intensity: document.getElementById('editExerciseIntensity').value,
        date: document.getElementById('editExerciseDate').value || today(),
    };

    const result = await apiPut(`/api/exercise-logs/${id}`, data);
    if (!result) return;
    if (result.success) {
        showToast('运动记录已更新');
        closeModal('editExerciseModal');
        loadExerciseLogs();
        loadDailySummary();
    } else {
        showToast(result.error || '更新失败', 'error');
    }
}

async function deleteExerciseLog(id) {
    if (!confirm('确定删除这条记录？')) return;
    await apiDelete(`/api/exercise-logs/${id}`);
    showToast('已删除');
    loadExerciseLogs();
    loadDailySummary();
}

// ============================================================
// 搜索功能
// ============================================================
let foodSearchTimer = null;
let selectedFood = null;

async function searchFoods(keyword) {
    const resultsDiv = document.getElementById('foodSearchResults');
    if (!keyword.trim()) {
        resultsDiv.classList.remove('active');
        resultsDiv.innerHTML = '';
        return;
    }

    clearTimeout(foodSearchTimer);
    foodSearchTimer = setTimeout(async () => {
        const data = await apiGet(`/api/foods/search?q=${encodeURIComponent(keyword)}`);
        if (!data || !data.success || !data.data || data.data.length === 0) {
            resultsDiv.innerHTML = '<div class="search-result-item"><span class="search-result-name">未找到匹配食物</span></div>';
            resultsDiv.classList.add('active');
            return;
        }

        // 存下结果，用索引选取（避免把名称拼进 onclick）
        window._lastFoodResults = data.data;
        resultsDiv.innerHTML = data.data.map((f, i) => `
            <div class="search-result-item" onclick="selectFood(${i})">
                <div>
                    <div class="search-result-name">${escapeHtml(f.name)}</div>
                    <div class="search-result-info">${escapeHtml(f.category)} · ${escapeHtml(f.amount)}${escapeHtml(f.unit)} · ${escapeHtml(f.protein)}g蛋白 ${escapeHtml(f.fat)}g脂肪 ${escapeHtml(f.carbs)}g碳水</div>
                </div>
                <div class="search-result-kcal">${escapeHtml(f.kcal)} kcal</div>
            </div>
        `).join('');
        resultsDiv.classList.add('active');
    }, 300);
}

function selectFood(index) {
    const f = (window._lastFoodResults || [])[index];
    if (!f) return;
    document.getElementById('foodName').value = f.name;
    document.getElementById('foodAmount').value = f.amount;
    document.getElementById('foodUnit').value = f.unit;
    document.getElementById('foodSearchResults').classList.remove('active');
    selectedFood = { name: f.name, amount: f.amount, unit: f.unit, kcal: f.kcal };

    // 检查是否在数据库中
    if (!f.name) {
        document.getElementById('customKcalRow').style.display = 'block';
    } else {
        document.getElementById('customKcalRow').style.display = 'none';
    }
}

// 运动搜索
let exerciseSearchTimer = null;
async function searchExercises(keyword) {
    const resultsDiv = document.getElementById('exerciseSearchResults');
    if (!keyword.trim()) {
        resultsDiv.classList.remove('active');
        return;
    }

    clearTimeout(exerciseSearchTimer);
    exerciseSearchTimer = setTimeout(async () => {
        const data = await apiGet(`/api/exercises/search?q=${encodeURIComponent(keyword)}`);
        if (!data || !data.success || !data.data || data.data.length === 0) {
            resultsDiv.innerHTML = '<div class="search-result-item"><span class="search-result-name">未找到匹配运动</span></div>';
            resultsDiv.classList.add('active');
            return;
        }

        window._lastExerciseResults = data.data;
        resultsDiv.innerHTML = data.data.map((e, i) => `
            <div class="search-result-item" onclick="selectExercise(${i})">
                <div>
                    <div class="search-result-name">${escapeHtml(e.name)}</div>
                    <div class="search-result-info">${escapeHtml(e.category)} · MET ${escapeHtml(e.met)}</div>
                </div>
            </div>
        `).join('');
        resultsDiv.classList.add('active');
    }, 300);
}

function selectExercise(index) {
    const e = (window._lastExerciseResults || [])[index];
    if (!e) return;
    document.getElementById('exerciseName').value = e.name;
    document.getElementById('exerciseSearchResults').classList.remove('active');
}

// 点击搜索结果外部关闭
document.addEventListener('click', (e) => {
    if (!e.target.closest('.form-group')) {
        document.querySelectorAll('.search-results').forEach(el => el.classList.remove('active'));
    }
});

// ============================================================
// 弹窗控制
// ============================================================
function openModal(id) {
    document.getElementById(id).classList.add('active');
}

function closeModal(id) {
    document.getElementById(id).classList.remove('active');
    // 清空表单
    if (id === 'addFoodModal') {
        document.getElementById('foodSearch').value = '';
        document.getElementById('foodName').value = '';
        document.getElementById('foodAmount').value = '100';
        document.getElementById('foodSearchResults').innerHTML = '';
        document.getElementById('foodSearchResults').classList.remove('active');
        document.getElementById('uploadStatus').textContent = '';
    }
    if (id === 'addExerciseModal') {
        document.getElementById('exerciseSearch').value = '';
        document.getElementById('exerciseName').value = '';
        document.getElementById('exerciseDuration').value = '30';
        document.getElementById('exerciseSearchResults').innerHTML = '';
        document.getElementById('exerciseSearchResults').classList.remove('active');
    }
    if (id === 'bodyLogModal') {
        document.getElementById('bodyWeight').value = '';
        document.getElementById('bodyFat').value = '';
        document.getElementById('bodyWaist').value = '';
        document.getElementById('bodyThigh').value = '';
        document.getElementById('bodyCalf').value = '';
    }
    if (id === 'addMarkerModal') {
        // 关闭即退出编辑模式，避免下次点击地图仍走“重新选点”逻辑
        editingMarkerId = null;
        document.getElementById('markerEditId').value = '';
    }
}

// 打开记录弹窗（HTML onclick 引用，需显式定义）
function openAddFoodModal() {
    openModal('addFoodModal');
}

function openAddExerciseModal() {
    openModal('addExerciseModal');
}

function openBodyLogModal() {
    openModal('bodyLogModal');
}

// ============================================================
// 提交记录
// ============================================================
async function submitFoodLog() {
    const name = document.getElementById('foodName').value.trim();
    if (!name) {
        showToast('请输入食物名称', 'error');
        return;
    }

    const data = {
        food_name: name,
        amount: parseFloat(document.getElementById('foodAmount').value) || 100,
        unit: document.getElementById('foodUnit').value,
        meal_type: document.getElementById('mealType').value,
        kcal: parseFloat(document.getElementById('customKcal').value) || null,
        date: today()
    };

    const result = await apiPost('/api/food-logs', data);
    if (!result) return;
    if (result.success) {
        showToast(`已记录：${name} ${Math.round(result.data.kcal)} kcal`);
        closeModal('addFoodModal');
        loadFoodLogs();
        loadDailySummary();
    } else {
        showToast(result.error || '记录失败', 'error');
    }
}

async function submitExerciseLog() {
    const name = document.getElementById('exerciseName').value.trim();
    if (!name) {
        showToast('请输入运动名称', 'error');
        return;
    }

    const data = {
        exercise_name: name,
        duration_min: parseFloat(document.getElementById('exerciseDuration').value) || 30,
        intensity: document.getElementById('exerciseIntensity').value,
        date: today()
    };

    const result = await apiPost('/api/exercise-logs', data);
    if (!result) return;
    if (result.success) {
        showToast(`已记录：${name} 消耗 ${Math.round(result.data.calories_burned)} kcal`);
        closeModal('addExerciseModal');
        loadExerciseLogs();
        loadDailySummary();
    } else {
        showToast(result.error || '记录失败', 'error');
    }
}

// 快速添加推荐食物（按索引取，避免名称拼接注入）
function quickAddFood(index) {
    const f = (window._mealFoods || [])[index];
    if (!f) return;
    document.getElementById('foodName').value = f.name;
    document.getElementById('foodAmount').value = f.amount || 100;
    document.getElementById('foodUnit').value = f.unit || 'g';
    submitFoodLog();
}

// ============================================================
// 照片上传
// ============================================================
async function uploadFoodPhoto(input) {
    if (!input.files || !input.files[0]) return;

    const formData = new FormData();
    formData.append('photo', input.files[0]);

    const statusDiv = document.getElementById('uploadStatus');
    statusDiv.textContent = '📷 上传并识别中，请稍候...';

    try {
        const res = await fetch('/api/upload', { method: 'POST', body: formData });
        const data = await res.json();
        if (data.success) {
            statusDiv.textContent = '✅ 照片已上传';
            showRecognitionResult(data.data.recognition);
        } else {
            statusDiv.textContent = '❌ 上传失败: ' + (data.error || '');
        }
    } catch (err) {
        statusDiv.textContent = '❌ 上传失败: ' + err.message;
    }
}

function showRecognitionResult(recognition) {
    const container = document.getElementById('aiRecognition');
    const totalDiv = document.getElementById('aiTotal');
    const foodsDiv = document.getElementById('aiFoods');
    const notesDiv = document.getElementById('aiNotes');

    if (!recognition || !recognition.success) {
        container.style.display = 'none';
        return;
    }

    const foods = recognition.foods || [];
    const total = recognition.total_calories || 0;

    totalDiv.textContent = `约 ${total} kcal`;

    if (foods.length > 0) {
        foodsDiv.innerHTML = foods.map((f, i) => `
            <div class="ai-food-item">
                <span class="ai-food-name">${escapeHtml(f.name)}</span>
                <span class="ai-food-portion">${escapeHtml(f.portion || (f.amount + (f.unit || 'g')))}</span>
                <span class="ai-food-kcal">${escapeHtml(f.calories)} kcal</span>
                <button class="ai-food-add" onclick="addRecognizedFood(${i})">+ 添加</button>
            </div>
        `).join('');
        window._lastRecognition = recognition;
    } else {
        foodsDiv.innerHTML = '<div style="color:var(--text-muted);font-size:0.85rem;">未识别到食物</div>';
    }

    notesDiv.textContent = recognition.notes || '';

    // 自动填充第一个食物
    if (foods.length > 0) {
        document.getElementById('foodName').value = foods[0].name;
        document.getElementById('foodAmount').value = foods[0].amount || 100;
        document.getElementById('foodUnit').value = foods[0].unit || 'g';
        if (recognition.meal_type) {
            document.getElementById('mealType').value = recognition.meal_type;
        }
    }

    container.style.display = 'block';
}

function addRecognizedFood(index) {
    const recognition = window._lastRecognition;
    if (!recognition || !recognition.foods || !recognition.foods[index]) return;
    const food = recognition.foods[index];

    document.getElementById('foodName').value = food.name;
    document.getElementById('foodAmount').value = food.amount || 100;
    document.getElementById('foodUnit').value = food.unit || 'g';
    showToast(`已填充：${food.name}`);
}

// ============================================================
// 历史趋势
// ============================================================
let historyChart = null;

async function loadHistory(days = 7) {
    try {
        const data = await apiGet(`/api/history?days=${days}`);
        if (!data || !data.success) return;

        const ctx = document.getElementById('historyChart').getContext('2d');

        const labels = data.data.map(d => {
            const date = new Date(d.date);
            return `${date.getMonth() + 1}/${date.getDate()}`;
        });
        const intakeData = data.data.map(d => Math.round(d.intake_kcal));
        const burnedData = data.data.map(d => Math.round(d.burned_kcal));

        if (historyChart) {
            historyChart.destroy();
        }

        historyChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels,
                datasets: [
                    {
                        label: '摄入 (kcal)',
                        data: intakeData,
                        backgroundColor: 'rgba(232, 114, 156, 0.7)',
                        borderRadius: 6,
                    },
                    {
                        label: '消耗 (kcal)',
                        data: burnedData,
                        backgroundColor: 'rgba(124, 107, 181, 0.7)',
                        borderRadius: 6,
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { font: { size: 12 } }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: { color: 'rgba(0,0,0,0.05)' }
                    },
                    x: {
                        grid: { display: false }
                    }
                }
            }
        });
    } catch (err) {
        console.error('加载历史失败', err);
    }
}

// ============================================================
// 体重记录
// ============================================================
async function loadBodyLogs() {
    try {
        const data = await apiGet('/api/body-logs');
        if (!data.success) return;

        const list = document.getElementById('bodyLogList');
        if (data.data.length === 0) {
            list.innerHTML = '<div class="empty-state">暂无记录</div>';
            return;
        }

        list.innerHTML = data.data.slice(0, 10).map(log => `
            <div class="body-log-item">
                <div class="body-log-date">${escapeHtml(log.date)}</div>
                <div class="body-log-values">
                    ${log.weight_kg ? `<span>⚖️ ${escapeHtml(log.weight_kg)}kg</span>` : ''}
                    ${log.body_fat_pct ? `<span>📊 ${escapeHtml(log.body_fat_pct)}%</span>` : ''}
                    ${log.waist_cm ? `<span>📏 腰 ${escapeHtml(log.waist_cm)}</span>` : ''}
                    ${log.thigh_cm ? `<span>🦵 腿 ${escapeHtml(log.thigh_cm)}</span>` : ''}
                </div>
            </div>
        `).join('');
    } catch (err) {
        console.error('加载体重记录失败', err);
    }
}

async function submitBodyLog() {
    // 数值校验：空值允许，但填了必须是合理正数
    const fields = [
        { key: 'weight_kg', id: 'bodyWeight', low: 25, high: 300 },
        { key: 'body_fat_pct', id: 'bodyFat', low: 3, high: 70 },
        { key: 'waist_cm', id: 'bodyWaist', low: 40, high: 200 },
        { key: 'thigh_cm', id: 'bodyThigh', low: 25, high: 120 },
        { key: 'calf_cm', id: 'bodyCalf', low: 15, high: 100 },
    ];
    const data = { date: today() };
    let hasValue = false;
    for (const { key, id, low, high } of fields) {
        const raw = document.getElementById(id).value.trim();
        if (raw === '') { data[key] = null; continue; }
        const v = parseFloat(raw);
        if (isNaN(v) || v <= 0) {
            showToast('请填写有效的数值（大于 0）', 'error');
            return;
        }
        data[key] = Math.max(low, Math.min(high, v));
        hasValue = true;
    }
    if (!hasValue) {
        showToast('请至少填写一项身体数据', 'error');
        return;
    }

    const result = await apiPost('/api/body-logs', data);
    if (!result) return;
    if (result.success) {
        showToast('体重数据已记录');
        closeModal('bodyLogModal');
        loadBodyLogs();
        loadProfile();
    } else {
        showToast('记录失败', 'error');
    }
}

// ============================================================
// 个人档案
// ============================================================
async function loadProfile() {
    try {
        const data = await apiGet('/api/profile');
        if (!data || !data.success) return;

        const p = data.data;
        const card = document.getElementById('profileCard');
        card.innerHTML = `
            <div class="profile-item">
                <span class="profile-label">身高</span>
                <span class="profile-value">${p.height_cm} cm</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">体重</span>
                <span class="profile-value highlight">${p.weight_kg} kg</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">体脂率</span>
                <span class="profile-value highlight">${p.body_fat_pct}%</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">腰围</span>
                <span class="profile-value">${p.waist_cm} cm</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">大腿围</span>
                <span class="profile-value">${p.thigh_cm} cm</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">小腿围</span>
                <span class="profile-value">${p.calf_cm} cm</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">目标体脂</span>
                <span class="profile-value">${p.target_body_fat_pct}%</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">目标腰围</span>
                <span class="profile-value">${p.target_waist_cm} cm</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">周期长度</span>
                <span class="profile-value">${p.cycle_length} 天</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">经期长度</span>
                <span class="profile-value">${p.period_length} 天</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">上次月经</span>
                <span class="profile-value">${p.last_period_start || '未记录'}</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">基础代谢(BMR)</span>
                <span class="profile-value">${p.bmr || '--'} kcal</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">每日总消耗(TDEE)</span>
                <span class="profile-value">${p.tdee_computed || p.tdee} kcal</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">目标代谢(建议摄入)</span>
                <span class="profile-value highlight">${p.target_calories || '--'} kcal</span>
            </div>
            <div class="profile-item">
                <span class="profile-label">每日热量缺口</span>
                <span class="profile-value">${p.deficit != null ? p.deficit + ' kcal' : '--'}</span>
            </div>
        `;

        // 填充编辑表单
        const editBody = document.getElementById('editProfileBody');
        editBody.innerHTML = `
            <div class="form-row">
                <div class="form-group">
                    <label>身高 (cm)</label>
                    <input type="number" step="0.5" id="editHeight" value="${escapeHtml(p.height_cm)}">
                </div>
                <div class="form-group">
                    <label>体重 (kg)</label>
                    <input type="number" step="0.1" id="editWeight" value="${escapeHtml(p.weight_kg)}">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label>体脂率 (%)</label>
                    <input type="number" step="0.1" id="editBodyFat" value="${escapeHtml(p.body_fat_pct)}">
                </div>
                <div class="form-group">
                    <label>目标体脂 (%)</label>
                    <input type="number" step="0.5" id="editTargetBF" value="${escapeHtml(p.target_body_fat_pct)}">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label>腰围 (cm)</label>
                    <input type="number" step="0.5" id="editWaist" value="${escapeHtml(p.waist_cm)}">
                </div>
                <div class="form-group">
                    <label>目标腰围 (cm)</label>
                    <input type="number" step="0.5" id="editTargetWaist" value="${escapeHtml(p.target_waist_cm)}">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label>大腿围 (cm)</label>
                    <input type="number" step="0.5" id="editThigh" value="${escapeHtml(p.thigh_cm)}">
                </div>
                <div class="form-group">
                    <label>小腿围 (cm)</label>
                    <input type="number" step="0.5" id="editCalf" value="${escapeHtml(p.calf_cm)}">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label>周期长度 (天)</label>
                    <input type="number" id="editCycleLength" value="${escapeHtml(p.cycle_length)}">
                </div>
                <div class="form-group">
                    <label>经期长度 (天)</label>
                    <input type="number" id="editPeriodLength" value="${escapeHtml(p.period_length)}">
                </div>
            </div>
            <div class="form-group">
                <label>上次月经开始日期</label>
                <input type="date" id="editLastPeriod" value="${escapeHtml(p.last_period_start || '')}">
            </div>
            <div class="form-group">
                <label>活动水平（用于推算 TDEE）</label>
                <select id="editActivityLevel">
                    <option value="1.2">久坐（几乎不运动）</option>
                    <option value="1.375">轻度活动（每周 1-3 次）</option>
                    <option value="1.55">中度活动（每周 3-5 次）</option>
                    <option value="1.725">高度活动（每周 6-7 次）</option>
                </select>
                <small style="color:var(--text-muted)">每日消耗 = 基础代谢 × 活动系数</small>
            </div>
        `;
        // 设置当前活动水平
        document.getElementById('editActivityLevel').value = String(p.activity_level || 1.4);
    } catch (err) {
        console.error('加载档案失败', err);
    }
}

function openEditProfileModal() {
    openModal('editProfileModal');
}

async function submitProfile() {
    // 必填数值校验：身高/体重必须为有效正数
    const height = parseFloat(document.getElementById('editHeight').value);
    const weight = parseFloat(document.getElementById('editWeight').value);
    if (isNaN(height) || height <= 0) {
        showToast('请填写有效的身高', 'error');
        return;
    }
    if (isNaN(weight) || weight <= 0) {
        showToast('请填写有效的体重', 'error');
        return;
    }

    const data = {
        height_cm: height,
        weight_kg: weight,
        body_fat_pct: parseFloat(document.getElementById('editBodyFat').value),
        target_body_fat_pct: parseFloat(document.getElementById('editTargetBF').value),
        waist_cm: parseFloat(document.getElementById('editWaist').value),
        target_waist_cm: parseFloat(document.getElementById('editTargetWaist').value),
        thigh_cm: parseFloat(document.getElementById('editThigh').value),
        calf_cm: parseFloat(document.getElementById('editCalf').value),
        cycle_length: parseInt(document.getElementById('editCycleLength').value),
        period_length: parseInt(document.getElementById('editPeriodLength').value),
        last_period_start: document.getElementById('editLastPeriod').value,
        activity_level: parseFloat(document.getElementById('editActivityLevel').value) || 1.4,
    };

    const result = await apiPut('/api/profile', data);
    if (!result) return;
    if (result.success) {
        showToast('档案已更新');
        closeModal('editProfileModal');
        loadProfile();
        loadDailyPlan();
        loadDailySummary();
    } else {
        showToast('更新失败', 'error');
    }
}

// ============================================================
// 经期记录
// ============================================================
function openPeriodModal() {
    document.getElementById('periodStartDate').value = today();
    openModal('periodModal');
}

async function submitPeriod() {
    const data = {
        start_date: document.getElementById('periodStartDate').value,
        end_date: document.getElementById('periodEndDate').value || null,
        flow_level: parseInt(document.getElementById('periodFlow').value),
    };

    const result = await apiPost('/api/period', data);
    if (!result) return;
    if (result.success) {
        showToast('经期已记录');
        closeModal('periodModal');
        loadPeriodLogs();
        loadDailyPlan();
        loadProfile();
    } else {
        showToast(result.error || '记录失败', 'error');
    }
}

async function loadPeriodLogs() {
    const data = await apiGet('/api/period');
    if (!data || !data.success) return;
    const logs = Array.isArray(data.data) ? data.data : [];
    const box = document.getElementById('periodList');
    if (!box) return;
    if (logs.length === 0) {
        box.innerHTML = '<div class="empty-state">暂无经期记录</div>';
        return;
    }
    box.innerHTML = logs.map(l => `
        <div class="period-item">
            <div class="period-info">
                <div class="period-name">📅 ${escapeHtml(l.start_date)}${l.end_date ? ' ~ ' + escapeHtml(l.end_date) : ''}</div>
                <div class="period-meta">${l.flow_level ? '经量 ' + escapeHtml(l.flow_level) + ' 级' : ''}${l.notes ? ' · ' + escapeHtml(l.notes) : ''}</div>
            </div>
            <button class="log-delete" onclick="deletePeriodLog(${l.id})" title="删除">✕</button>
        </div>
    `).join('');
}

async function deletePeriodLog(id) {
    if (!confirm('确定删除这条经期记录？')) return;
    const result = await apiDelete(`/api/period/${id}`);
    if (!result) return;
    if (result.success) {
        showToast('已删除');
        loadPeriodLogs();
    } else {
        showToast(result.error || '删除失败', 'error');
    }
}

// ============================================================
// AI 识别配置
// ============================================================
async function openVisionConfigModal() {
    openModal('visionConfigModal');
    const data = await apiGet('/api/vision-config');
    if (!data || !data.success) return;

    const cfg = data.data;
    const statusDiv = document.getElementById('visionStatus');
    if (cfg.configured) {
        statusDiv.className = 'vision-status configured';
        statusDiv.textContent = `✅ 已配置：${cfg.provider} (${cfg.model})`;
    } else {
        statusDiv.className = 'vision-status not-configured';
        statusDiv.textContent = '⚠️ 尚未配置 API Key，当前为 Mock 模式';
    }

    document.getElementById('visionProvider').value = cfg.provider;
    document.getElementById('visionApiBase').value = cfg.api_base;
    document.getElementById('visionModel').value = cfg.model;
    document.getElementById('geminiModel').value = cfg.gemini_model || 'gemini-2.0-flash-exp';

    toggleProviderFields();
}

function toggleProviderFields() {
    const provider = document.getElementById('visionProvider').value;
    document.getElementById('openaiConfigFields').style.display = provider === 'openai' ? 'block' : 'none';
    document.getElementById('geminiConfigFields').style.display = provider === 'gemini' ? 'block' : 'none';
}

async function saveVisionConfig() {
    const provider = document.getElementById('visionProvider').value;
    const data = { provider };

    if (provider === 'openai') {
        const apiBase = document.getElementById('visionApiBase').value.trim();
        const apiKey = document.getElementById('visionApiKey').value.trim();
        const model = document.getElementById('visionModel').value.trim();
        if (apiBase) data.api_base = apiBase;
        if (apiKey) data.api_key = apiKey;
        if (model) data.model = model;
    } else if (provider === 'gemini') {
        const apiKey = document.getElementById('geminiApiKey').value.trim();
        const model = document.getElementById('geminiModel').value.trim();
        if (apiKey) data.gemini_api_key = apiKey;
        if (model) data.gemini_model = model;
    }

    const result = await apiPut('/api/vision-config', data);
    if (!result) return;
    if (result.success) {
        showToast('视觉识别配置已保存');
        closeModal('visionConfigModal');
    } else {
        showToast('保存失败', 'error');
    }
}

async function testVisionConfig() {
    const result = await apiPost('/api/vision-test', {});
    if (!result) return;
    if (result.success) {
        const data = result.data;
        if (data.configured) {
            showToast(`✅ 连接正常：${data.provider}`);
        } else {
            showToast(`⚠️ ${data.message}`, 'error');
        }
    }
}

// ============================================================
// 偏好摘要
// ============================================================
async function openPreferenceModal() {
    openModal('preferenceModal');
    const data = await apiGet('/api/preferences');
    if (!data || !data.success) return;

    const summary = data.data.summary;
    const suggestions = data.data.suggestions;
    const content = document.getElementById('preferenceContent');

    let html = '';

    if (summary.favorite_foods && summary.favorite_foods.length > 0) {
        html += `<div class="preference-section">
            <div class="preference-section-title">🍽️ 常吃食物 Top 5</div>
            <div class="preference-item-list">
                ${summary.favorite_foods.map(f => `
                    <div class="preference-item">
                        <span class="pref-name">${f.name}</span>
                        <span class="pref-count">×${f.count}</span>
                    </div>
                `).join('')}
            </div>
        </div>`;
    }

    if (summary.favorite_exercises && summary.favorite_exercises.length > 0) {
        html += `<div class="preference-section">
            <div class="preference-section-title">🏃 常做运动 Top 5</div>
            <div class="preference-item-list">
                ${summary.favorite_exercises.map(e => `
                    <div class="preference-item">
                        <span class="pref-name">${e.name}</span>
                        <span class="pref-count">×${e.count}</span>
                    </div>
                `).join('')}
            </div>
        </div>`;
    }

    if (summary.top_food_tags && summary.top_food_tags.length > 0) {
        const tagNames = {
            'high-iron': '高铁', 'high-magnesium': '高镁', 'high-calcium': '高钙',
            'high-protein': '高蛋白', 'high-fiber': '高纤维', 'omega3': 'Omega-3',
            'complex-carb': '复合碳水', 'anti-inflammatory': '抗炎', 'warm': '温热',
            'light': '清淡', 'low-fat': '低脂', 'low-cal': '低卡',
        };
        html += `<div class="preference-section">
            <div class="preference-section-title">🏷️ 偏好营养素</div>
            <div class="preference-tags">
                ${summary.top_food_tags.map(t => `
                    <span class="preference-tag">${tagNames[t.tag] || t.tag}<span class="count">×${t.count}</span></span>
                `).join('')}
            </div>
        </div>`;
    }

    if (summary.top_cravings && summary.top_cravings.length > 0) {
        html += `<div class="preference-section">
            <div class="preference-section-title">🍫 渴望模式</div>
            <div class="preference-tags">
                ${summary.top_cravings.map(c => `
                    <span class="preference-tag">${c.keyword}<span class="count">×${c.count}</span></span>
                `).join('')}
            </div>
        </div>`;
    }

    html += `<div class="preference-section">
        <div class="preference-section-title">⭐ 方案评分</div>
        <div class="preference-tags">
            <span class="preference-tag">饮食方案 ${summary.avg_diet_rating ? summary.avg_diet_rating + '/5' : '暂无'}</span>
            <span class="preference-tag">运动方案 ${summary.avg_exercise_rating ? summary.avg_exercise_rating + '/5' : '暂无'}</span>
            <span class="preference-tag">记录 ${summary.total_food_logs} 餐 / ${summary.total_exercise_logs} 次运动</span>
        </div>
    </div>`;

    if (suggestions && suggestions.length > 0) {
        html += `<div class="preference-section">
            <div class="preference-section-title">💡 个性化建议</div>
            ${suggestions.map(s => `<div class="preference-suggestion">${s}</div>`).join('')}
        </div>`;
    }

    if (!html) {
        html = '<div class="empty-state">暂无数据，开始记录饮食和运动后，系统会学习你的偏好</div>';
    }

    content.innerHTML = html;
}

// ============================================================
// 方案评价
// ============================================================
function setupRatingStars() {
    document.querySelectorAll('.stars').forEach(container => {
        const type = container.dataset.type;
        const stars = container.querySelectorAll('.star');

        stars.forEach(star => {
            star.addEventListener('click', async () => {
                const rating = parseInt(star.dataset.rating);
                stars.forEach(s => s.classList.remove('selected'));
                for (let i = 0; i < rating; i++) {
                    stars[i].classList.add('selected');
                }

                // 提交评价
                await apiPost('/api/recommendation-feedback', {
                    type,
                    rating,
                    feedback: '',
                    adjustments: ''
                });
                showToast(`已评价 ${rating} 星，方案将优化`);
            });
        });
    });
}

// ============================================================
// 搜索框选择辅助（兼容）
// ============================================================
function setupSearchSelect() {
    // 搜索框选择功能已集成在 searchFoods / searchExercises 中
}

// ============================================================
// 恋爱日历
// ============================================================
async function loadLoveCalendar() {
    try {
        const data = await apiGet('/api/love-calendar');
        if (!data || !data.success) return;

        const container = document.getElementById('loveCalendarContainer');
        if (!data.data) {
            container.innerHTML = '<div class="empty-state">还没有设置恋爱日历，点击上方按钮设置</div>';
            return;
        }

        const cal = data.data;
        loveAnniversaryDate = cal.anniversary_date;
        container.innerHTML = `
            <div class="love-hero">
                <div class="love-hero-title">我们已经在一起</div>
                <div class="love-hero-days">${cal.days_together}</div>
                <div class="love-hero-unit">天</div>
                <div class="love-hero-names">❤️ ${escapeHtml(cal.partner_name)} ❤️</div>
                <div class="love-hero-date">始于 ${cal.anniversary_date}</div>
            </div>

            <div class="love-stats-grid">
                <div class="love-stat-card">
                    <div class="love-stat-value">${cal.months_together}</div>
                    <div class="love-stat-label">个月</div>
                </div>
                <div class="love-stat-card">
                    <div class="love-stat-value">${cal.days_to_next_month !== null ? cal.days_to_next_month : '--'}</div>
                    <div class="love-stat-label">天后月纪念</div>
                    <div class="love-stat-sub">${cal.next_month_anniversary || ''}</div>
                </div>
                <div class="love-stat-card">
                    <div class="love-stat-value">${cal.days_to_next_anniversary !== null ? cal.days_to_next_anniversary : '--'}</div>
                    <div class="love-stat-label">天后周年</div>
                    <div class="love-stat-sub">${cal.next_anniversary || ''}</div>
                </div>
                <div class="love-stat-card">
                    <div class="love-stat-value">${Math.floor(cal.days_together / 7)}</div>
                    <div class="love-stat-label">周</div>
                </div>
            </div>

            <div class="love-calendar-grid">
                <div class="love-calendar-header">
                    <div class="love-calendar-title" id="loveCalendarTitle"></div>
                    <div class="love-calendar-nav">
                        <button onclick="changeLoveMonth(-1)">‹</button>
                        <button onclick="changeLoveMonth(1)">›</button>
                    </div>
                </div>
                <div class="love-calendar-weekdays">
                    <span>日</span><span>一</span><span>二</span><span>三</span><span>四</span><span>五</span><span>六</span>
                </div>
                <div class="love-calendar-days" id="loveCalendarDays"></div>
            </div>
        `;

        // 渲染日历
        renderLoveCalendar(loveCurrentMonth, cal.anniversary_date);
    } catch (err) {
        console.error('加载恋爱日历失败', err);
    }
}

let loveCurrentMonth = new Date();
let loveAnniversaryDate = null;

function changeLoveMonth(delta) {
    loveCurrentMonth.setMonth(loveCurrentMonth.getMonth() + delta);
    renderLoveCalendar(loveCurrentMonth, loveAnniversaryDate);
}

function renderLoveCalendar(date, anniversaryDateStr) {
    const year = date.getFullYear();
    const month = date.getMonth();
    document.getElementById('loveCalendarTitle').textContent = `${year}年${month + 1}月`;

    const firstDay = new Date(year, month, 1);
    const lastDay = new Date(year, month + 1, 0);
    const startWeekday = firstDay.getDay();
    const daysInMonth = lastDay.getDate();

    const prevLastDay = new Date(year, month, 0).getDate();

    const annivDate = anniversaryDateStr ? new Date(anniversaryDateStr) : null;
    const today = new Date();
    const todayStr = formatDate(today);

    let html = '';

    // 上月填充
    for (let i = startWeekday - 1; i >= 0; i--) {
        html += `<div class="love-calendar-day other-month">${prevLastDay - i}</div>`;
    }

    // 当月
    for (let d = 1; d <= daysInMonth; d++) {
        const currentDate = new Date(year, month, d);
        const dateStr = formatDate(currentDate);
        let cls = 'love-calendar-day';
        if (dateStr === todayStr) cls += ' today';
        if (annivDate && currentDate.getDate() === annivDate.getDate() && currentDate.getMonth() === annivDate.getMonth()) {
            cls += ' anniversary';
        }
        html += `<div class="${cls}">${d}</div>`;
    }

    // 下月填充
    const totalCells = startWeekday + daysInMonth;
    const remaining = (7 - totalCells % 7) % 7;
    for (let d = 1; d <= remaining; d++) {
        html += `<div class="love-calendar-day other-month">${d}</div>`;
    }

    document.getElementById('loveCalendarDays').innerHTML = html;
}

function openLoveCalendarModal() {
    // 预填充现有数据
    apiGet('/api/love-calendar').then(data => {
        if (data.success && data.data) {
            document.getElementById('lovePartnerName').value = data.data.partner_name || '';
            document.getElementById('loveAnniversaryDate').value = data.data.anniversary_date || '';
            document.getElementById('loveNote').value = data.data.note || '';
        }
    });
    openModal('loveCalendarModal');
}

async function submitLoveCalendar() {
    const partnerName = document.getElementById('lovePartnerName').value.trim() || '宝贝';
    const anniversaryDate = document.getElementById('loveAnniversaryDate').value;
    const note = document.getElementById('loveNote').value.trim();

    if (!anniversaryDate) {
        showToast('请选择在一起日期', 'error');
        return;
    }

    const result = await apiPost('/api/love-calendar', {
        partner_name: partnerName,
        anniversary_date: anniversaryDate,
        note: note || null,
    });
    if (!result) return;

    if (result.success) {
        showToast('恋爱日历已保存 ❤️');
        closeModal('loveCalendarModal');
        loadLoveCalendar();
    } else {
        showToast(result.error || '保存失败', 'error');
    }
}

// ============================================================
// 地图足迹
// ============================================================
let leafletMap = null;
let currentMapType = 'beijing';
let mapMarkers = [];
let mapClickLatLng = null;
let selectedEmoji = '📍';
let editingMarkerId = null;  // 非 null 表示正在编辑该标记

const MAP_CONFIGS = {
    beijing: {
        center: [39.9042, 116.4074],
        zoom: 11,
    },
    china: {
        center: [35.0, 105.0],
        zoom: 4,
    },
};

// 高德瓦片底图（实时路网/卫星，无需 Key）
const AMAP_TILE = {
    vector: 'https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}',
    satellite: 'https://webst0{s}.is.autonavi.com/appmaptile?style=6&x={x}&y={y}&z={z}',
};
const AMAP_SUBDOMAINS = ['1', '2', '3', '4'];
let mapLayerType = 'vector';
let tileLayerObj = null;

// 高德地标搜索
let amapKey = '';
let amapSecurityCode = '';
let amapReady = false;
let amapLoading = null;
let amapPlaceSearch = null;
let mapSearchTimer = null;
let mapPois = [];

function addTileLayer() {
    if (tileLayerObj && leafletMap) {
        leafletMap.removeLayer(tileLayerObj);
    }
    tileLayerObj = L.tileLayer(AMAP_TILE[mapLayerType] || AMAP_TILE.vector, {
        subdomains: AMAP_SUBDOMAINS,
        attribution: '© 高德地图',
        maxZoom: 18,
    }).addTo(leafletMap);
}

function toggleMapLayer() {
    mapLayerType = mapLayerType === 'vector' ? 'satellite' : 'vector';
    const btn = document.getElementById('mapLayerBtn');
    if (btn) btn.textContent = mapLayerType === 'vector' ? '🗺️ 矢量' : '🛰️ 卫星';
    addTileLayer();
}

function loadMapTab() {
    if (!leafletMap) {
        initLeafletMap();
    } else {
        // 刷新地图尺寸（从其他 tab 切回来时）
        setTimeout(() => leafletMap.invalidateSize(), 100);
    }
    loadAmapConfig();
    loadMarkers(currentMapType);
}

// ============================================================
// 高德地图：Key 配置 + 地标搜索
// ============================================================
async function loadAmapConfig() {
    const data = await apiGet('/api/amap-config');
    if (!data || !data.success) return;
    const cfg = data.data || {};
    amapKey = cfg.key || '';
    amapSecurityCode = cfg.security_code || '';
    if (amapKey) {
        await initAmapSdk();
    } else {
        const input = document.getElementById('mapSearchInput');
        if (input) input.placeholder = '🔍 搜索地标（需先在右上角 ⚙️ 配置高德 Key）';
    }
}

async function initAmapSdk() {
    if (amapReady) return;
    if (window.AMap) {
        amapReady = true;
        return;
    }
    if (amapLoading) return amapLoading;
    if (!amapKey) return;

    amapLoading = new Promise((resolve, reject) => {
        if (amapSecurityCode) {
            window._AMapSecurityConfig = { securityJsCode: amapSecurityCode };
        }
        const script = document.createElement('script');
        script.src = 'https://webapi.amap.com/maps?v=2.0&key='
            + encodeURIComponent(amapKey)
            + '&plugin=AMap.PlaceSearch';
        script.onload = () => {
            amapPlaceSearch = new window.AMap.PlaceSearch({ pageSize: 8, pageIndex: 1 });
            amapReady = true;
            resolve();
        };
        script.onerror = () => reject(new Error('高德地图 SDK 加载失败'));
        document.head.appendChild(script);
    });

    try {
        await amapLoading;
    } catch (err) {
        console.error('高德地图 SDK 加载失败', err);
        showToast('高德地图 SDK 加载失败，请检查网络或 Key', 'error');
    } finally {
        amapLoading = null;
    }
}

function onMapSearchInput(keyword) {
    clearTimeout(mapSearchTimer);
    const box = document.getElementById('mapSearchResults');
    if (!box) return;
    if (!keyword || !keyword.trim()) {
        box.classList.remove('active');
        box.innerHTML = '';
        return;
    }
    if (!amapReady && !amapKey) {
        box.innerHTML = '<div class="map-search-item map-search-tip">⚠️ 未配置高德 Key，无法搜索（点右上角 ⚙️ 配置）</div>';
        box.classList.add('active');
        return;
    }
    mapSearchTimer = setTimeout(() => searchMapPlaces(keyword.trim()), 400);
}

async function searchMapPlaces(keyword) {
    const box = document.getElementById('mapSearchResults');
    if (!box) return;
    if (!amapPlaceSearch) {
        await initAmapSdk();
    }
    if (!amapPlaceSearch) {
        box.innerHTML = '<div class="map-search-item map-search-tip">高德地图 SDK 未就绪，请稍后重试</div>';
        box.classList.add('active');
        return;
    }
    box.innerHTML = '<div class="map-search-item map-search-tip">搜索中…</div>';
    box.classList.add('active');

    amapPlaceSearch.setCity(currentMapType === 'beijing' ? '北京' : '中国');
    amapPlaceSearch.search(keyword, (status, result) => {
        const pois = (result && result.poiList && result.poiList.pois) || [];
        mapPois = pois;
        if (status === 'complete' && pois.length > 0) {
            box.innerHTML = pois.map((p, i) => `
                <div class="map-search-item" onclick="selectMapPoi(${i})">
                    <div class="poi-name">${escapeHtml(p.name)}</div>
                    <div class="poi-addr">${escapeHtml(p.address || '')}</div>
                </div>
            `).join('');
        } else {
            box.innerHTML = '<div class="map-search-item map-search-tip">未找到相关地点</div>';
        }
        box.classList.add('active');
    });
}

function selectMapPoi(index) {
    const p = mapPois[index];
    if (!p || !p.location) return;
    const lat = p.location.lat;
    const lng = p.location.lng;
    if (leafletMap) leafletMap.setView([lat, lng], 15);
    document.getElementById('markerLat').value = lat.toFixed(6);
    document.getElementById('markerLng').value = lng.toFixed(6);
    mapClickLatLng = { lat, lng };
    document.getElementById('mapSearchResults').classList.remove('active');
    if (editingMarkerId) {
        updateMarkerPosText();
        return;
    }
    openAddMarkerModal(p.name || '');
}

function openAmapConfigModal() {
    openModal('amapConfigModal');
    const data = apiGet('/api/amap-config');
    data.then(res => {
        if (!res || !res.success) return;
        const cfg = res.data || {};
        const status = document.getElementById('amapStatus');
        if (cfg.configured) {
            status.className = 'vision-status configured';
            status.textContent = '✅ 已配置高德 Key，地标搜索可用';
        } else {
            status.className = 'vision-status not-configured';
            status.textContent = '⚠️ 未配置 Key 时，底图仍为高德实时路网，但无法使用地标搜索';
        }
        document.getElementById('amapKey').value = cfg.key || '';
        document.getElementById('amapSecurityCode').value = cfg.security_code || '';
    });
}

async function saveAmapConfig() {
    const key = document.getElementById('amapKey').value.trim();
    const securityCode = document.getElementById('amapSecurityCode').value.trim();
    const result = await apiPut('/api/amap-config', { key, security_code: securityCode });
    if (!result) return;
    if (result.success) {
        showToast('高德地图配置已保存');
        closeModal('amapConfigModal');
        await loadAmapConfig();
    } else {
        showToast(result.error || '保存失败', 'error');
    }
}

function initLeafletMap() {
    const config = MAP_CONFIGS[currentMapType];
    leafletMap = L.map('leafMap').setView(config.center, config.zoom);

    addTileLayer();

    leafletMap.on('click', onMapClick);
}

// 地图点击：编辑模式下重新选点，否则打开新增弹窗
function onMapClick(e) {
    mapClickLatLng = e.latlng;
    document.getElementById('markerLat').value = e.latlng.lat.toFixed(6);
    document.getElementById('markerLng').value = e.latlng.lng.toFixed(6);
    if (editingMarkerId) {
        updateMarkerPosText();
        return;
    }
    openAddMarkerModal();
}

function switchMapType(type) {
    currentMapType = type;

    // 更新按钮状态
    document.querySelectorAll('.map-type-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.map === type);
    });

    // 清除旧标记
    if (leafletMap) {
        leafletMap.eachLayer(layer => {
            if (layer instanceof L.Marker) {
                leafletMap.removeLayer(layer);
            }
        });
    }

    // 重新初始化地图
    const config = MAP_CONFIGS[type];
    if (leafletMap) {
        leafletMap.remove();
    }
    leafletMap = L.map('leafMap').setView(config.center, config.zoom);
    addTileLayer();

    leafletMap.on('click', onMapClick);

    loadMarkers(type);
}

async function loadMarkers(type) {
    try {
        const data = await apiGet(`/api/map-markers?type=${type}`);
        if (!data || !data.success) return;

        mapMarkers = Array.isArray(data.data) ? data.data : [];

        // 清除已有标记
        if (leafletMap) {
            leafletMap.eachLayer(layer => {
                if (layer instanceof L.Marker) {
                    leafletMap.removeLayer(layer);
                }
            });
        }

        // 添加标记到地图
        mapMarkers.forEach(m => {
            const marker = L.marker([m.lat, m.lng]).addTo(leafletMap);
            const visit = m.visit_date ? `<div class="popup-note">📅 ${escapeHtml(m.visit_date)}</div>` : '';
            marker.bindPopup(`
                <div class="popup-title">${escapeHtml(m.emoji || '📍')} ${escapeHtml(m.name)}</div>
                ${m.note ? `<div class="popup-note">${escapeHtml(m.note)}</div>` : ''}
                ${visit}
                <div class="popup-actions">
                    <span class="popup-edit" onclick="openEditMarkerModal(${m.id})">编辑</span>
                    <span class="popup-delete" onclick="deleteMarker(${m.id})">删除</span>
                </div>
            `);
        });

        // 更新列表
        renderMarkerList(mapMarkers);
    } catch (err) {
        console.error('加载标记失败', err);
    }
}

function renderMarkerList(markers) {
    const list = document.getElementById('markerList');
    const count = document.getElementById('markerCount');
    count.textContent = markers.length > 0 ? `(${markers.length})` : '';

    if (markers.length === 0) {
        list.innerHTML = '<div class="empty-state">暂无标记，点击地图添加你们去过的地方</div>';
        return;
    }

    list.innerHTML = markers.map(m => `
        <div class="marker-item">
            <div class="marker-emoji">${escapeHtml(m.emoji || '📍')}</div>
            <div class="marker-info">
                <div class="marker-name">${escapeHtml(m.name)}</div>
                ${m.visit_date ? `<div class="marker-note">📅 ${escapeHtml(m.visit_date)}</div>` : ''}
                ${m.note ? `<div class="marker-note">${escapeHtml(m.note)}</div>` : ''}
            </div>
            <button class="marker-edit" onclick="openEditMarkerModal(${m.id})" title="编辑">✏️</button>
            <button class="marker-delete" onclick="deleteMarker(${m.id})" title="删除">✕</button>
        </div>
    `).join('');
}

function openAddMarkerModal(prefillName) {
    editingMarkerId = null;
    document.getElementById('markerModalTitle').textContent = '📍 添加标记';
    document.getElementById('markerSubmitBtn').textContent = '添加';
    document.getElementById('markerName').value = prefillName || '';
    document.getElementById('markerNote').value = '';
    document.getElementById('markerVisitDate').value = today();
    document.getElementById('markerPosGroup').style.display = 'none';
    document.getElementById('markerEditId').value = '';
    selectedEmoji = '📍';
    document.querySelectorAll('.emoji-option').forEach(el => {
        el.classList.toggle('selected', el.dataset.emoji === '📍');
    });
    openModal('addMarkerModal');
}

function openEditMarkerModal(markerId) {
    const m = (mapMarkers || []).find(x => x.id === markerId);
    if (!m) {
        showToast('标记不存在或已删除', 'error');
        return;
    }
    editingMarkerId = markerId;
    document.getElementById('markerModalTitle').textContent = '✏️ 编辑标记';
    document.getElementById('markerSubmitBtn').textContent = '保存';
    document.getElementById('markerName').value = m.name;
    document.getElementById('markerNote').value = m.note || '';
    document.getElementById('markerVisitDate').value = m.visit_date || '';
    document.getElementById('markerLat').value = m.lat;
    document.getElementById('markerLng').value = m.lng;
    document.getElementById('markerEditId').value = m.id;
    document.getElementById('markerPosGroup').style.display = '';
    updateMarkerPosText();
    selectedEmoji = m.emoji || '📍';
    document.querySelectorAll('.emoji-option').forEach(el => {
        el.classList.toggle('selected', el.dataset.emoji === selectedEmoji);
    });
    openModal('addMarkerModal');
}

function updateMarkerPosText() {
    const lat = document.getElementById('markerLat').value;
    const lng = document.getElementById('markerLng').value;
    document.getElementById('markerPosText').value = (lat && lng) ? `${lat}, ${lng}` : '';
}

// Emoji 选择器事件
document.addEventListener('click', function(e) {
    const opt = e.target.closest('.emoji-option');
    if (opt) {
        document.querySelectorAll('.emoji-option').forEach(el => el.classList.remove('selected'));
        opt.classList.add('selected');
        selectedEmoji = opt.dataset.emoji;
    }
});

async function submitMapMarker() {
    const name = document.getElementById('markerName').value.trim();
    const note = document.getElementById('markerNote').value.trim();
    const visitDate = document.getElementById('markerVisitDate').value || null;
    const lat = parseFloat(document.getElementById('markerLat').value);
    const lng = parseFloat(document.getElementById('markerLng').value);

    if (!name) {
        showToast('请填写地点名称', 'error');
        return;
    }
    if (isNaN(lat) || isNaN(lng)) {
        showToast('请先点击地图选择位置', 'error');
        return;
    }

    const payload = {
        lat,
        lng,
        name,
        note: note || null,
        emoji: selectedEmoji,
        visit_date: visitDate,
    };

    let result;
    if (editingMarkerId) {
        result = await apiPut(`/api/map-markers/${editingMarkerId}`, payload);
    } else {
        payload.map_type = currentMapType;
        result = await apiPost('/api/map-markers', payload);
    }

    if (!result) return;  // 会话失效已跳转

    if (result.success) {
        showToast(editingMarkerId ? '标记已更新' : '标记已添加 📍');
        closeModal('addMarkerModal');
        loadMarkers(currentMapType);
    } else {
        showToast(result.error || '保存失败', 'error');
    }
}

async function deleteMarker(markerId) {
    if (!confirm('确定删除这个标记吗？')) return;
    const result = await apiDelete(`/api/map-markers/${markerId}`);
    if (!result) return;
    if (result.success) {
        showToast('标记已删除');
        loadMarkers(currentMapType);
    } else {
        showToast(result.error || '删除失败', 'error');
    }
}
