// pages/login/login.js
var api = require('../../utils/api.js');
var app = getApp();

Page({
  data: {
    activeTab: 'login',
    messageText: '',
    messageType: '',
    loading: false,
    loginForm: {
      username: '',
      password: ''
    },
    registerForm: {
      username: '',
      password: '',
      display_name: '',
      gender: 'female'
    }
  },

  onLoad() {
    // 如果已登录，直接进入首页
    if (app.isLoggedIn()) {
      wx.reLaunch({ url: '/pages/index/index' });
    }
  },

  switchTab(e) {
    var tab = e.currentTarget.dataset.tab;
    this.setData({
      activeTab: tab,
      messageText: '',
      messageType: ''
    });
  },

  onLoginInput(e) {
    var field = e.currentTarget.dataset.field;
    this.setData({
      ['loginForm.' + field]: e.detail.value
    });
  },

  onRegisterInput(e) {
    var field = e.currentTarget.dataset.field;
    this.setData({
      ['registerForm.' + field]: e.detail.value
    });
  },

  selectGender(e) {
    var gender = e.currentTarget.dataset.gender;
    this.setData({
      'registerForm.gender': gender
    });
  },

  handleLogin() {
    var that = this;
    var form = this.data.loginForm;

    if (!form.username || !form.password) {
      this.showMessage('请填写用户名和密码', 'error');
      return;
    }

    this.setData({ loading: true });

    api.post('/api/login', form).then(function(res) {
      that.setData({ loading: false });
      if (res.success) {
        app.login(form.username, res.data);
        wx.reLaunch({ url: '/pages/index/index' });
      } else {
        that.showMessage(res.error || '登录失败', 'error');
      }
    }).catch(function(err) {
      that.setData({ loading: false });
      that.showMessage('登录失败，请重试', 'error');
    });
  },

  handleRegister() {
    var that = this;
    var form = this.data.registerForm;

    if (!form.username || form.username.length < 2) {
      this.showMessage('用户名至少 2 个字符', 'error');
      return;
    }
    if (!form.password || form.password.length < 6) {
      this.showMessage('密码至少 6 位', 'error');
      return;
    }

    this.setData({ loading: true });

    api.post('/api/register', form).then(function(res) {
      that.setData({ loading: false });
      if (res.success) {
        app.login(form.username, res.data);
        wx.reLaunch({ url: '/pages/index/index' });
      } else {
        that.showMessage(res.error || '注册失败', 'error');
      }
    }).catch(function(err) {
      that.setData({ loading: false });
      that.showMessage('注册失败，请重试', 'error');
    });
  },

  showMessage(text, type) {
    this.setData({
      messageText: text,
      messageType: type
    });
    var that = this;
    setTimeout(function() {
      that.setData({ messageText: '', messageType: '' });
    }, 3000);
  }
});
