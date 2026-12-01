// pages/food/food.js
var api = require('../../utils/api.js');
var app = getApp();

Page({
  data: {
    mealType: 'breakfast',
    searchKeyword: '',
    searchResults: [],
    selectedFood: null,
    quantity: 100,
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

  selectMeal(e) {
    this.setData({ mealType: e.currentTarget.dataset.meal });
  },

  onSearchInput(e) {
    this.setData({ searchKeyword: e.detail.value });
  },

  searchFood() {
    var that = this;
    var keyword = this.data.searchKeyword;
    if (!keyword) {
      this.setData({ searchResults: [] });
      return;
    }
    api.get('/api/search-food?keyword=' + encodeURIComponent(keyword)).then(function(res) {
      if (res.success) {
        that.setData({ searchResults: res.data || [] });
      }
    });
  },

  selectFood(e) {
    var food = e.currentTarget.dataset.food;
    this.setData({
      selectedFood: food,
      searchResults: [],
      searchKeyword: food.name
    });
  },

  onQuantityChange(e) {
    this.setData({ quantity: e.detail.value });
  },

  submitFood() {
    var that = this;
    var food = this.data.selectedFood;
    if (!food) return;

    this.setData({ loading: true });
    api.post('/api/food-log', {
      food_name: food.name,
      quantity: this.data.quantity,
      meal_type: this.data.mealType,
      kcal: Math.round(food.kcal * this.data.quantity / 100),
      protein_g: food.protein_g || 0,
      fat_g: food.fat_g || 0,
      carbs_g: food.carbs_g || 0
    }).then(function(res) {
      that.setData({ loading: false });
      if (res.success) {
        wx.showToast({ title: '记录成功', icon: 'success' });
        that.setData({
          selectedFood: null,
          searchKeyword: '',
          quantity: 100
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
    api.get('/api/food-logs?date=' + today).then(function(res) {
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
