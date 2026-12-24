# 贡献指南

感谢你愿意帮忙改进这个久坐健康助手！

## 反馈问题 / 提需求

请用 [Issues](../../issues) 提交，模板会引导你写清：

- Bug：Windows 版本、程序版本（或下载日期）、复现步骤、期望与实际表现，最好附截图
- 新功能：你想解决的久坐/用眼问题、使用场景

## 本地运行

```bash
git clone https://github.com/untilpps666/reminder-app.git
cd reminder-app
pip install -r requirements.txt
python main.py
```

开发与打包依赖：`pip install -r requirements-dev.txt`。

## 提交代码

1. Fork 后开一个分支改动，尽量一个 PR 只做一件事
2. 改完跑自测，必须全部通过：

   ```bash
   python -m compileall -q .
   python _selftest.py
   ```

3. 新增微运动或提醒规则时，参考 `ankle.py` / `kegel.py` / `eye.py` 的独立窗口类结构
4. 不要提交个人数据、打包产物（`dist/`、`build/`）和本地配置

## 说明

本项目是日常放松与习惯提醒工具，不构成医疗或康复方案；涉及健康功效的文案请保持克制、注明非医疗用途。
