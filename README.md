<p align="center">
  <img src="assets/icon-128.png" width="96" alt="BiLiRevert">
</p>

<h1 align="center">BiLiRevert</h1>

<p align="center">B站首页推荐回退 · 手滑点了「换一换」也能找回刚才的视频</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/Ghostflamez/BiLiRevert/master/BiLiRevert.user.js"><img src="https://img.shields.io/badge/安装-Tampermonkey-fb7299" alt="安装"></a>
  <img src="https://img.shields.io/badge/version-0.1.0-00aeec" alt="version">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MITNC--1.1-lightgrey" alt="license"></a>
</p>

---

在 B 站首页"换一换"按钮正下方添加一个外观一致的 **「回退」** 按钮。点一下，推荐视频就恢复到上一次刷新前的内容。

## ✨ 功能

- **最多连续回退 3 次**，首屏最初的那一组也能回得去
- **原生外观**：和"换一换"按钮风格一致，紧贴在它下方
- 没有可回退的内容时按钮会变成半透明；鼠标悬停能看到还剩几次
- 回退之后再点"换一换"，照常获取新推荐
- **轻量无感**：无需任何额外权限（`@grant none`），没有外部依赖，不收集、不上传任何数据

## 📦 安装

1. 先安装一个用户脚本管理器，例如 [Tampermonkey](https://www.tampermonkey.net/)
2. 打开 [BiLiRevert.user.js](https://raw.githubusercontent.com/Ghostflamez/BiLiRevert/master/BiLiRevert.user.js)，脚本管理器会弹出安装页，点击安装
3. 刷新 [B站首页](https://www.bilibili.com/)，"换一换"下方就会出现"回退"按钮

## 🔧 原理

B 站首页是 Vue 3 生产构建，推荐列表存在组件的私有状态里，外部无法直接修改。所以脚本改为在网络层处理：

1. 在 `document-start` 时拦截 `window.fetch`，只处理"换一换"发出的推荐请求（`/feed/rcmd`）
2. 每次刷新成功后，把刷新前的那组响应压入历史栈（最多 3 组）
3. 点击"回退"时，脚本替你按一下原生的"换一换"，同时把栈顶的旧响应直接交给这次请求，B 站会按原有逻辑重新渲染
4. 首屏数据是服务端渲染的，脚本会在第一次刷新前从页面的 Pinia store 里读出来，合成同样格式的响应，所以首屏也能回退

页面下拉加载更多不会进入历史，也不受影响。数据只存在内存里，关掉页面就清空了。

## 🛠️ 开发

```
src/
  header.js   用户脚本元数据头
  core.js     数据层：fetch 拦截、历史栈、回退
  ui.js       视图层：克隆按钮样式并挂载回退按钮
build.ps1     合并 src/ 和许可证，生成 BiLiRevert.user.js
docs/         PRD、Greasy Fork 描述
video/        介绍视频与图标的生成脚本（Python）
assets/       图标
```

修改 `src/` 下的文件后，运行下面的命令重新生成脚本：

```powershell
./build.ps1
```

介绍视频和图标由 Python 生成，依赖 `numpy`、`Pillow`、`imageio-ffmpeg`：

```bash
python video/make_video.py              # 渲染视频 -> video/out/BiLiRevert.mp4
python video/make_video.py --preview 8  # 导出第 8 秒的预览帧
python video/make_icon.py               # 导出图标 -> assets/
```

视频里的画面全部由代码绘制，配乐也由代码合成，不包含任何第三方素材。

## 🐛 反馈

遇到问题或有建议，欢迎提 [Issue](https://github.com/Ghostflamez/BiLiRevert/issues)。B 站首页改版可能导致按钮不显示，此时脚本会静默失效，不会影响页面正常使用。

## 📄 许可证

[MIT + No Capture License (MITNC-1.1)](LICENSE)（`LicenseRef-MITNC-1.1`）。这是一份源码可用许可证，不属于 OSI 认证的开源许可证。
