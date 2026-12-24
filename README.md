# 重要事项提醒系统

> 一个纯 Python + tkinter 写的 Windows 桌面提醒工具：重要事项提醒 + 喝水 / 久坐提醒 + 工位微运动（踝泵节律操、提肛训练、眼球追随操）。

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/untilpps666/reminder-app@main/docs/screenshots/01-main.png" width="860" alt="主界面">
</p>

<p align="center">
  <img alt="platform" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078d4?logo=windows">
  <img alt="python" src="https://img.shields.io/badge/python-3.9%2B-3776ab?logo=python&logoColor=white">
  <img alt="tkinter" src="https://img.shields.io/badge/UI-tkinter-2f7cf6">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-2fa76b">
</p>

<p align="center">
  <a href="../../releases/latest"><b>⬇ 下载最新版（免安装单文件 exe）</b></a>
</p>

---

## 这是什么

长时间坐在工位上，很容易同时出现几个问题：**事情忘记做、水忘记喝、眼睛发涩、下肢血液循环变差**。

这个工具把「提醒」和「工位就能做的微运动」放在同一个常驻托盘的小程序里：

- 重要事项到点弹窗提醒，忘了可以贪睡 5 分钟
- 定时提醒喝水、起身活动
- 三个跟着屏幕做的微运动：踝泵节律操、提肛训练、眼球追随操
- 全程键盘鼠标操作，不需要联网、不上传任何数据

## 功能

### 提醒管理

- 一次性 / 每天 / 每周 / 每月 / 间隔重复
- 每条提醒可单独设置「提前 N 分钟」提醒
- 列表按时间倒序排列，待提醒 / 已提醒状态一眼可见
- 弹窗提醒：置顶显示、渐变发光边框、5 分钟贪睡
- 喝水提醒、活动提醒：间隔与生效时间段可配置，只在工作时间内打扰你

### 桌面集成

- 系统托盘常驻，右键菜单直达全部功能
- 开机自启动（写入 HKCU 注册表 Run 项，可在设置里开关）
- 单实例运行，不会重复启动
- 静默启动，**不会出现黑色 CMD 控制台窗口**（`pythonw` / `run.vbs`）
- 退出需输入密码，防止误关（默认 `666`，可在 `ui.py` 中修改）

### 小工具

- ⏱ 倒计时 / 秒表
- 🔍 区域截图（默认热键 `Ctrl+Shift+A`，可在设置中修改）
- 🦶 踝泵节律操：左右脚节拍条下落，踩线时做勾脚 → 绷脚；支持交替 / 同步 / 混合三种节奏轮换、自动变速、整体进度条
- 🧘 提肛训练：竖向蓄力条，3 秒收紧 / 3 秒放松，10 次一组、组间休息 30 秒
- 👀 眼球追随操：全屏铺满，**8 条追随路线**（十字 / 对角 X / 圆圈 / 8 字 / 方形 / 横扫 / 竖扫 / 螺旋）、60 FPS 平滑动画、彗星拖尾光点、深色护眼底色

## 界面截图

### 动态演示

| 眼球追随操（8 字路线 · 60 FPS） | 踝泵节律操（左右脚交替） |
| :---: | :---: |
| <img src="https://cdn.jsdelivr.net/gh/untilpps666/reminder-app@main/docs/screenshots/demo-eye.gif" width="470"> | <img src="https://cdn.jsdelivr.net/gh/untilpps666/reminder-app@main/docs/screenshots/demo-ankle.gif" width="240"> |

### 静态界面

| 踝泵节律操 | 提肛训练 |
| :---: | :---: |
| <img src="https://cdn.jsdelivr.net/gh/untilpps666/reminder-app@main/docs/screenshots/02-ankle.png" width="360"> | <img src="https://cdn.jsdelivr.net/gh/untilpps666/reminder-app@main/docs/screenshots/03-kegel.png" width="330"> |

| 眼球追随操 | 到点提醒弹窗 |
| :---: | :---: |
| <img src="https://cdn.jsdelivr.net/gh/untilpps666/reminder-app@main/docs/screenshots/04-eye.png" width="520"> | <img src="https://cdn.jsdelivr.net/gh/untilpps666/reminder-app@main/docs/screenshots/05-reminder.png" width="300"> |

## 快速开始

### 方式一：直接下载运行（推荐）

1. 打开 [Releases](../../releases) 页面，下载最新版的 `ImportantReminder-v1.0.0.exe`
2. 双击运行，程序会常驻系统托盘（首次运行可能被 Windows Defender 询问，选择允许即可）
3. 右键托盘图标 → 「打开」即可看到主界面

> 免安装、免 Python 环境，单文件 exe。

**首次运行的两个提示：**

