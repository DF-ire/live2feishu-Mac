#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键全自动入口：
  转写（transcribe.py）-> 加工进 Obsidian（organize.py） + 归档进飞书（to_feishu.py）

用法:
    python3 run.py "/Users/tim/Movies/某场.mov"   # 指定文件
    python3 run.py                                  # 自动选 ~/Movies 下最新的 .mov（排除 test.mov）
"""

import os
import sys
import glob
import subprocess


HERE = os.path.dirname(os.path.abspath(__file__))
TRANSCRIPTS_DIR = os.path.expanduser("~/live2feishu-mac/transcripts")
MOVIES_DIR = os.path.expanduser("~/Movies")


def transcript_path_for(video_path):
    """与 transcribe.py 一致的逐字稿命名规则。"""
    name = os.path.splitext(os.path.basename(video_path))[0]
    return os.path.join(TRANSCRIPTS_DIR, name + ".逐字稿.txt")


def pick_latest_mov():
    """扫描 ~/Movies 下所有 .mov，排除 test.mov，按修改时间返回最新的一个。"""
    candidates = [
        p
        for p in glob.glob(os.path.join(MOVIES_DIR, "*.mov"))
        if os.path.basename(p).lower() != "test.mov"
    ]
    if not candidates:
        return None
    return max(candidates, key=os.path.getmtime)


def run_step(label, script, arg):
    """跑一个子步骤，返回 True/False。"""
    print(f"\n===== [{label}] =====")
    r = subprocess.run([sys.executable, os.path.join(HERE, script), arg])
    return r.returncode == 0


def main():
    # 1. 确定视频文件
    if len(sys.argv) >= 2:
        video_path = sys.argv[1]
        if not os.path.isfile(video_path):
            print(f"文件不存在: {video_path}")
            sys.exit(1)
    else:
        video_path = pick_latest_mov()
        if not video_path:
            print(f"在 {MOVIES_DIR} 下没找到任何 .mov（已排除 test.mov）。")
            sys.exit(1)

    print(f"本次处理：{os.path.basename(video_path)}")
    print(f"完整路径：{video_path}")

    # 2. 转写——失败就停（后面都依赖它）
    if not run_step("转写", "transcribe.py", video_path):
        print("\n❌ 转写失败，已中止（后续步骤依赖逐字稿）。")
        sys.exit(1)

    # 3. 拼逐字稿路径
    txt_path = transcript_path_for(video_path)
    if not os.path.isfile(txt_path):
        print(f"\n❌ 转写步骤结束，但未找到预期的逐字稿文件: {txt_path}")
        sys.exit(1)
    print(f"\n逐字稿已生成：{txt_path}")

    # 4 & 5. 加工 与 归档——相互独立，一个失败不影响另一个
    organize_ok = run_step("加工", "organize.py", txt_path)
    if organize_ok:
        print("✅ 加工成功（已写入 Obsidian）")
    else:
        print("❌ 加工失败")

    feishu_ok = run_step("归档", "to_feishu.py", txt_path)
    if feishu_ok:
        print("✅ 归档成功（已写入飞书）")
    else:
        print("❌ 归档失败")

    # 6. 汇总
    print("\n===== 汇总 =====")
    print(f"  转写：✅ 成功")
    print(f"  加工（Obsidian）：{'✅ 成功' if organize_ok else '❌ 失败'}")
    print(f"  归档（飞书）：{'✅ 成功' if feishu_ok else '❌ 失败'}")

    if organize_ok and feishu_ok:
        print("\n全部完成 ✅")
        sys.exit(0)
    else:
        print("\n⚠️ 部分步骤失败，请看上方汇总。")
        sys.exit(1)


if __name__ == "__main__":
    main()
