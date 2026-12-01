// utils/api.js - API 请求工具

var app = getApp();

function getBaseUrl() {
  return app.globalData.baseUrl;
}

function request(options) {
  return new Promise(function(resolve, reject) {
    wx.request({
      url: getBaseUrl() + options.url,
      method: options.method || 'GET',
      data: options.data || {},
      timeout: 30000,
      header: {
        'Content-Type': 'application/json',
        'Authorization': app.globalData.token ? 'Bearer ' + app.globalData.token : ''
      },
      success: function(res) {
        console.log('请求成功:', options.url, res.statusCode, res.data);
        if (res.statusCode === 200) {
          resolve(res.data);
        } else if (res.statusCode === 401) {
          app.logout();
          wx.reLaunch({ url: '/pages/login/login' });
          reject(res.data);
        } else {
          reject(res.data);
        }
      },
      fail: function(err) {
        console.error('网络请求失败:', err);
        wx.showToast({ title: '网络错误: ' + (err.errMsg || ''), icon: 'none', duration: 5000 });
        reject(err);
      }
    });
  });
}

function get(url, data) {
  return request({ url: url, method: 'GET', data: data });
}

function post(url, data) {
  return request({ url: url, method: 'POST', data: data });
}

function put(url, data) {
  return request({ url: url, method: 'PUT', data: data });
}

function del(url) {
  return request({ url: url, method: 'DELETE' });
}

module.exports = {
  get: get,
  post: post,
  put: put,
  del: del,
  request: request,
  getBaseUrl: getBaseUrl
};
