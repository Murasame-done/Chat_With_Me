# Chat_With_Me

`Chat_With_Me` 是一个面向数字人的多模块项目，基于当前这套 `OpenAvatarChat + LAM + Digital Human RAG + 管理前端` 的实际工作成果整理而成。

这个仓库保留了当前项目中真正有价值的源码、运维脚本和设计文档，去掉了本地快照、运行日志、模型权重、临时环境、`node_modules`、历史压缩包和明文密码。

## 核心能力

- 数字人管理后台
  - 数字人列表、创建/编辑、详情、实时对话入口
- 自定义数字人形象
  - 支持上传图片后走 LAM 资产生成链路
  - 支持资产状态管理、初始化状态标记、资产列表选择
- 实时对话链路
  - RTC 预切换
  - LAM 形象加载
  - ASR / VAD / 内容状态展示
- Digital Human RAG
  - 知识库绑定
  - 文本调试
  - 运行会话管理
- 运维与联调
  - 本地 SSH 隧道
  - AutoDL 远端服务重启
  - RTC 切换
  - 远端日志查看

## 仓库结构

```text
.
├─ ChatAvatar/
│  └─ 当前管理前端与一部分运行时代码
├─ OpenAvatarChat/
│  └─ 后端、RTC、LAM 接入、Digital Human RAG 主代码
├─ OpenAvatar_Debug_Bundle/
│  └─ 给另一台电脑直接做 SSH 联调的一键入口
├─ ops/
│  └─ 本地联调与 AutoDL 远端运维脚本
└─ docs/
   └─ 设计文档、方案文档、逻辑笔记
```

## 说明

这个仓库是源码发布版，不包含以下内容：

- 模型权重
- 运行日志
- 本地快照和回滚目录
- Python 虚拟环境
- `node_modules`
- 大体积测试资产和临时导出物
- 明文 SSH 密码

如果你要完整跑通数字人实时对话，仍然需要自行准备：

- Python / Conda 环境
- Node.js / pnpm
- Redis
- TURN
- LAM 相关依赖和权重
- OpenAvatarChat 运行需要的模型文件

## 本地开发

### 1. 前端

管理前端在：

```text
ChatAvatar/src/handlers/client/rtc_client/frontend
```

启动方式：

```bash
cd ChatAvatar/src/handlers/client/rtc_client/frontend
pnpm install
pnpm dev
```

### 2. 管理后端

```bash
cd OpenAvatarChat
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### 3. Digital Human RAG

```bash
cd OpenAvatarChat/Digital_human_RAG
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 9000
```

### 4. RTC

```bash
cd OpenAvatarChat
python src/demo.py --config config/chat_with_lam.yaml
```

## AutoDL 联调

项目已经保留了这一套稳定入口：

```powershell
pwsh -File .\ops\local\sync-remote-ops.ps1 -SshPassword 'your-password'
pwsh -File .\ops\local\restart-remote.ps1 -SshPassword 'your-password'
pwsh -File .\ops\local\start-local-debug.ps1 -SshPassword 'your-password'
```

也可以先设置环境变量，再直接双击根目录的一键启动脚本：

```powershell
$env:OPENAVATAR_SSH_PASSWORD='your-password'
```

然后运行：

```text
start_openavatar_all.bat
```

## 给别的电脑的一键联调包

如果是另一台电脑来接 AutoDL 镜像做联调，优先使用：

```text
OpenAvatar_Debug_Bundle/
```

推荐顺序：

1. 双击 `OpenAvatar_Debug_Bundle/00_setup_and_start.bat`
2. 输入 SSH 命令，例如：
   `ssh -p 49247 root@connect.westd.seetacloud.com`
3. 输入 SSH 密码
4. 等待它自动完成：
   - 同步远端脚本
   - 重启远端服务
   - 启动本地 SSH 隧道
   - 启动前端 `5173`

后续常用入口：

1. `OpenAvatar_Debug_Bundle/01_start_debug.bat`
2. `OpenAvatar_Debug_Bundle/02_status.bat`
3. `OpenAvatar_Debug_Bundle/03_stop_local_debug.bat`
4. `OpenAvatar_Debug_Bundle/04_stop_remote_services.bat`
5. `OpenAvatar_Debug_Bundle/05_prepare_avatar_rtc.bat`
6. `OpenAvatar_Debug_Bundle/06_tail_remote_logs.bat`

联调包详细说明见：

```text
OpenAvatar_Debug_Bundle/README.md
```

## 远端常用命令

```bash
bash /root/autodl-tmp/chat/ops/remote/status.sh
bash /root/autodl-tmp/chat/ops/remote/restart-services.sh
bash /root/autodl-tmp/chat/ops/remote/stop-services.sh
bash /root/autodl-tmp/chat/ops/remote/start-rtc.sh /root/autodl-tmp/chat/OpenAvatarChat/config/chat_with_lam.yaml
bash /root/autodl-tmp/chat/ops/remote/tail-logs.sh 80
```

## 设计与方案文档

- `docs/design/前端设计文档-柔性科技版.md`
- `docs/project/Avatar项目详细方案-初稿.md`
- `docs/notes/逻辑梳理.md`

## 当前发布策略

这次推送以“源码可读、结构可用、运维可复现”为目标，不以“完整二进制可直接运行”作为目标。

也就是说：

- 代码、文档、运维脚本是完整保留的
- 大模型权重、LAM 运行依赖和大体积资源不进入仓库

如果后续要把这个仓库继续做成真正可公开协作的版本，建议再补：

- `.env.example`
- Docker / Compose 的最小可运行版本
- 模型下载脚本
- 更细的部署文档
