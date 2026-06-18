# live2feishu-mac

录完直播，运行一条命令，自动完成三件事：

1. **转写** — 把视频里的话转成文字逐字稿
2. **整理** — 让 AI 提炼观点、理清逻辑，存进你的 Obsidian 笔记库
3. **归档** — 把原始逐字稿 + Word 文档存进飞书多维表格，同时给你发一条飞书通知

---

## 安装步骤

### 第一步：下载这个项目

```bash
git clone https://github.com/DF-ire/live2feishu-Mac.git ~/live2feishu-mac
cd ~/live2feishu-mac
```

### 第二步：安装基础工具

如果你还没有安装 Homebrew，先装它（Mac 上的软件管家）：

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

然后安装 ffmpeg（用来从视频里提取音频）：

```bash
brew install ffmpeg
```

安装 Python 依赖：

```bash
pip3 install requests tos python-docx
```

安装 Claude Code CLI（用来让 AI 整理逐字稿）：

```bash
npm install -g @anthropic-ai/claude-code
claude login   # 登录你的 Anthropic 账号
```

### 第三步：申请各平台的 API 权限

这个工具需要对接三个平台，每个平台都需要申请一个"通行证"（API 密钥）。

#### 🌋 火山引擎（字节跳动旗下，用来转写）

需要申请两个东西：**ASR 语音识别** 和 **TOS 对象存储**。

1. 注册 [火山引擎](https://console.volcengine.com/)，实名认证
2. 开通「大模型录音文件识别」：进入控制台 → 语音技术 → 录音文件识别，记下 **App ID** 和 **Access Token**
3. 开通「对象存储 TOS」：创建一个 Bucket（地域选 cn-beijing），记下 **Access Key** 和 **Secret Key** 以及 **Bucket 名称**

#### 🪐 飞书（用来归档和接收通知）

1. 进入 [飞书开放平台](https://open.feishu.cn)，点「创建企业自建应用」
2. 在「权限管理」里开通以下三个权限：
   - `bitable:app`（读写多维表格）
   - `drive:drive`（上传附件）
   - `im:message:send_as_bot`（发私信通知）
3. 发布应用，记下 **App ID** 和 **App Secret**
4. 在飞书里新建一个多维表格，记下 URL 里的 **appToken**（`/base/` 后面那串）和 **tableId**（`/table/` 后面那串）
5. 获取你自己的 **open_id**：运行 `python3 get_openid.py`，按提示操作

### 第四步：填写配置文件

```bash
cp config.example.py config.py
```

用任意文本编辑器打开 `config.py`，把上面申请到的各项信息填进去。

同时修改 `config.py` 最后一行，把 Obsidian 仓库路径改成你自己的：

```python
OBSIDIAN_VAULT = "/Users/你的用户名/obsidian/你的仓库名"
```

---

## 使用方法

把直播录制文件（`.mov`）放进 `~/Movies/` 文件夹，然后运行：

```bash
cd ~/live2feishu-mac
python3 run.py
```

它会自动选 `~/Movies/` 里最新的那个视频处理。也可以手动指定文件：

```bash
python3 run.py "/Users/tim/Movies/2024-01-01直播.mov"
```

运行完成后，你会在飞书收到一条通知，Obsidian 里也会多一篇笔记。

---

## 只跑某一步

如果某步出错了，可以单独重跑：

```bash
# 只转写（视频 → 逐字稿.txt）
python3 transcribe.py "/path/to/video.mov"

# 只整理进 Obsidian（需要已有逐字稿）
python3 organize.py "/path/to/xxx.逐字稿.txt"

# 只归档到飞书（需要已有逐字稿）
python3 to_feishu.py "/path/to/xxx.逐字稿.txt"
```

---

## 自定义 AI 整理方式

打开 `加工指令.md`，里面写的是 AI 整理逐字稿时遵循的规则，按你的需求修改。

默认规则：提炼观点和框架，保留有冲击力的原话，口语和脏话原样保留，去掉无关的废话。

---

## 在 Claude Cowork 里使用

如果你用 [Claude Cowork](https://claude.ai)，可以安装配套的 `live2feishu.skill` 文件，之后直接跟 Claude 说「处理直播」就能触发整个流程，不用敲命令。

---

## 常见问题

**Q：转写要多久？**
一小时的直播大约需要 2-5 分钟。

**Q：`ffmpeg: command not found`**
运行 `brew install ffmpeg`。

**Q：飞书写入失败**
检查飞书应用的三个权限是否都已开通，应用是否已发布。

**Q：Obsidian 那步失败了**
确认 Claude Code CLI 已安装并已登录（`claude login`）。

---

## License

MIT
