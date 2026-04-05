# OpenAvatar SSH 联调包

这套目录是给“另一台电脑直接接 AutoDL 镜像做 SSH 联调”准备的最小入口层。

目标：

1. 不让对方直接碰 `ops/local` 里的内部脚本。
2. 对方只需要知道两样东西：
   - SSH 命令，例如：`ssh -p 49247 root@connect.westd.seetacloud.com`
   - SSH 密码
3. 通过一组 `bat` 入口完成：
   - 启动本地前端 + SSH 隧道 + AutoDL 远端服务
   - 查看状态
   - 停止本地联调
   - 停止远端服务
   - 切换指定数字人 RTC
   - 查看远端日志

## 适用前提

这套联调包默认你是“复制整个项目目录到另一台电脑后使用”，不是只复制这个包本身。

因为启动联调仍然依赖这些目录：

1. `ops/`
2. `ChatAvatar/src/handlers/client/rtc_client/frontend/`
3. `OpenAvatarChat/`

如果你只复制 `OpenAvatar_Debug_Bundle/`，是不够的。

## 另一台电脑需要满足

建议至少具备：

1. Windows 10/11
2. PowerShell 7
3. OpenSSH Client
4. Node.js

如果前端目录下已经带了 `node_modules`，可以直接启动。

如果没有 `node_modules`，先运行：

`07_install_frontend_deps.bat`

## 推荐使用顺序

### 第一次使用

双击：

`00_setup_and_start.bat`

它会提示你输入：

1. SSH 命令
   - 例如：`ssh -p 49247 root@connect.westd.seetacloud.com`
2. SSH 密码

然后会把配置写到：

`bundle-config.local.json`

并直接执行：

1. 同步远端 `ops/remote`
2. 重启远端 `8000 / 9000 / 8282 / 3478`
3. 拉起本地 SSH 隧道
4. 拉起本地前端 `5173`

### 后续启动

直接双击：

`01_start_debug.bat`

### 查看状态

双击：

`02_status.bat`

### 停止本地联调

双击：

`03_stop_local_debug.bat`

### 停止远端服务

双击：

`04_stop_remote_services.bat`

### 切换某个数字人到 RTC

双击：

`05_prepare_avatar_rtc.bat`

然后输入数字人 `avatar_id`。

### 查看远端日志

双击：

`06_tail_remote_logs.bat`

## 默认约定

这套联调包默认使用：

1. 远端目录：`/root/autodl-tmp/chat`
2. 默认测试数字人：`95c49c62-cfd9-4dd7-a4e6-a23a52a508ba`

如果你的镜像改了远端目录，可以手动编辑：

`bundle-config.local.json`

里的 `remote_chat_root`。

## 常用联调入口

成功启动后，常用地址：

1. 列表页：`http://127.0.0.1:5173/#/avatars`
2. 管理后端：`http://127.0.0.1:18000/health`
3. RAG：`http://127.0.0.1:19000/api/v1/health/ready`
4. RTC：`http://127.0.0.1:8282/openavatarchat/initconfig`

## 文件说明

1. `00_setup_and_start.bat`
   - 首次配置并启动联调
2. `01_start_debug.bat`
   - 使用已保存配置启动联调
3. `02_status.bat`
   - 查看本地和远端状态
4. `03_stop_local_debug.bat`
   - 关闭本地前端和 SSH 隧道
5. `04_stop_remote_services.bat`
   - 停止远端服务
6. `05_prepare_avatar_rtc.bat`
   - 切换指定数字人 RTC
7. `06_tail_remote_logs.bat`
   - 拉取远端日志
8. `07_install_frontend_deps.bat`
   - 安装前端依赖，仅在缺少 `node_modules` 时使用
9. `scripts/DebugBundle.ps1`
   - 联调包内部统一调度脚本

## 给对方的最短说明

把整个项目目录拷到另一台电脑后：

1. 双击 `OpenAvatar_Debug_Bundle\00_setup_and_start.bat`
2. 输入 SSH 命令：`ssh -p 49247 root@connect.westd.seetacloud.com`
3. 输入 SSH 密码
4. 等待启动完成
5. 打开 `http://127.0.0.1:5173/#/avatars`
