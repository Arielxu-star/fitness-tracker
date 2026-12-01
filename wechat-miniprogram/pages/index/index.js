// pages/index/index.js
var api = require('../../utils/api.js');
var app = getApp();

Page({
  data: {
    dateText: '',
    phaseText: '',
    phaseTag: 'menstrual',
    phaseDay: 1,
    userName: '',
    userAvatar: '👤',
    summary: {
      intake_kcal: 0,
      exercise_kcal: 0,
      protein_g: 0,
      fat_g: 0,
      carbs_g: 0
    },
    targetKcal: 1800,
    targetProtein: 94,
    targetFat: 47,
    targetCarbs: 250,
    proteinPct: 0,
    fatPct: 0,
    carbsPct: 0,
    plan: {},
    loveDays: 0,
    anniversaryDate: ''
  },

  onLoad() {
    if (!app.isLoggedIn()) {
      wx.reLaunch({ url: '/pages/login/login' });
      return;
    }
    this.loadData();
  },

  onShow() {
    if (app.isLoggedIn()) {
      this.loadData();
    }
  },

  loadData() {
    var that = this;
    var user = app.globalData.userInfo || {};

    this.setData({
      userName: user.display_name || user.username || '用户',
      userAvatar: user.avatar_emoji || '👤'
    });

    // 加载今日概览
    this.loadTodaySummary();
    // 加载今日计划
    this.loadTodayPlan();
    // 加载恋爱日历
    this.loadLoveCalendar();
  },

  loadTodaySummary() {
    var that = this;
    var today = this.formatDate(new Date());
    api.get('/api/summary?date=' + today).then(function(res) {
      if (res.success && res.data) {
        var summary = res.data;
        that.setData({
          summary: {
            intake_kcal: summary.intake_kcal || 0,
            exercise_kcal: summary.exercise_kcal || 0,
            protein_g: summary.protein_g || 0,
            fat_g: summary.fat_g || 0,
            carbs_g: summary.carbs_g || 0
          },
          targetKcal: summary.target_kcal || 1800,
          targetProtein: summary.target_protein || 94,
          targetFat: summary.target_fat || 47,
          targetCarbs: summary.target_carbs || 250,
          proteinPct: Math.min((summary.protein_g || 0) / (summary.target_protein || 94) * 100, 100),
          fatPct: Math.min((summary.fat_g || 0) / (summary.target_fat || 47) * 100, 100),
          carbsPct: Math.min((summary.carbs_g || 0) / (summary.target_carbs || 250) * 100, 100)
        });
      }
    });
  },

  loadTodayPlan() {
    var that = this;
    api.get('/api/recommend').then(function(res) {
      if (res.success && res.data) {
        that.setData({
          plan: res.data
        });
      }
    });
  },

  loadLoveCalendar() {
    var that = this;
    api.get('/api/love-calendar').then(function(res) {
      if (res.success && res.data) {
        that.setData({
          loveDays: res.data.days_together || 0,
          anniversaryDate: res.data.anniversary_date || ''
        });
      }
    });
  },

  formatDate(date) {
    var y = date.getFullYear();
    var m = String(date.getMonth() + 1).padStart(2, '0');
    var d = String(date.getDate()).padStart(2, '0');
    return y + '-' + m + '-' + d;
  },

  goToFood() {
    wx.switchTab({ url: '/pages/food/food' });
  },

  goToExercise() {
    wx.switchTab({ url: '/pages/exercise/exercise' });
  },

  goToProfile() {
    wx.switchTab({ url: '/pages/profile/profile' });
  },

  goToLoveCalendar() {
    wx.showToast({ title: '恋爱日历功能开发中', icon: 'none' });
  }
});
