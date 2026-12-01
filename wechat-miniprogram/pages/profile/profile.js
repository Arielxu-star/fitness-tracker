// pages/profile/profile.js
var api = require('../../utils/api.js');
var app = getApp();

Page({
  data: {
    userName: '',
    username: '',
    userAvatar: '👤',
    summary: {
      intake_kcal: 0,
      exercise_kcal: 0
    },
    loveDays: 0,
    monthsTogether: 0,
    daysToNextAnniv: 0,
    anniversaryDate: ''
  },

  onLoad() {
    if (!app.isLoggedIn()) {
      wx.reLaunch({ url: '/pages/login/login' });
      return;
    }
  },

  onShow() {
    if (app.isLoggedIn()) {
      this.loadData();
    }
  },

  loadData() {
    var user = app.globalData.userInfo || {};
    this.setData({
      userName: user.display_name || user.username || '用户',
      username: user.username || '',
      userAvatar: user.avatar_emoji || '👤'
    });

    this.loadSummary();
    this.loadLoveCalendar();
  },

  loadSummary() {
    var that = this;
    var today = this.formatDate(new Date());
    api.get('/api/summary?date=' + today).then(function(res) {
      if (res.success && res.data) {
        that.setData({
          summary: {
            intake_kcal: res.data.intake_kcal || 0,
            exercise_kcal: res.data.exercise_kcal || 0
          }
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
          monthsTogether: res.data.months_together || 0,
          daysToNextAnniv: res.data.days_to_next_anniversary || 0,
          anniversaryDate: res.data.anniversary_date || ''
        });
      }
    });
  },

  editProfile() {
    wx.showToast({ title: '功能开发中', icon: 'none' });
  },

  editLoveCalendar() {
    wx.showToast({ title: '功能开发中', icon: 'none' });
  },

  logout() {
    var that = this;
    wx.showModal({
      title: '确认退出',
      content: '确定要退出登录吗？',
      success: function(res) {
        if (res.confirm) {
          api.post('/api/logout', {}).then(function() {
            app.logout();
            wx.reLaunch({ url: '/pages/login/login' });
          }).catch(function() {
            app.logout();
            wx.reLaunch({ url: '/pages/login/login' });
          });
        }
      }
    });
  },

  formatDate(date) {
    var y = date.getFullYear();
    var m = String(date.getMonth() + 1).padStart(2, '0');
    var d = String(date.getDate()).padStart(2, '0');
    return y + '-' + m + '-' + d;
  }
});
