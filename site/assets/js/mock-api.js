/* 接口桩（mock API 层）。
 * 对接点（README 同步说明）：正式环境由 S4-SITE 后端提供，
 *   POST /api/v1/applications  入会申请
 *   POST /api/v1/bookings      参观预约
 * 桩实现不发起任何网络请求，直接在浏览器侧生成记录并落 localStorage。 */
(function () {
  'use strict';

  function uuid() {
    return 'xxxx-4xxx-yxxx'.replace(/[xy]/g, function (c) {
      var r = (Math.random() * 16) | 0;
      return (c === 'x' ? r : (r & 0x3) | 0x8).toString(16);
    }) + '-' + Date.now().toString(36);
  }

  function validate(payload, rules) {
    var errors = {};
    Object.keys(rules).forEach(function (field) {
      var rule = rules[field];
      var v = (payload[field] || '').trim();
      if (rule.required && !v) { errors[field] = rule.label + '不能为空'; return; }
      if (v && rule.pattern && !rule.pattern.test(v)) {
        errors[field] = rule.label + rule.message;
      }
    });
    return errors;
  }

  function store(kind, record) {
    var key = 'mock_' + kind;
    var list = [];
    try { list = JSON.parse(localStorage.getItem(key) || '[]'); } catch (e) { list = []; }
    list.push(record);
    localStorage.setItem(key, JSON.stringify(list));
  }

  var applicationRules = {
    name: { required: true, label: '姓名' },
    phone: { required: true, label: '手机号', pattern: /^1[3-9]\d{9}$/, message: '格式不正确（11 位大陆手机号）' },
    company: { required: true, label: '企业名称' },
    industry: { required: true, label: '产业方向' },
    intro: { required: false, label: '企业简介' }
  };

  var bookingRules = {
    name: { required: true, label: '姓名' },
    phone: { required: true, label: '手机号', pattern: /^1[3-9]\d{9}$/, message: '格式不正确（11 位大陆手机号）' },
    company: { required: true, label: '企业名称' },
    date: { required: true, label: '参观日期' },
    note: { required: false, label: '留言' }
  };

  window.MockAPI = {
    rules: { application: applicationRules, booking: bookingRules },
    validate: function (kind, payload) { return validate(payload, window.MockAPI.rules[kind]); },
    submit: function (kind, payload) {
      return new Promise(function (resolve, reject) {
        setTimeout(function () { // 模拟网络往返
          var errors = validate(payload, window.MockAPI.rules[kind]);
          if (Object.keys(errors).length) {
            reject({ type: 'validation', errors: errors });
            return;
          }
          var record = {
            record_id: 'REC-' + uuid(),
            kind: kind,
            payload: payload,
            created_at: new Date().toISOString()
          };
          store(kind, record);
          resolve({ record_id: record.record_id, created_at: record.created_at });
        }, 300);
      });
    },
    records: function (kind) {
      try { return JSON.parse(localStorage.getItem('mock_' + kind) || '[]'); } catch (e) { return []; }
    }
  };
})();
