/* 官网公共脚本：导航高亮 + 图片懒加载（IntersectionObserver） */
(function () {
  'use strict';

  // 导航高亮：按路径匹配当前页
  var path = location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.main-nav a').forEach(function (a) {
    var target = a.getAttribute('href');
    if (target === path) a.classList.add('active');
    a.addEventListener('click', function () { /* 交互检查锚点：真实跳转 */ });
  });

  // 图片懒加载
  function activate(img) {
    img.src = img.getAttribute('data-src');
    img.addEventListener('load', function () {
      img.classList.add('loaded');
      img.setAttribute('data-lazy-state', 'loaded');
    });
    img.setAttribute('data-lazy-state', 'loading');
  }
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { activate(e.target); io.unobserve(e.target); }
      });
    }, { rootMargin: '80px' });
    document.querySelectorAll('img.lazy[data-src]').forEach(function (img) { io.observe(img); });
  } else {
    // 降级：无 IO 支持时直接加载
    document.querySelectorAll('img.lazy[data-src]').forEach(activate);
  }
})();
