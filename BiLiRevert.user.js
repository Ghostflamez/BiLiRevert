// ==UserScript==
// @name         BiLiRevert - B站首页推荐回退
// @namespace    https://github.com/Ghostflamez/BiLiRevert
// @version      0.1.1
// @description  在B站首页"换一换"按钮下方添加"回退"按钮，可把推荐视频恢复到刷新前，最多回退 3 次
// @match        https://www.bilibili.com/
// @match        https://www.bilibili.com/?*
// @match        https://www.bilibili.com/index.html*
// @icon         https://raw.githubusercontent.com/Ghostflamez/BiLiRevert/master/assets/icon-64.png
// @homepageURL  https://github.com/Ghostflamez/BiLiRevert
// @supportURL   https://github.com/Ghostflamez/BiLiRevert/issues
// @license      LicenseRef-MITNC-1.1
// @run-at       document-start
// @grant        none
// ==/UserScript==
// SPDX-License-Identifier: LicenseRef-MITNC-1.1
// Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
/*
 * MIT + No Capture License (MITNC-1.1)
 * SPDX-License-Identifier: LicenseRef-MITNC-1.1
 * Source-Available License (Not OSI Open Source)
 *
 * Copyright (c) 2026 BiLiRevert contributors
 *
 * Subject to the exclusions and conditions below (including Section 2(e)),
 * permission is hereby granted, free of charge, to any person or entity
 * other than an Excluded Party obtaining a copy of this software, source
 * code, research, prose, documentation, benchmarks, datasets, weights,
 * configurations, and associated files (the "Work"), to use, copy, modify,
 * merge, publish, distribute, sublicense, and/or sell the Work.
 *
 * 1. NOTICE, CMI, AND FLOW-DOWN. Every copy or substantial portion of the
 * Work must keep the above copyright notice, this entire license (including
 * Sections 1 and 2), the SPDX identifier, and any attribution or
 * rights-management identifier the author links to this license. Where
 * protected as copyright management information (17 U.S.C. § 1202(c)) or
 * electronic rights-management information, none of it may be removed or
 * altered in copying, scraping, ingestion, or distribution. "Covered
 * Artifact" means the Work, any substantial portion or direct modification
 * of it, and any dataset, synthetic training corpus, benchmark, or
 * fine-tuned weights incorporating or derived from it (not independent
 * third-party material or unrelated end-user apps in ordinary commerce).
 * Redistributed or sublicensed Covered Artifacts remain subject to this
 * license. Grants under this license to Excluded Parties are void.
 *
 * 2. NO CAPTURE EXCLUSION AND RESERVATION OF RIGHTS. This Section limits the
 * grant. All text and data mining rights are expressly reserved (including
 * EU Directive 2019/790 Art. 4(3) and equivalent laws worldwide) and
 * licensed only to non-Excluded parties, except as non-waivable law
 * requires. No copyright, patent, database, or other right is granted to an
 * Excluded Party, absent written terms with the copyright holder.
 * (a) Excluded Party. Any public or private entity whose Controlled Group
 * trains, post-trains, or commissions a general-purpose or foundation AI
 * model on publicly available third-party works (directly or via base models
 * or synthetic data) and, for that model, its family, or successors:
 * (i) Asymmetric Research Restriction: offers a public model that blocks or
 * materially degrades lawful scientific, software, defensive security, or
 * AI/ML research (including pretraining, architecture, tokenizer, optimizer,
 * or scaling) by policy, classifier, or capability cap, while keeping an
 * internal or privileged model free of that restriction or cap; or
 * (ii) Asymmetric VIP Gating: externally offers or deploys a general-purpose
 * frontier model or capability tier to an invitation-only, discretionarily
 * vetted, government-selected, or exclusive partner group, but withholds
 * substantially equivalent capabilities from the public on practically
 * obtainable, non-discriminatory published terms ("Public Terms").
 * "Controlled Group" means the entity, its predecessors, assignors,
 * successors and assigns, any entity controlling, controlled by, or under
 * common control with it (by majority voting ownership or power to direct
 * management or policies), and any coordinating joint venture or funded
 * proxy. Excluded Parties also include (A) officers, directors, employees,
 * contractors, and agents, solely while acting for such a Controlled Group;
 * and (B) any third-party cloud distributor, marketplace, or hosting
 * intermediary, solely while and to the extent it hosts, fine-tunes,
 * evaluates, operates, or commercially distributes a model or service whose
 * restriction or gating triggers Section 2(a)(i) or 2(a)(ii) for an Excluded
 * Party, or supplies it training or evaluation data (never its unrelated
 * products, open-source teams, or non-Excluded customer workloads).
 * (b) Safe Harbors. Conduct as to a model does not trigger Section 2(a) if
 * the Controlled Group (i) publicly releases unrestricted weights of the
 * uncapped or gated model (or a substantially equivalent one) for public use
 * and research. Nor is an entity excluded solely for: (ii) narrow safeguards
 * strictly against unlawful acts, CSAM, non-consensual intimate imagery,
 * CBRN weapons, or unauthorized active cyberattacks or malware, never as a
 * pretext for Section 2(a) conduct; (iii) mandatory sanctions, export
 * controls, or binding law; (iv) one non-commercial pre-release testing,
 * red-teaming, or rollout window of up to 90 consecutive days from earliest
 * external access across a model family, not reset by renaming or
 * relaunching, after which the model goes generally available, open-weight,
 * or is permanently withdrawn; (v) for Section 2(a)(ii) only, strictly
 * internal models, non-commercial academic peer-review checkpoints up to 180
 * days before publication, bespoke single-client vertical models trained
 * predominantly on that client's proprietary data, or narrow single-domain
 * defensive cyber or bio vetting programs, while the Controlled Group's
 * general-purpose frontier models stay available on Public Terms; or (vi)
 * Public Terms pricing, usage quotas, or objective capacity waitlists.
 * (c) Excluded Uses. All reservable rights are reserved against any Excluded
 * Party, and any crawler, pipeline, harness, model, or service run by or for
 * one, to access, copy, scrape, ingest, train, post-train, reinforce,
 * distill, evaluate, benchmark, generate synthetic data from, modify,
 * distribute, or use any Covered Artifact for any purpose ("Excluded Uses").
 * (d) No Pass-Through; Independent Users; Good Faith. No licensee or data
 * intermediary may sublicense, transfer, sell, curate, or knowingly supply a
 * Covered Artifact for use by an Excluded Party; mere public hosting is not
 * a breach. Notwithstanding any other provision of this license, an
 * independent non-Excluded licensee may send any Covered Artifact to any
 * third-party AI service for its own non-Excluded purposes, and that service
 * may only perform ephemeral session-scoped inference, transient prompt
 * caching, and legally required security and abuse logging strictly for that
 * licensee (transient tokenized caches need not retain notices). No right is
 * granted to that service, including via its terms of service, to retain it
 * beyond that scope or for any other Excluded Use. Non-Excluded licensees
 * are not in breach for good-faith dealings with a party not publicly
 * announced as an Excluded Party, absent actual knowledge or written notice.
 * (e) Status Flip, Exit Ramp, Termination, Severability. On becoming an
 * Excluded Party, an entity's rights end immediately and prospectively: no
 * rights in later versions and no new or continuing Excluded Use on any
 * copy, though its earlier compliant artifacts do not retroactively
 * infringe. It and every member of its Controlled Group, including
 * later-formed ones, stay excluded (within any Section 2(a)(A)-(B) limit)
 * until 30 consecutive days of publicly verifiable cure of all triggering
 * conduct (e.g., satisfying Section 2(b)(i)); a Section 2(a)(B) intermediary
 * is cured 30 consecutive days after ceasing the covered activity, or when
 * its principal completes its cure; prospective rights then resume
 * automatically, without excusing prior infringement or overriding an
 * uncured breach termination. Any breach of Section 1 or 2 ends the
 * breaching party's rights; a non-Excluded licensee curing an unintentional
 * breach within 30 days of written notice is reinstated. Compliant
 * downstream recipients are unaffected. If any term is unenforceable, the
 * rest survives and no right passes to any Excluded Party, as far as lawful.
 *
 * 3. DISCLAIMER. THE WORK IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
 * EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
 * MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN
 * NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
 * DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
 * OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE WORK OR THE USE
 * OR OTHER DEALINGS IN THE WORK.
 */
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
