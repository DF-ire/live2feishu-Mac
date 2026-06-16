#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调用 Claude Code 非交互模式，按 加工指令.md 加工一份逐字稿。

用法:
    python3 organize.py "/Users/tim/Movies/某场.逐字稿.txt"
"""

import os
import sys
import subprocess


INSTRUCTION_FILE = os.path.expanduser("~/live2feishu-mac/加工指令.md")


def main():
    if len(sys.argv) < 2:
        print('用法: python3 organize.py "/path/to/xxx.逐字稿.txt"')
        sys.exit(1)

    transcript_path = sys.argv[1]
    if not os.path.isfile(transcript_path):
        print(f"逐字稿文件不存在: {transcript_path}")
        sys.exit(1)

    prompt = (
        f"读取 {INSTRUCTION_FILE}，严格按里面的要求加工这份逐字稿："
        f"{transcript_path}"
    )

    obsidian_vault = "/Users/tim/obsidian/迷思灵感"

    print("调用 Claude Code 加工逐字稿 ...")
    cmd = [
        "claude",
        "-p", prompt,
        "--permission-mode", "acceptEdits",
        "--add-dir", obsidian_vault,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.stdout:
        print(result.stdout)
    if result.returncode != 0:
        print("Claude Code 执行失败：")
        if result.stderr:
            print(result.stderr)
        sys.exit(1)

    print("整理完成")


if __name__ == "__main__":
    main()
