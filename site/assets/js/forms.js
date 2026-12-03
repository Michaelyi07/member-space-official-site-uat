/* 表单交互：校验消息渲染 + 提交成功态切换（深检查目标：焦点、校验、成功态） */
(function () {
  'use strict';

  function bindForm(formId, kind, onSuccess) {
    var form = document.getElementById(formId);
    if (!form) return;
    var successBox = document.getElementById(formId + '-success');
    var recordIdEl = document.getElementById(formId + '-record-id');
    var submitBtn = form.querySelector('[type=submit]');

    function clearErrors() {
      form.querySelectorAll('.form-field.invalid').forEach(function (f) {
        f.classList.remove('invalid');
        var e = f.querySelector('.field-error');
        if (e) e.textContent = '';
      });
    }
    function showErrors(errors) {
      Object.keys(errors).forEach(function (field) {
        var wrap = form.querySelector('[name=' + field + ']');
        if (!wrap) return;
        var box = wrap.closest('.form-field');
        box.classList.add('invalid');
        var e = box.querySelector('.field-error');
        if (e) e.textContent = errors[field];
      });
    }

    // 焦点行为：focus 时给字段容器加高亮钩子（供检查用）
    form.querySelectorAll('input, select, textarea').forEach(function (el) {
      el.addEventListener('focus', function () {
        el.closest('.form-field').setAttribute('data-focus-state', 'focused');
      });
      el.addEventListener('blur', function () {
        el.closest('.form-field').setAttribute('data-focus-state', 'blurred');
      });
    });

    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      clearErrors();
      submitBtn.disabled = true;
      var payload = {};
      form.querySelectorAll('[name]').forEach(function (el) { payload[el.name] = el.value; });
      window.MockAPI.submit(kind, payload).then(function (res) {
        submitBtn.disabled = false;
        form.style.display = 'none';
        if (successBox) {
          successBox.classList.add('show');
          if (recordIdEl) recordIdEl.textContent = res.record_id;
        }
        form.setAttribute('data-submit-state', 'success');
        if (onSuccess) onSuccess(res);
      }).catch(function (err) {
        submitBtn.disabled = false;
        form.setAttribute('data-submit-state', 'validation-failed');
        if (err && err.errors) showErrors(err.errors);
      });
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    bindForm('apply-form', 'application');
    bindForm('booking-form', 'booking');
  });
})();
