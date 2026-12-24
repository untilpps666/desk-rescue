# 办公族 · 久坐族 · 用眼族 救星

> 久坐 8 小时的自我拯救：每到点提醒你喝水、起身，再带着做 1~5 分钟的**踝泵 / 提肛 / 眼球操**。
> 纯 Python + tkinter，装完就忘，托盘常驻，不联网、不上传任何数据。

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/01-main.png" width="860" alt="主界面">
</p>

<p align="center">
  <img alt="platform" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078d4?logo=windows">
  <img alt="python" src="https://img.shields.io/badge/python-3.9%2B-3776ab?logo=python&logoColor=white">
  <img alt="for" src="https://img.shields.io/badge/for-%E4%B9%85%E5%9D%90%20%C2%B7%20%E7%94%A8%E7%9C%BC%20%C2%B7%20%E5%8A%9E%E5%85%AC%E6%97%8F-2fa76b">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-2fa76b">
  <img alt="release" src="https://img.shields.io/github/v/release/untilpps666/desk-rescue?color=2fa76b">
  <img alt="stars" src="https://img.shields.io/github/stars/untilpps666/desk-rescue?style=flat&color=ffc107">
  <img alt="downloads" src="https://img.shields.io/github/downloads/untilpps666/desk-rescue/total?color=0078d4">
</p>

<p align="center">
  <a href="../../releases/latest"><b>⬇ 下载最新版（免安装单文件 exe）</b></a>
</p>

---

## 久坐，正在悄悄消耗你

一天坐 8 小时，身体会同时出现几种变化：小腿不收缩、静脉回流变慢，眼睛长时间盯着一个距离，盆底和核心一直松着，水也忘了喝。

这些问题都不致命，但很真实——**下午腿脚发胀、脚踝一圈勒痕、眼睛干涩发胀、看完远处要缓一会儿**。

它们也不需要去健身房解决。医学和运动康复里早就有对应的「小动作」，只是没人提醒你、也没人帮你数节拍。

这个程序就是干这个的：

| 你身上的问题 | 常见原因 | 本工具的解法 |
| --- | --- | --- |
| 下午腿脚发胀、脚踝水肿、久坐后站起发麻 | 小腿肌肉不收缩，静脉血回流变慢 | 🦶 **踝泵节律操**（勾脚—绷脚，像泵一样把血推回去） |
| 久坐导致盆底肌、核心长期松弛 | 盆底肌一直不发力 | 🧘 **提肛训练**（收紧—放松，带呼吸节奏） |
| 眼睛干涩发胀、看远要缓一下 | 睫状肌与眼外肌长时间固定在一个距离 | 👀 **眼球追随操**（头不动，只让眼睛追光点） |
| 一坐一下午，忘了喝水、忘了起身 | 注意力被工作占满 | 💧 喝水提醒 + 🚶 起身活动提醒 |

> ⚠️ 以上是常见的久坐健康常识与公开的运动建议，用于日常放松与习惯养成，**不能替代医疗诊断**。有明确疾病（腰椎、眼底、盆底功能障碍等）请先遵医嘱。

## 三个 1~5 分钟就能做完的微运动

都是**坐在工位上、不用换衣服、不用器械**就能做的，跟着屏幕上的节奏做就行。

### 🦶 踝泵节律操

屏幕左右两条轨道，节拍条从上往下落，**落到横线时对应的那只脚做一次「勾脚 → 绷脚」**。

- 节奏三种：左右交替 / 双脚同步 / 三种节奏自动轮换
- 速度可自动变速（60→108→60 BPM 循环）或手动固定
- 时长 1 / 2 / 3 / 4 分钟起步，顶部有整体进度条，练完自动结束
- 坐办公室最隐蔽：桌下动脚，看不出来

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/demo-ankle.gif" width="300" alt="踝泵节律操">
</p>

### 🧘 提肛训练

竖向蓄力条 + 大号倒计时：**收紧 3 秒 → 放松 3 秒**，10 次一组，组间休息 30 秒。

- 三档方案：基础（3 秒）/ 标准（5 秒）/ 耐力（8 秒）
- 屏幕上直接写清「收紧 = 像憋住尿意那样向上提」，不用查资料
- 全程自然呼吸，不憋气

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/03-kegel.png" width="330" alt="提肛训练">
</p>

### 👀 眼球追随操

**铺满整块屏幕**，一个光点在深色护眼底色上缓慢移动，头不动，只用眼睛跟。

- **8 条路线**：十字 / 对角 X / 圆圈 / 8 字 / 方形 / 横扫 / 竖扫 / 螺旋，也可选「混合路线」自动轮换
- 60 FPS 平滑动画 + 彗星拖尾，眼球运动范围覆盖整屏，效果比盯着小窗口好得多
- 速度慢 / 中 / 快，时长 1~10 分钟，两种底色（深色护眼 / 柔和浅色）
- 底部固定提示：头不动，只转动眼睛跟随光点（不适请停止）

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/demo-eye.gif" width="620" alt="眼球追随操">
</p>

