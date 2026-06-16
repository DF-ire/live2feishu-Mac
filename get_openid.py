#!/usr/bin/env python3
"""一次性脚本：通过手机号查飞书 open_id。

用法:
    python3 get_openid.py "手机号"
"""

import sys
import json

import requests

from config import FEISHU_APP_ID, FEISHU_APP_SECRET


def dump_and_die(step, resp):
    """打印飞书返回的完整 json 再退出。"""
    print(f"❌ {step} 失败，飞书返回：")
    try:
        print(json.dumps(resp.json(), ensure_ascii=False, indent=2))
    except ValueError:
        print(resp.text)
    sys.exit(1)


def main():
    if len(sys.argv) < 2:
        print('未传入手机号。用法：python3 get_openid.py "手机号"')
        sys.exit(1)
    mobile = sys.argv[1]

    # 1. 拿 tenant_access_token
    print("[1/2] 获取 tenant_access_token ...")
    resp = requests.post(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": FEISHU_APP_ID, "app_secret": FEISHU_APP_SECRET},
    )
    data = resp.json()
    if data.get("code") != 0 or not data.get("tenant_access_token"):
        dump_and_die("获取 tenant_access_token", resp)
    token = data["tenant_access_token"]
    print("      已获取 token")

    # 2. 用手机号查 open_id
    print(f"[2/2] 用手机号查 open_id：{mobile}")
    resp = requests.post(
        "https://open.feishu.cn/open-apis/contact/v3/users/batch_get_id?user_id_type=open_id",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={"mobiles": [mobile]},
    )
    data = resp.json()
    if data.get("code") != 0:
        dump_and_die("查 open_id", resp)

    # 3. 打印完整返回
    print("\n=== 飞书完整返回 ===")
    print(json.dumps(data, ensure_ascii=False, indent=2))

    # 单独高亮 open_id
    user_list = data.get("data", {}).get("user_list", [])
    print("\n=== open_id（抄这里）===")
    if not user_list:
        print("⚠️ 返回里没有 user_list，可能手机号未注册或应用无通讯录权限。")
    for u in user_list:
        open_id = u.get("user_id") or u.get("open_id")
        if open_id:
            print(f"  手机号 {u.get('mobile', mobile)}  ->  open_id = {open_id}")
        else:
            print(f"  手机号 {u.get('mobile', mobile)}  ->  未查到 open_id（该号码可能不在通讯录）")


if __name__ == "__main__":
    main()
