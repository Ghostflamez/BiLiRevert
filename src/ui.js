// 模块 B：ui —— 在"换一换"按钮下方挂载"回退"按钮，只依赖 window.__biliRevert
(function () {
  'use strict';
  const ORIG = '.feed-roll-btn', MINE = 'biliRevert-btn', GAP = 8;
  // 外层需要从原按钮复制的计算样式（外层不能带 feed-roll-btn，否则会被 core 误判为用户刷新）
  // transform：原按钮带 translateX 偏移，需同步；height 不复制，按"回退"两字自适应
  const PROPS = ['position', 'right', 'width', 'transform', 'z-index', 'display', 'flex-direction',
    'align-items', 'justify-content', 'box-sizing', 'padding', 'border-radius', 'background-color'];
  // 撤销箭头图标（24×24 填充风格）
  const UNDO_D = 'M12.5 8c-2.65 0-5.05.99-6.9 2.6L2 7v9h9l-3.62-3.62c1.39-1.16 3.16-1.88 5.12-1.88 3.54 0 6.55 2.31 7.6 5.5l2.37-.78C21.08 11.03 17.15 8 12.5 8z';
  const SVG_NS = 'http://www.w3.org/2000/svg';

  let btn = null, orig = null, count = 0, busy = false, ro = null, rafId = 0;

  // 禁用 / loading 态，以及悬停提示
  const css = `.${MINE}.is-disabled{opacity:.4;cursor:not-allowed}.${MINE}.is-disabled *{cursor:not-allowed}` +
    `.${MINE}.is-busy{opacity:.6;cursor:progress}.${MINE}.is-busy *{cursor:progress}`;

  function render() {
    if (!btn) return;
    const off = count === 0;
    btn.classList.toggle('is-disabled', off && !busy);
    btn.classList.toggle('is-busy', busy);
    btn.setAttribute('aria-disabled', String(off || busy));
    btn.title = off ? '没有可回退的推荐' : `回退到上一组推荐（剩余 ${count} 次）`;
  }

  // 用原按钮实际位置计算 top，right 跟随原按钮
  function place() {
    if (!btn || !orig || !orig.isConnected) return;
    btn.style.top = (orig.offsetTop + orig.offsetHeight + GAP) + 'px';
    btn.style.right = getComputedStyle(orig).right;
  }

  // 把原 svg 的内部替换为撤销箭头，保留宽高、class 等属性
  function swapIcon(svg) {
    if (!svg) return;
    const old = svg.querySelector('path');
    const fill = old && old.getAttribute('fill');
    svg.setAttribute('viewBox', '0 0 24 24');
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    const p = document.createElementNS(SVG_NS, 'path');
    p.setAttribute('d', UNDO_D);
    p.setAttribute('fill', fill && fill !== 'none' ? fill : 'currentColor');
    svg.appendChild(p);
  }

  function mount(o) {
    const el = o.cloneNode(true);
    const cs = getComputedStyle(o);
    el.className = MINE;
    el.removeAttribute('id');
    el.style.cssText = PROPS.map(k => `${k}:${cs.getPropertyValue(k)}`).join(';');
    swapIcon(el.querySelector('svg'));
    const text = el.querySelector('.roll-btn-text');
    if (text) text.textContent = '回退';
    // 捕获阶段拦截：阻止冒泡与默认行为，不触发原按钮刷新
    el.addEventListener('click', onClick, true);
    o.after(el);
    btn = el; orig = o;
    if (ro) ro.disconnect();
    if (window.ResizeObserver) { ro = new ResizeObserver(place); ro.observe(o); }
    place(); render();
  }

  async function onClick(e) {
    e.preventDefault(); e.stopPropagation();
    const api = window.__biliRevert;
    if (busy || count === 0 || !api || typeof api.revert !== 'function') return;
    busy = true; render();
    try { await api.revert(); } catch (_) { /* 静默 */ }
    busy = false;
    if (typeof api.count === 'function') count = api.count();
    render(); place();
  }

  // 检查挂载状态：原按钮存在且后面没有回退按钮时挂载；旧的孤儿按钮清理掉
  function check() {
    rafId = 0;
    try {
      const o = document.querySelector(ORIG);
      if (!o) return;
      if (btn && (btn.previousElementSibling !== o || !btn.isConnected)) { btn.remove(); btn = null; }
      if (!btn && !(o.nextElementSibling && o.nextElementSibling.classList.contains(MINE))) mount(o);
      else place();
    } catch (_) { /* 静默 */ }
  }
  const schedule = () => { if (!rafId) rafId = requestAnimationFrame(check); };

  // 订阅 core 的栈变化；core 可能稍晚出现，轮询约 5 秒后放弃
  function bindApi() {
    let tries = 0;
    const t = setInterval(() => {
      const api = window.__biliRevert;
      if (api && typeof api.onChange === 'function') {
        clearInterval(t);
        if (typeof api.count === 'function') count = api.count();
        api.onChange(n => { count = n | 0; render(); });
        render();
      } else if (++tries > 25) clearInterval(t);
    }, 200);
  }

  function init() {
    const style = document.createElement('style');
    style.textContent = css;
    (document.head || document.documentElement).appendChild(style);
    new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true });
    schedule(); bindApi();
  }

  if (document.body) init();
  else document.addEventListener('DOMContentLoaded', init, { once: true });
})();