## 不让你忘记喝水与起身

- **喝水提醒**：按间隔（如每 45 分钟）提醒，只在设定的工作时段内打扰你，午休和下班后不响
- **起身活动提醒**：每 90 分钟提醒一次站起来走两步
- 提醒弹窗置顶显示、渐变发光边框，**5 分钟贪睡**，忙起来也不至于被硬打断
- 主界面顶部有今日概览：一共几条、待提醒几条、下一次提醒还剩多久

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/shot-water.png" width="420" alt="喝水提醒">
</p>

## 顺手把待办也管了

本来是为了「提醒喝水起身」而写，后来发现它也是个还不错的待办提醒：

- 一次性 / 每天 / 每周 / 每月 / 间隔重复
- 每条可单独设置提前 N 分钟提醒
- 列表按时间倒序，待提醒 / 已提醒状态一眼可见
- 托盘常驻、开机自启动、单实例运行、静默启动无 CMD 黑框
- 退出防误关：默认弹确认框，也可在「设置」里自设退出密码

## 界面截图

| 踝泵节律操 | 提肛训练 |
| :---: | :---: |
| <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/02-ankle.png" width="360"> | <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/03-kegel.png" width="330"> |

| 眼球追随操 | 到点提醒弹窗 |
| :---: | :---: |
| <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/04-eye.png" width="520"> | <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/05-reminder.png" width="300"> |

| 喝水提醒 | 提肛训练（准备开始） |
| :---: | :---: |
| <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/shot-water.png" width="420"> | <img src="https://cdn.jsdelivr.net/gh/untilpps666/desk-rescue@main/docs/screenshots/image.png" width="330"> |

## 快速开始

### 方式一：直接下载运行（推荐）

1. 打开 [Releases](../../releases) 页面，下载最新版的 `ImportantReminder-v1.0.0.exe`
2. 双击运行，程序会常驻系统托盘（首次运行可能被 Windows Defender 询问，选择允许即可）
3. 右键托盘图标 → 「打开」即可看到主界面，再点「🛠 工具」选择要做的微运动

> 免安装、免 Python 环境，单文件 exe。

**首次运行的两个提示：**

- 如果出现「Windows 已保护你的电脑」（SmartScreen），点 **更多信息 → 仍要运行**。exe 没有做代码签名，所以会提示未知发布者。
- 单文件 exe 每次启动会先解压到临时目录，**大约需要 10~15 秒**才出现窗口，属于正常现象。

### 方式二：从源码运行

```bash
git clone https://github.com/untilpps666/desk-rescue.git
cd desk-rescue
pip install -r requirements.txt
python main.py
```

想**不带黑框**启动，直接双击 `run.vbs`（用 `pythonw.exe` 静默启动）。

要求：Windows 10/11，Python 3.9+（推荐 3.11）。开发 / 打包依赖（PyInstaller 等）在 `requirements-dev.txt`：`pip install -r requirements-dev.txt`。

## 使用提示

| 项目 | 说明 |
| --- | --- |
| 建议用法 | 打开「设置」把喝水提醒设成 45 分钟、活动提醒 90 分钟，然后在提醒时顺手做一次踝泵或眼球操 |
| 开机自启动 | 「设置」里勾选即可，注册表路径会随运行方式自动更新 |
| 退出程序 | 托盘右键「退出」或主界面「退出」；默认弹确认框，在「设置」里设了退出密码则需输密码 |
| 截图热键 | 默认 `Ctrl+Shift+A`，支持 `Alt+Print`、`Ctrl+Alt+S` 等组合 |
| 数据文件 | `%APPDATA%\重要事项提醒系统\events.json` 与 `settings.json`，纯本地 JSON，不联网 |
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
├── docs/screenshots/        # README 截图与 GIF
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
- 微运动只是日常放松手段，**不构成康复或医疗方案**

## 贡献

如果这个小工具帮到了你，点个 ⭐ Star 是对作者最大的鼓励，也能让更多久坐的人看到它。

欢迎提 Issue 反馈问题、提 PR 补充功能（见 [CONTRIBUTING.md](CONTRIBUTING.md)）。如果只是想加一个自己的提醒规则或微运动，`models.py` 和 `ankle.py` / `kegel.py` / `eye.py` 都是独立的，照着现有窗口类复制改就行。

## License

[MIT](LICENSE)

---

## English

**A desktop health companion for people who sit too long.** Windows app written in pure Python + tkinter: drink-water & stand-up nudges, plus three 1–5 minute micro exercises you can do at your desk — **ankle pump rhythm** (foot pumps to help lower-leg circulation), **Kegel training** (3s contract / 3s relax, guided), and **eye-tracking follow** (a dot moving along 8 routes on a dark eye-friendly canvas, head still). Tray-resident, starts with Windows, no console window, no data leaves your machine.

Download the single-file exe from [Releases](../../releases), or `pip install -r requirements.txt && python main.py`.

Not a medical device — just a friendly reminder to take care of your legs, eyes and habits. If this project helps you, a ⭐ star would be appreciated.
