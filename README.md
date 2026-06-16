# live2feishu-mac

把本地直播录制文件（`.mov`）一键走完**转写 → Obsidian 整理 → 飞书归档**全流程。

```
视频 (.mov)
  └→ transcribe.py   →  逐字稿 .txt     （火山引擎大模型 ASR）
       ├→ organize.py  →  Obsidian .md   （Claude Code 按加工指令提炼）
       └→ to_feishu.py →  飞书多维表格   （原文 + Word 附件 + 私信通知）
```

## 环境要求

- macOS（路径写死 `~/Movies`、`~/live2feishu-mac`）
- Python 3.9+
- [ffmpeg](https://ffmpeg.org/)（`brew install ffmpeg`）
- [Claude Code CLI](https://docs.anthropic.com/claude-code)（`npm install -g @anthropic-ai/claude-code`，用于 `organize.py`）

```bash
pip install requests tos python-docx
```

## 配置

```bash
cp config.example.py config.py
# 编辑 config.py，填入你的凭证（见下方说明）
```

需要申请的服务：

| 服务 | 用途 | 申请地址 |
|------|------|----------|
| 火山引擎 ASR（大模型录音文件识别） | 转写 | [console.volcengine.com](https://console.volcengine.com/speech/service/8) |
| 火山引擎 TOS | 存储临时音频 | [console.volcengine.com](https://console.volcengine.com/tos) |
| 飞书开放平台自建应用 | 写多维表格 + 发通知 | [open.feishu.cn](https://open.feishu.cn) |

飞书应用需要的权限：
- `bitable:app` （多维表格读写）
- `drive:drive` （素材上传）
- `im:message:send_as_bot` （发私信通知）

获取 `FEISHU_USER_OPEN_ID`：把 `get_openid.py` 里的 code 换成飞书授权码，或在开放平台"用户管理"里查。

## 使用

```bash
# 自动选 ~/Movies 下最新的 .mov
python3 run.py

# 指定文件
python3 run.py "/path/to/直播录制.mov"
```

## 单步运行

```bash
python3 transcribe.py "/path/to/video.mov"          # 仅转写
python3 organize.py   "/path/to/xxx.逐字稿.txt"     # 仅整理进 Obsidian
python3 to_feishu.py  "/path/to/xxx.逐字稿.txt"     # 仅归档到飞书
```

## 加工指令

`加工指令.md` 控制 Claude Code 如何整理逐字稿。默认行为：提炼观点和框架、保留有冲击力的原话、脏话原样留着。按需修改。

## Cowork Skill

`live2feishu.skill` 是配套的 [Claude Cowork](https://claude.ai) skill 文件，安装后可以在 Cowork 里直接说「处理直播」触发完整流程。

## License

MIT
