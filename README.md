# Antigravity Token Tracker (Antigravity Token 统计与监控看板)

专为 **Google Antigravity** 打造的轻量级本地 Token 消耗统计与实时监控工具。

---

## ✨ 核心特性

1. **直接读取原生数据源**：
   - 解析 `%USERPROFILE%\.gemini\antigravity\conversations\*.db` 中的 SQLite 数据库与 Protobuf 二进制记录。
   - 提取真实的**输入 Token、缓存命中 Token、输出 Token、思维链（Thoughts）Token、调用模型及时间戳**。

2. **最新 API 计费折算与缓存节省分析**：
   - **GPT-6.1 Sol**：输入 $2.00/1M，缓存读取 $0.10/1M，输出 $10.00/1M。
   - **GPT-6 Astra**：输入 $10.00/1M，缓存读取 $1.00/1M，输出 $50.00/1M。
   - **Gemini 3.7 Flash**：输入 $0.75/1M，缓存读取 $0.075/1M，输出 $3.75/1M。
   - **Claude Fable 5.1**：输入 $10.00/1M，缓存读取 $0.25/1M，输出 $50.00/1M（Fable 5 缓存读取为 $1.00/1M）。
   - **Claude Opus 5.5**：输入 $4.00/1M，缓存读取 $0.20/1M，输出 $20.00/1M。
   - **Claude Sonnet 5.5**：输入 $2.00/1M，缓存读取 $0.20/1M，输出 $10.00/1M。
   - **Claude Opus 4.6**：输入 $5.00/1M，缓存读取 $0.50/1M，输出 $25.00/1M。
   - 支持 **人民币 (¥ CNY)** 与 **美元 ($ USD)** 实时一键切换。
   - 自动计算**上下文缓存减免节省金额**（展示若无缓存原本需支付的费用 vs 实际费用）。

3. **零外部环境依赖**：
   - 仅使用 Python 标准库（`http.server`, `sqlite3`, `json` 等），无需任何 `pip install` 操作，开箱即用。

4. **全景数据大盘**：
   - **核心指标卡**：预估总费用、缓存减免节省、总 Token、缓存命中率、总 API 请求次数。
   - **交互式图表**：每日消耗趋势图（支持按 Token / 按金额切换）、各模型消耗与费用占比环形图（Chart.js）。
   - **模型清单**：各模型单价标准、消耗占比、费用与进度条。

5. **会话级明细与单次请求费用下钻**：
   - 展现每一个对话任务的标题、工作区、模型、总 Token、预估费用、最后活跃时间。
   - 点击任意会话行可展开查看该会话下**每次 API 调用的时间戳、序号、输入/缓存/思维/输出 Token 以及单次费用与缓存节省**。
   - 支持关键词实时搜索与按模型、工作区筛选。

6. **Live 实时监听模式**：
   - 支持每 5 秒 / 15 秒 / 30 秒自动刷新，在与 Antigravity 交互对话的同时，实时观测费用与 Token 增长变化。

7. **一键导出**：
   - 支持导出**会话汇总 CSV**（含费用字段）、**单次请求级明细 CSV**（含单次费用） 以及**全量 JSON 数据**。

---

## 🚀 启动与使用方式

### 方式 1：Windows 桌面快捷方式（最便捷）
直接在您的 Windows 桌面上双击 **【Antigravity Token Tracker】** 图标即可瞬间启动独立桌面客户端！
> 如需重新生成桌面快捷方式，运行目录下的 [`create_desktop_shortcut.bat`](create_desktop_shortcut.bat) 即可。

### 方式 2：Electron 原生桌面客户端
双击运行目录下的 [`start_desktop.bat`](start_desktop.bat)，或在终端执行：
```bash
cd ai-token-tracker
npm start
```
- 拥有独立的桌面窗口、深色原生标题栏、窗口尺寸记忆。
- 支持右下角系统托盘（System Tray）双击唤出、右键快速刷新或退出。
- 支持 `F12` 开发者工具、`Ctrl+R` 重新加载、`Ctrl+Shift+R` 强制刷新。

### 方式 3：独立原生应用窗口模式 (Standalone App Window)
双击运行 [`start_app_window.bat`](start_app_window.bat)：
- 自动以独立应用模式（无浏览器地址栏和标签页）拉起专属桌面窗口。

### 方式 4：普通浏览器访问
双击运行 [`start_tracker.bat`](start_tracker.bat)：
- 在默认浏览器中打开页面访问 `http://localhost:8765`。

### 方式 5：桌面常驻条 (Desktop Bar)
双击桌面上的 **【Token 常驻条】**，或运行 `pythonw widget.pyw`：
- 屏幕右下角置顶显示 Token 数与费用，可拖到任务栏空白处；后端未运行时会自动启动。
- 单击切换 今日 / 近7天 / 累计，双击打开完整看板，右键菜单可切换货币、开机自启、全屏时隐藏。

---

## 💻 跨电脑运行指南 (Portable Across Computers)

本程序具备 **100% 纯绿色、免安装、跨设备即插即用** 的特性：

1. **零第三方库依赖 (Zero 3rd-party Dependencies)**：
   - 后端全部基于 Python 3.8+ 标准库（`sqlite3`、`http.server`、`json`、`glob` 等），新电脑只需安装了标准 Python 即可运行，**无需执行任何 `pip install`**。
   - 前端采用现代原生 Vanilla JS / CSS3 与 CDN 图表组件，**无需 `npm install` 或前端打包构建**。

2. **动态多平台用户路径自适应**：
   - 自动通过 `~`（User Profile 环境变量）动态定位当前电脑的 Antigravity、ChatGPT/Codex 与 CC-Switch 日志目录，绝无硬编码路径。

3. **迁移到新电脑步骤**：
   - 将 `antigravity-token-tracker` 文件夹直接拷贝或 Git 克隆到新电脑任意目录。
   - 双击 [`create_desktop_shortcut.bat`](create_desktop_shortcut.bat) 即可在新电脑桌面自动生成启动图标。
   - 双击桌面图标或运行 [`start_tracker.bat`](start_tracker.bat) 即可立即使用！

---

## 📁 项目目录结构

```
tools/antigravity-token-tracker/
├── main.js                     # Electron 桌面客户端主进程（托盘、多窗口、后台生命周期）
├── package.json                # 桌面客户端包配置
├── icon.png                    # 高清桌面应用图标 (PNG)
├── icon.ico                    # 多分辨率 Windows 图标 (ICO)
├── start_desktop.bat           # Electron 桌面客户端一键启动
├── start_app_window.bat        # 独立应用窗口启动（无黑框/极简）
├── start_app.vbs               # 静默无控制台桌面拉起器
├── start_tracker.bat           # 浏览器模式启动脚本
├── create_desktop_shortcut.bat # 桌面快捷方式一键创建
├── create_desktop_shortcut.ps1 # 快捷方式生成 PowerShell 脚本
├── parser.py                   # 原生 SQLite 与 Protobuf 解析与计费引擎
├── server.py                   # 本地 HTTP 服务与 REST / 导出 API
├── index.html                  # 现代化数据大盘 UI
├── app.js                      # 动态图表、计费核算与交互逻辑
├── style.css                   # 高质感暗黑/明亮响应式样式
└── README.md                   # 说明文档
```
