// ==== 模块 A：core —— 数据层（document-start，页面上下文）====
(function () {
  'use strict';

  const MAX = 3;               // 历史栈上限
  const TIMEOUT = 5000;        // 刷新标记 / 回退等待的超时兜底（毫秒）
  const RCMD = '/feed/rcmd';   // 换一换接口特征

  const origFetch = window.fetch;
  if (typeof origFetch !== 'function') return;

  let current = null;          // 当前显示那组的响应文本
  let ssrBody = null;          // 首屏 SSR 数据合成的响应文本
  const history = [];          // 刷新前的数据栈（末尾为栈顶）
  let pendingRefresh = false;  // 下一个 rcmd 请求是否由用户点"换一换"触发
  let pendingTimer = 0;
  let replayBody = null;       // 待重放的响应文本
  let reverting = false;       // 防重入
  let selfClick = false;       // 脚本自己发起的程序化点击
  let onReplayed = null;       // 当前回退请求被消费时的回调
  const listeners = [];

  const count = () => history.length;
  const canRevert = () => history.length > 0 && !reverting;

  function notify() {
    listeners.forEach((cb) => { try { cb(count()); } catch (e) { /* 忽略回调异常 */ } });
  }

  // 从 Pinia feed store 读取首屏推荐数据，合成成接口响应文本
  function readSSR() {
    try {
      const rec = document.querySelector('#app')?.__vue_app__?.config.globalProperties.$pinia?._s.get('feed')?.data?.recommend;
      return rec ? JSON.stringify({ code: 0, message: '0', ttl: 1, data: rec }) : null;
    } catch (e) { return null; }
  }

  function getUrl(input) {
    if (typeof input === 'string') return input;
    if (input instanceof URL) return input.href;
    return (input && input.url) || '';
  }

  // 捕获阶段监听"换一换"点击，标记下一个 rcmd 请求为用户刷新
  document.addEventListener('click', (e) => {
    try {
      if (selfClick || !e.target?.closest?.('.feed-roll-btn')) return;
      // 首次刷新前先保存首屏数据（此时 store 尚未被新数据覆盖）
      if (current == null && ssrBody == null) ssrBody = readSSR();
      pendingRefresh = true;
      clearTimeout(pendingTimer);
      pendingTimer = setTimeout(() => { pendingRefresh = false; }, TIMEOUT);
    } catch (err) { /* 静默 */ }
  }, true);

  // 真实刷新成功后记录：刷新前那组压栈，新数据成为 current
  async function record(res) {
    try {
      const text = await res.text();
      if (JSON.parse(text)?.code !== 0) return;
      const prev = current != null ? current : ssrBody;
      if (prev != null) {
        history.push(prev);
        while (history.length > MAX) history.shift();
      }
      current = text;
      notify();
    } catch (e) { /* 解析失败则不记录 */ }
  }

  window.fetch = function (input) {
    let url = '';
    try { url = getUrl(input); } catch (e) { /* 忽略 */ }
    if (!url.includes(RCMD)) return origFetch.apply(this, arguments);

    try {
      // 回退：直接返回合成响应，不发真实请求、不压栈
      if (replayBody != null) {
        const body = replayBody;
        replayBody = null;
        current = body;
        if (typeof onReplayed === 'function') onReplayed();
        return Promise.resolve(new Response(body, {
          status: 200, headers: { 'content-type': 'application/json' },
        }));
      }
      // 用户刷新：透传请求，克隆响应后异步记录
      if (pendingRefresh) {
        pendingRefresh = false;
        clearTimeout(pendingTimer);
        return origFetch.apply(this, arguments).then((res) => {
          try { if (res.ok) record(res.clone()); } catch (e) { /* 静默 */ }
          return res;
        });
      }
    } catch (e) { /* 出错时回退到原始行为 */ }
    return origFetch.apply(this, arguments);
  };

  function revert() {
    if (!canRevert()) return Promise.resolve(false);
    const btn = document.querySelector('.feed-roll-btn button.roll-btn') || document.querySelector('.feed-roll-btn button');
    if (!btn) return Promise.resolve(false);

    reverting = true;
    const body = history.pop();
    replayBody = body;
    notify();

    return new Promise((resolve) => {
      const done = (ok) => {
        clearTimeout(timer);
        onReplayed = null;
        reverting = false;
        if (!ok) { // 超时未消费：撤销本次回退
          if (replayBody === body) replayBody = null;
          history.push(body);
        }
        notify();
        resolve(ok);
      };
      const timer = setTimeout(() => done(false), TIMEOUT);
      onReplayed = () => done(true);
      try {
        selfClick = true;
        btn.click();
      } catch (e) {
        done(false);
      } finally {
        selfClick = false;
      }
    });
  }

  // 对外接口；若 ui 模块已先创建该对象则合并
  window.__biliRevert = Object.assign(window.__biliRevert || {}, {
    canRevert,
    count,
    revert,
    onChange(cb) { if (typeof cb === 'function') listeners.push(cb); },
  });
})();