- 如果出现「Windows 已保护你的电脑」（SmartScreen），点 **更多信息 → 仍要运行**。exe 没有做代码签名，所以会提示未知发布者。
- 单文件 exe 每次启动会先解压到临时目录，**大约需要 10~15 秒**才出现窗口，属于正常现象。

### 方式二：从源码运行

```bash
git clone https://github.com/untilpps666/reminder-app.git
cd reminder-app
pip install -r requirements.txt
python main.py
```

想**不带黑框**启动，直接双击 `run.vbs`（用 `pythonw.exe` 静默启动）。

要求：Windows 10/11，Python 3.9+（推荐 3.11）。

## 使用提示

| 项目 | 说明 |
| --- | --- |
| 开机自启动 | 「设置」里勾选即可，注册表路径会随运行方式自动更新 |
| 退出程序 | 托盘右键「退出」或主界面「退出」，需输入密码 `666` |
| 截图热键 | 默认 `Ctrl+Shift+A`，支持 `Alt+Print`、`Ctrl+Alt+S` 等组合 |
| 数据文件 | `%APPDATA%\重要事项提醒系统\events.json` 与 `settings.json`，纯本地 JSON |
| 换新版本 | 关掉托盘里的程序，替换 exe 后重新启动即可，数据不会丢 |

## 自行打包

```bat
build.bat
```

产物在 `dist\重要事项提醒系统.exe`（PyInstaller `--onefile --windowed`，图标取自 `assets\icon.ico`）。

图标由 `scripts\make_icon.py` 生成：先用 Pillow 绘制 1024×1024 母版，再等比缩小成 16~256 共 10 个尺寸合成 ICO，所以任务栏、托盘、桌面大图标都清晰。

## 项目结构

```text
├── main.py                  # 入口：单实例锁、线程桥接、组装各模块
├── ui.py                    # 主界面（浅色主题、列表、设置对话框）
├── models.py                # 数据模型与重复规则
├── storage.py               # JSON 持久化（%APPDATA%）
├── scheduler.py             # 提醒调度线程
├── reminder.py              # 到点弹窗
├── tray.py                  # 系统托盘 + 应用图标绘制
├── autostart.py             # 开机自启动（注册表）
├── hotkey.py                # 全局热键（RegisterHotKey）
├── screenshot.py            # 区域截图
├── timer_tool.py            # 倒计时 / 秒表
├── ankle.py                 # 踝泵节律操
├── kegel.py                 # 提肛训练
├── eye.py                   # 眼球追随操
├── assets/icon.ico          # 多尺寸应用图标
├── scripts/make_icon.py     # 图标生成脚本
├── docs/screenshots/        # README 截图
├── run.vbs                  # 无黑框静默启动
└── build.bat                # 一键打包 exe
```

## 实现要点

- **线程模型**：调度线程与 pystray 托盘线程都通过 `root.after(0, ...)` 把操作投递回 tkinter 主线程，避免跨线程操作 Tk 崩溃；退出密码框也统一在主线程弹出。
- **动画帧率**：Windows 默认定时器粒度约 15.6ms，`after(16)` 实际只有 ~40 FPS 且抖动明显。训练窗口在播放时临时 `timeBeginPeriod(1)`，并按目标帧率补偿调度，实测稳定 60 FPS。
- **轨迹平滑**：关键点路线使用缓入缓出插值，圆 / 8 字 / 螺旋用参数方程，光点不会在拐点生硬折返。
- **图标**：`Pillow` 绘制 1024 母版 + LANCZOS 缩放，避免小图放大发糊。

## 已知限制

- 仅支持 Windows（依赖 `msvcrt`、`RegisterHotKey`、注册表、`winsound`）
- 提醒需要程序在后台运行（托盘常驻）；关机后需开机自启动重新拉起
- 打包的 exe 未做代码签名，SmartScreen 可能提示「未知发布者」；部分杀毒软件会对 PyInstaller 单文件 exe 误报，可加入信任白名单
- 单文件 exe 启动需 10~15 秒自解压，若在意启动速度可改用 `--onedir` 打包

## 贡献

欢迎提 Issue 反馈问题、提 PR 补充功能。如果只是想加一个自己的提醒规则或微运动，`models.py` 和 `ankle.py` / `kegel.py` / `eye.py` 都是独立的，照着现有窗口类复制改就行。

## License

[MIT](LICENSE)

---

## English

A lightweight Windows reminder app written in pure Python + tkinter: scheduled reminders, drink-water & stand-up nudges, plus three on-desk micro exercises (ankle pump rhythm, Kegel training, eye-tracking follow). Tray-resident, starts with Windows, no console window, no data leaves your machine. Download the single-file exe from [Releases](../../releases), or `pip install -r requirements.txt && python main.py`.

If this project helps you, a ⭐ star would be appreciated.
