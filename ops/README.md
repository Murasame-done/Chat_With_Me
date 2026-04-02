# OpenAvatar Ops

这套目录是当前项目的统一运维入口，用来替代分散在 `_server_sync`、`._server_sync` 和远端 `/root/autodl-tmp/chat` 根目录里的零散脚本。

## 目录说明

- `ops/local`
  - Windows 本地联调入口
  - 负责 SSH 隧道、前端启动、远端脚本同步、远端服务重启和 RTC 切换
- `ops/remote`
  - AutoDL 远端统一入口
  - 当前以包装现有稳定脚本为主，减少对线上可用逻辑的扰动
- `ops/runtime`
  - 本地运行时日志目录

## 推荐流程

在 `E:\ALtool\project_chuang\chuang2` 下执行：

```powershell
pwsh -File .\ops\local\sync-remote-ops.ps1 -SshPassword '你的密码'
pwsh -File .\ops\local\restart-remote.ps1 -SshPassword '你的密码'
pwsh -File .\ops\local\start-local-debug.ps1 -SshPassword '你的密码'
pwsh -File .\ops\local\prepare-avatar-rtc.ps1 -AvatarId '95c49c62-cfd9-4dd7-a4e6-a23a52a508ba'
```

也可以一次完成同步、远端重启和本地联调入口拉起：

```powershell
pwsh -File .\ops\local\start-local-debug.ps1 -SshPassword '你的密码' -SyncRemoteOps -RestartRemote
```

如果你希望在 Windows 本地直接双击一键启动，也可以使用仓库根目录下的：

```bat
start_openavatar_all.bat
```

它会默认执行：

```powershell
pwsh -File .\ops\local\start-local-debug.ps1 -SshPassword '当前配置密码' -SyncRemoteOps -RestartRemote
```

也就是在 AutoDL 已开机的前提下，同时完成：

1. 同步远端 `ops/remote`
2. 重启远端 `8000 / 9000 / 8282 / 3478`
3. 启动本地 SSH 隧道
4. 启动本地前端 `5173`

联调过程中常用：

```powershell
pwsh -File .\ops\local\status.ps1 -SshPassword '你的密码'
pwsh -File .\ops\local\tail-remote-logs.ps1 -SshPassword '你的密码' -Lines 80
pwsh -File .\ops\local\start-rtc.ps1 -SshPassword '你的密码' -AvatarId '95c49c62-cfd9-4dd7-a4e6-a23a52a508ba'
pwsh -File .\ops\local\organize-remote.ps1 -SshPassword '你的密码'
```

结束联调：

```powershell
pwsh -File .\ops\local\stop-local-debug.ps1
pwsh -File .\ops\local\stop-remote.ps1 -SshPassword '你的密码'
```

## 本地脚本

- `ops/local/sync-remote-ops.ps1`
  - 同步 `ops/remote` 到 AutoDL
  - 同时覆盖远端根目录兼容脚本
- `ops/local/start-local-debug.ps1`
  - 启动本地 SSH 隧道和前端 `5173`
- `ops/local/stop-local-debug.ps1`
  - 关闭本地隧道和前端进程
- `ops/local/restart-remote.ps1`
  - 重启远端 `8000 / 9000 / 8282 / 3478`
- `ops/local/stop-remote.ps1`
  - 停止远端数字人相关服务
- `ops/local/start-rtc.ps1`
  - 远端直接切换 RTC 配置并重启 `8282`
- `ops/local/prepare-avatar-rtc.ps1`
  - 通过管理接口执行数字人 `rtc/prepare`
- `ops/local/status.ps1`
  - 查看本地端口、本地入口和远端服务状态
- `ops/local/tail-remote-logs.ps1`
  - 查看远端 `backend/rag/rtc/turn` 日志
- `ops/local/organize-remote.ps1`
  - 整理远端根目录中的历史诊断脚本、旧 tar 包和旧日志
  - 只做非破坏式移动，不触碰当前主工程与运行入口

## 远端常用命令

登录远端后执行：

```bash
bash /root/autodl-tmp/chat/ops/remote/status.sh
bash /root/autodl-tmp/chat/ops/remote/restart-services.sh
bash /root/autodl-tmp/chat/ops/remote/stop-services.sh
bash /root/autodl-tmp/chat/ops/remote/start-rtc.sh /root/autodl-tmp/chat/OpenAvatarChat/config/chat_with_lam.yaml
bash /root/autodl-tmp/chat/ops/remote/tail-logs.sh 80
bash /root/autodl-tmp/chat/ops/remote/setup-lam-export.sh
bash /root/autodl-tmp/chat/ops/remote/organize-root.sh
```

## 兼容入口

- 本地旧入口 `_server_sync/start_chatavatar_local_debug.ps1` 已改为转发到 `ops/local/start-local-debug.ps1`
- 远端根目录旧脚本保留，但现在都改为薄包装，统一转发到 `ops/remote`

## 默认约定

- SSH 主机：`connect.westd.seetacloud.com`
- SSH 端口：`49247`
- 远端根目录：`/root/autodl-tmp/chat`
- 默认测试数字人：`95c49c62-cfd9-4dd7-a4e6-a23a52a508ba`

## 密码管理

本地脚本优先读取：

1. 传入参数 `-SshPassword`
2. 环境变量 `OPENAVATAR_SSH_PASSWORD`
3. 环境变量 `CHATAVATAR_SSH_PASSWORD`
