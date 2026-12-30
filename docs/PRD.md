# BiLiRevert PRD（简版）

## 1. 目标
在 B 站首页（`https://www.bilibili.com/`）"换一换"按钮（`.feed-roll-btn`，内含 `span.roll-btn-text`）正下方，添加一个外观一致的"回退"按钮。点击后把推荐视频恢复到上一次刷新前的内容，最多连续回退 3 次。

## 2. 调研结论（已实测）
- 推荐区：`.recommended-container_floor-aside > .container.is-version8 > .feed-card × 10`；按钮容器 `.feed-roll-btn` 为 `position:absolute; right:-40px; top:0`，宽 40px、高约 90px，竖排文字"换一换"。
- 刷新请求：`window.fetch`，URL 匹配 `/feed/rcmd`（`/x/web-interface/wbi/index/top/feed/rcmd`），响应体 `{code:0, data:{item:[...]}}`。
- Vue 3 生产构建，组件私有状态取不到；修改 Pinia `feed` store 不会触发重渲染，替换 `store.getRecommend` 也不会被调用。
- **可行方案（已验证）**：hook `fetch`，缓存响应文本；回退时设置"重放体"，再程序化点击原生按钮，hook 直接返回 `new Response(重放体)`，Vue 用旧数据正常渲染。
- 首屏数据来自 SSR：Pinia `feed` store 的 `data.recommend`（取法：`document.querySelector('#app').__vue_app__.config.globalProperties.$pinia._s.get('feed').data.recommend`）。包成 `{code:0,message:'0',ttl:1,data:recommend}` 后重放，已验证可行。
- 同一接口可能还用于下方无限滚动加载，所以只记录"由换一换按钮触发"的请求。

## 3. 功能需求
1. 回退按钮紧贴在换一换按钮下方（间距约 8px），样式、尺寸、图标风格和 hover 效果与原按钮一致，文字为竖排"回退"。
2. 历史栈：每次真实刷新成功后，把刷新前显示的那组数据压栈，栈深上限 3，超出时丢弃最旧的。
3. 点击回退：弹出栈顶，重放给原生刷新流程；回退本身不压栈。
4. 栈为空时按钮呈禁用态（半透明，`cursor:not-allowed`），并可在 title 中显示剩余可回退次数。
5. 回退执行期间防止重复点击。
6. 不影响原有换一换功能、无限滚动加载，以及首页其他请求。

## 4. 非功能
- 单文件 Tampermonkey 脚本，`@run-at document-start`，`@grant none`（直接在页面上下文 hook `fetch`），无外部依赖。
- 代码精简，具备容错：DOM 改版、找不到元素时静默失效，不报错、不破坏页面。

## 5. 模块与接口约定
脚本通过 `window.__biliRevert`（模块间共享对象）通信：

### 模块 A：core（`src/core.js`）—— 数据层
- 在 document-start 时 hook `window.fetch`。
- 捕获阶段监听 `document` 上的 click：命中 `.feed-roll-btn` 且不是脚本自己触发的点击时，标记"下一个 rcmd 请求是用户刷新"。
- 维护 `current`（当前显示的响应文本；首次刷新前为空，此时从 Pinia SSR 数据合成）和 `history`（数组，最大长度 3）。
- 对外暴露：
  - `__biliRevert.canRevert(): boolean`
  - `__biliRevert.count(): number`
  - `__biliRevert.revert(): Promise<boolean>`（设置重放体 → 点击原生按钮 → 请求被消费后 resolve）
  - `__biliRevert.onChange(cb)`（栈变化时回调，UI 用来更新状态）

### 模块 B：ui（`src/ui.js`）—— 视图层
- 等待 `.feed-roll-btn` 出现（用 MutationObserver，节点被重建时能重新挂载）。
- 参照原按钮的结构和样式（cloneNode 后修改，或复用相同的 class），生成 `.biliRevert-btn`，放在原按钮下方。
- 点击时调用 `__biliRevert.revert()`；订阅 `onChange` 切换禁用态。
- 只依赖第 5 节的接口，不直接接触 fetch。

### 集成（主代理）
把 A、B 合成为 `BiLiRevert.user.js`（含元数据头），并在浏览器中做端到端验证。

## 6. 验收
- 连续换一换 4 次，再回退 3 次，依次看到前 3 组内容，之后按钮禁用。
- 首屏刷新 1 次后回退，能回到首屏内容。
- 回退后再点换一换，仍然获取新内容，且历史正确压栈。
- 下拉加载更多不受影响，也不进入历史。
