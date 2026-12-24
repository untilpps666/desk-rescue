"""生成应用图标 icon.ico（多尺寸）。

运行：python scripts/make_icon.py
产物：assets/icon.ico
"""
import os
import sys

# 让脚本可以找到上层模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tray import ICON_SIZES, TrayIcon  # noqa: E402


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets_dir = os.path.join(base_dir, "assets")
    os.makedirs(assets_dir, exist_ok=True)
    out_path = os.path.join(assets_dir, "icon.ico")

    sizes = list(ICON_SIZES)
    images = {s: TrayIcon.get_icon_image(s) for s in sizes}

    # 以最大尺寸为基准保存，否则 PIL 会跳过所有比基准大的尺寸
    images[max(sizes)].save(
        out_path,
        format="ICO",
        sizes=[(s, s) for s in sizes],
        append_images=[images[s] for s in sizes if s != max(sizes)],
    )
    print(f"图标已生成：{out_path}（{len(sizes)} 个尺寸）")


if __name__ == "__main__":
    main()
