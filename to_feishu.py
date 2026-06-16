#!/usr/bin/env python3
"""把逐字稿原文归档到飞书多维表格（存原文，不加工）。

用法:
    python3 to_feishu.py "/Users/tim/live2feishu-mac/transcripts/某场.逐字稿.txt"
"""

import os
import sys
import time
import json

import requests

from config import (
    FEISHU_APP_ID,
    FEISHU_APP_SECRET,
    FEISHU_BASE_APP_TOKEN,
    FEISHU_TABLE_ID,
    FEISHU_USER_OPEN_ID,
)

TRANSCRIPTS_DIR = "/Users/tim/live2feishu-mac/transcripts"


def die(msg):
    """打印错误并退出。"""
    print(f"❌ {msg}")
    sys.exit(1)


def dump_and_die(step, resp):
    """打印飞书返回的完整 json 再退出。"""
    print(f"❌ {step} 失败，飞书返回：")
    try:
        print(json.dumps(resp.json(), ensure_ascii=False, indent=2))
    except ValueError:
        print(resp.text)
    sys.exit(1)


def main():
    # 取逐字稿路径
    if len(sys.argv) < 2:
        die('未传入逐字稿路径。用法：python3 to_feishu.py "/路径/某场.逐字稿.txt"')
    txt_path = sys.argv[1]
    if not os.path.isfile(txt_path):
        die(f"逐字稿文件不存在：{txt_path}")

    # 1. 读全文，标题去掉 .逐字稿.txt 后缀
    print(f"[1/5] 读取逐字稿：{txt_path}")
    with open(txt_path, "r", encoding="utf-8") as f:
        transcript = f.read()
    base_name = os.path.basename(txt_path)
    if base_name.endswith(".逐字稿.txt"):
        title = base_name[: -len(".逐字稿.txt")]
    else:
        title = os.path.splitext(base_name)[0]
    print(f"      标题：{title}")

    # 2. 生成 docx
    print("[2/5] 生成 Word 文档 ...")
    try:
        from docx import Document
    except ImportError:
        import subprocess
        print("      未检测到 python-docx，正在安装 ...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
        from docx import Document

    doc = Document()
    doc.add_heading(title, level=1)
    for para in transcript.split("\n"):
        doc.add_paragraph(para)
    os.makedirs(TRANSCRIPTS_DIR, exist_ok=True)
    docx_path = os.path.join(TRANSCRIPTS_DIR, f"{title}.docx")
    doc.save(docx_path)
    docx_size = os.path.getsize(docx_path)
    print(f"      已保存：{docx_path}（{docx_size} 字节）")

    # 3. 拿 tenant_access_token
    print("[3/5] 获取 tenant_access_token ...")
    resp = requests.post(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": FEISHU_APP_ID, "app_secret": FEISHU_APP_SECRET},
    )
    data = resp.json()
    if data.get("code") != 0 or not data.get("tenant_access_token"):
        dump_and_die("获取 tenant_access_token", resp)
    token = data["tenant_access_token"]
    print("      已获取 token")

    auth_header = {"Authorization": f"Bearer {token}"}

    # 4. 上传素材拿 file_token
    print("[4/5] 上传 Word 素材 ...")
    with open(docx_path, "rb") as f:
        files = {
            "file_name": (None, f"{title}.docx"),
            "parent_type": (None, "bitable_file"),
            "parent_node": (None, FEISHU_BASE_APP_TOKEN),
            "size": (None, str(docx_size)),
            "file": (f"{title}.docx", f, "application/octet-stream"),
        }
        resp = requests.post(
            "https://open.feishu.cn/open-apis/drive/v1/medias/upload_all",
            headers=auth_header,
            files=files,
        )
    data = resp.json()
    if data.get("code") != 0 or not data.get("data", {}).get("file_token"):
        dump_and_die("上传素材", resp)
    file_token = data["data"]["file_token"]
    print(f"      已上传，file_token={file_token}")

    # 5. 新增记录
    print("[5/5] 写入多维表格记录 ...")
    now_ms = int(time.time() * 1000)
    body = {
        "fields": {
            "全文": transcript,
            "日期": now_ms,
            "Word附件": [{"file_token": file_token}],
        }
    }
    resp = requests.post(
        f"https://open.feishu.cn/open-apis/bitable/v1/apps/{FEISHU_BASE_APP_TOKEN}/tables/{FEISHU_TABLE_ID}/records",
        headers={**auth_header, "Content-Type": "application/json"},
        json=body,
    )
    data = resp.json()
    if data.get("code") != 0:
        dump_and_die("新增记录", resp)

    print("✅ 已归档到飞书")

    # 归档成功后发飞书私聊通知（失败只提示，不影响归档结果）
    notify(title, auth_header)


def notify(title, auth_header):
    """给自己发一条飞书私聊通知。通知失败只提示，不抛错。"""
    print("发送飞书通知 ...")
    try:
        content = json.dumps(
            {"text": f"✅ 新逐字稿已归档到多维表格：{title}"},
            ensure_ascii=False,
        )
        resp = requests.post(
            "https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=open_id",
            headers={**auth_header, "Content-Type": "application/json"},
            json={
                "receive_id": FEISHU_USER_OPEN_ID,
                "msg_type": "text",
                "content": content,
            },
        )
        data = resp.json()
        if data.get("code") != 0:
            print("⚠️ 通知发送失败，飞书返回：")
            print(json.dumps(data, ensure_ascii=False, indent=2))
            return
        print("✅ 已通知")
    except Exception as e:
        print(f"⚠️ 通知发送出错（不影响归档）：{e}")


if __name__ == "__main__":
    main()
