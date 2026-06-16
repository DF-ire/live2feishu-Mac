#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地视频/音频 -> 逐字稿 .txt

用法:
    python3 transcribe.py "/path/to/file.mov"

流程:
    1. ffmpeg 转 16kHz 单声道 mp3
    2. 上传到火山 TOS 私有桶
    3. 生成 7200 秒预签名 GET URL
    4. 调火山大模型录音文件识别 API（提交 + 轮询查询）
    5. 解析结果写逐字稿，清理中间文件

凭证全部来自同目录 config.py，绝不在本文件出现具体值。
"""

import os
import sys
import time
import uuid
import subprocess

import requests
import tos

import config


SUBMIT_URL = "https://openspeech.bytedance.com/api/v3/auc/bigmodel/idle/submit"
QUERY_URL = "https://openspeech.bytedance.com/api/v3/auc/bigmodel/idle/query"
RESOURCE_ID = "volc.bigasr.auc_idle"


def step1_extract_audio(src_path):
    """用 ffmpeg 转成 16kHz 单声道 mp3，返回中间文件路径。"""
    print("[1/5] 提取音频 (ffmpeg -> 16kHz 单声道 mp3) ...")
    base, _ = os.path.splitext(src_path)
    audio_path = base + ".asr.mp3"
    cmd = [
        "ffmpeg", "-y",
        "-i", src_path,
        "-vn", "-ac", "1", "-ar", "16000", "-b:a", "64k",
        audio_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("ffmpeg 转码失败：")
        print(result.stderr)
        sys.exit(1)
    print(f"      -> {audio_path}")
    return audio_path


def step2_upload_tos(audio_path):
    """上传到 TOS 私有桶，返回 (client, object_key)。"""
    print("[2/5] 上传到火山 TOS ...")
    client = tos.TosClientV2(
        config.TOS_ACCESS_KEY,
        config.TOS_SECRET_KEY,
        config.TOS_ENDPOINT,
        config.TOS_REGION,
    )
    timestamp = int(time.time())
    filename = os.path.basename(audio_path)
    object_key = f"asr/{timestamp}-{filename}"
    client.put_object_from_file(config.TOS_BUCKET, object_key, audio_path)
    print(f"      -> object key: {object_key}")
    return client, object_key


def step3_presigned_url(client, object_key):
    """生成 7200 秒有效的预签名 GET URL。"""
    print("[3/5] 生成预签名 URL (有效期 7200 秒) ...")
    out = client.pre_signed_url(
        tos.HttpMethodType.Http_Method_Get,
        config.TOS_BUCKET,
        object_key,
        expires=7200,
    )
    print("      -> 预签名 URL 已生成")
    return out.signed_url


def _common_headers(request_id):
    return {
        "X-Api-App-Key": config.VOLC_APP_ID,
        "X-Api-Access-Key": config.VOLC_ACCESS_TOKEN,
        "X-Api-Resource-Id": RESOURCE_ID,
        "X-Api-Request-Id": request_id,
    }


def step4_recognize(audio_url):
    """提交识别任务并轮询，返回识别结果 result 段 (dict)。"""
    print("[4/5] 调用火山大模型录音文件识别 ...")
    request_id = str(uuid.uuid4())

    submit_headers = _common_headers(request_id)
    submit_headers["X-Api-Sequence"] = "-1"

    submit_body = {
        "user": {"uid": "live2feishu"},
        "audio": {
            "url": audio_url,
            "format": "mp3",
            "codec": "raw",
        },
        "request": {
            "model_name": "bigmodel",
            "enable_itn": True,
            "enable_punc": True,
            "enable_ddc": True,
            "show_utterances": True,
            "enable_speaker_info": True,
        },
    }

    submit_resp = requests.post(SUBMIT_URL, json=submit_body, headers=submit_headers)
    submit_status = submit_resp.headers.get("X-Api-Status-Code")
    if submit_status != "20000000":
        print(f"      提交失败，状态码: {submit_status}")
        print(f"      message: {submit_resp.headers.get('X-Api-Message')}")
        print(f"      响应头: {dict(submit_resp.headers)}")
        sys.exit(1)
    print("      任务已提交，等待识别结果 ...")

    logid = submit_resp.headers.get("X-Tt-Logid", "")

    query_headers = _common_headers(request_id)
    query_headers["X-Tt-Logid"] = logid

    query_body = {}
    waited = 0
    while True:
        query_resp = requests.post(QUERY_URL, json=query_body, headers=query_headers)
        status = query_resp.headers.get("X-Api-Status-Code")

        if status == "20000000":
            print(f"      识别完成（共等待 {waited} 秒）")
            data = query_resp.json()
            return data.get("result", {})
        elif status in ("20000001", "20000002"):
            time.sleep(5)
            waited += 5
            if waited % 60 == 0:
                print(f"      处理中 ... 已等待 {waited} 秒")
        elif status == "20000003":
            print("      检测到静音，无可识别语音内容，退出。")
            sys.exit(0)
        else:
            print(f"      识别失败，状态码: {status}")
            print(f"      message: {query_resp.headers.get('X-Api-Message')}")
            print(f"      响应头: {dict(query_resp.headers)}")
            sys.exit(1)


def step5_write_transcript(src_path, result):
    """解析结果写逐字稿，返回输出文件路径。"""
    print("[5/5] 写逐字稿 ...")
    out_dir = os.path.expanduser("~/live2feishu-mac/transcripts")
    os.makedirs(out_dir, exist_ok=True)
    name = os.path.splitext(os.path.basename(src_path))[0]
    out_path = os.path.join(out_dir, name + ".逐字稿.txt")

    utterances = result.get("utterances") or []
    lines = []
    if utterances:
        for utt in utterances:
            speaker = (utt.get("additions") or {}).get("speaker", "")
            text = utt.get("text", "")
            lines.append(f"[说话人{speaker}] {text}")
        content = "\n".join(lines)
    else:
        content = result.get("text", "")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"      -> {out_path}")
    return out_path


def main():
    if len(sys.argv) < 2:
        print('用法: python3 transcribe.py "/path/to/file.mov"')
        sys.exit(1)

    src_path = sys.argv[1]
    if not os.path.isfile(src_path):
        print(f"文件不存在: {src_path}")
        sys.exit(1)

    audio_path = step1_extract_audio(src_path)
    try:
        client, object_key = step2_upload_tos(audio_path)
        audio_url = step3_presigned_url(client, object_key)
        result = step4_recognize(audio_url)
        step5_write_transcript(src_path, result)
    finally:
        if os.path.exists(audio_path):
            os.remove(audio_path)
            print(f"      已清理中间文件: {os.path.basename(audio_path)}")

    print("完成 ✅")


if __name__ == "__main__":
    main()
