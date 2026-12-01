// pages/exercise/exercise.js
var api = require('../../utils/api.js');
var app = getApp();

Page({
  data: {
    searchKeyword: '',
    searchResults: [],
    selectedExercise: null,
    duration: 30,
    estimatedKcal: 0,
    loading: false,
    todayLogs: []
  },

  onLoad() {
    if (!app.isLoggedIn()) {
      wx.reLaunch({ url: '/pages/login/login' });
      return;
    }
    this.loadTodayLogs();
  },

  onShow() {
    if (app.isLoggedIn()) {
      this.loadTodayLogs();
    }
  },

  onSearchInput(e) {
    this.setData({ searchKeyword: e.detail.value });
  },

  searchExercise() {
    var that = this;
    var keyword = this.data.searchKeyword;
    if (!keyword) {
      this.setData({ searchResults: [] });
      return;
    }
    api.get('/api/search-exercise?keyword=' + encodeURIComponent(keyword)).then(function(res) {
      if (res.success) {
        that.setData({ searchResults: res.data || [] });
      }
    });
  },

  selectExercise(e) {
    var item = e.currentTarget.dataset.item;
    this.setData({
      selectedExercise: item,
      searchResults: [],
      searchKeyword: item.name
    });
    this.updateEstimatedKcal();
  },

  onDurationChange(e) {
    this.setData({ duration: e.detail.value });
    this.updateEstimatedKcal();
  },

  updateEstimatedKcal() {
    var ex = this.data.selectedExercise;
    if (!ex) return;
    var weight = 52; // default weight, will be updated from profile
    var kcal = Math.round(ex.met * weight * (this.data.duration / 60));
    this.setData({ estimatedKcal: kcal });
  },

  submitExercise() {
    var that = this;
    var ex = this.data.selectedExercise;
    if (!ex) return;

    this.setData({ loading: true });
    api.post('/api/exercise-log', {
      exercise_name: ex.name,
      duration_min: this.data.duration,
      intensity: '中',
      kcal: this.data.estimatedKcal
    }).then(function(res) {
      that.setData({ loading: false });
      if (res.success) {
        wx.showToast({ title: '记录成功', icon: 'success' });
        that.setData({
          selectedExercise: null,
          searchKeyword: '',
          duration: 30,
          estimatedKcal: 0
        });
        that.loadTodayLogs();
      } else {
        wx.showToast({ title: res.error || '记录失败', icon: 'none' });
      }
    }).catch(function() {
      that.setData({ loading: false });
      wx.showToast({ title: '记录失败', icon: 'none' });
    });
  },

  loadTodayLogs() {
    var that = this;
    var today = this.formatDate(new Date());
    api.get('/api/exercise-logs?date=' + today).then(function(res) {
      if (res.success) {
        that.setData({ todayLogs: res.data || [] });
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
