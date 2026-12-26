# DSH-MaiBot

用原来的 QQ 官方机器人账号运行 [MaiBot v1.5.0](https://github.com/Mai-with-u/MaiBot/releases/tag/v1.5.0)，在 DS 娘和麦麦之间切换。这个仓库维护人设、指令和 Windows 部署脚本。MaiBot 由官方仓库独立安装。

**当前为主人私聊试用版。** 首次配置默认关闭 QQ，启用后仅放行旧实例绑定的主人 OpenID。群聊及其他私聊均被拦截。旧聊天记录、积分和记忆不会导入。

## 人设指令

| 指令 | 效果 |
| --- | --- |
| `/人设列表` | 列出可用人设 |
| `/当前人设` | 查看正在使用的人设 |
| `/切换人设 麦麦` | 切换到初始化时保存的官方默认人格 |
| `/切换人设 DS娘` | 切换到 [DS 娘](personas/deepseek.json) |
| `/随机人设` | 从其他人设中随机选取一个 |

切换影响同一实例的全部会话，保留已有记忆，冷却 30 秒。切换不会改变 QQ 资料卡、头像和账号。查询使用普通指令，切换由 MaiBot 的 operator 权限管理。以后开放朋友使用时，在 WebUI 命令管理中仅授予指定成员 `io.github.dsh.persona.change` 权限。

## 从旧实例首次部署

本流程适用于旧 DSH 版 AstrBot、官方 DeepSeek 服务和 Windows。先看上游的 [使用须知](https://github.com/Mai-with-u/MaiBot/blob/v1.5.0/EULA.md) 和 [隐私说明](https://github.com/Mai-with-u/MaiBot/blob/v1.5.0/PRIVACY.md)。以下命令在本仓库根目录的 PowerShell 运行。已有运行目录请直接使用下方启停命令。

```powershell
git clone --depth 1 --branch v1.5.0 https://github.com/Mai-with-u/MaiBot.git D:\MaiBot\MaiBot
uv venv --python 3.12 D:\MaiBot\env
uv pip install --python D:\MaiBot\env\Scripts\python.exe -r D:\MaiBot\MaiBot\requirements.txt maibot==1.5.0
New-Item -ItemType Directory D:\MaiBot\instance
$sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
icacls D:\MaiBot\instance /inheritance:r /grant:r "*${sid}:(OI)(CI)F" "*S-1-5-18:(OI)(CI)F"
D:\MaiBot\env\Scripts\maibot.exe init -d D:\MaiBot\instance
D:\MaiBot\env\Scripts\python.exe scripts\prepare.py D:\MaiBot\instance D:\dsbot
D:\MaiBot\env\Scripts\python.exe -m unittest discover -s tests
```

脚本读取旧实例中的官方账号、主人绑定和 DeepSeek 凭据，在本机的受限目录里写入配置。请勿提交实例、日志、登录链接或密钥。聊天调用会把相应上下文发送给配置的模型服务。默认对话模型标识为 `deepseek-flash`。未配置独立的视觉和嵌入服务时，图片理解和向量检索不可用。费用由服务商计量，脚本不设月度硬上限。

确认旧实例已停止，再运行以下命令。实例运行时不要重复初始化或覆盖配置。

```powershell
D:\MaiBot\env\Scripts\python.exe scripts\enable-private.py D:\MaiBot\instance
.\scripts\start.ps1
.\scripts\install-startup.ps1
```

## 日常管理

- 本机管理地址为 [WebUI](http://127.0.0.1:8001/bots)。用 `D:\MaiBot\env\Scripts\maibot.exe host open-webui -d D:\MaiBot\instance` 获取一次性登录入口。
- 用 `.\scripts\stop.ps1` 关闭宿主，手动启动用 `.\scripts\start.ps1`。登录自启使用独立复制到运行目录的脚本。修改启动脚本后需重跑安装自启命令。
- 回退时先停宿主，在 Windows 的 `shell:startup` 中移除 DSH-MaiBot 快捷方式，确认新实例已退出，再启动旧实例。不要同时运行同一 QQ 账号的两个连接。
- 试用脚本会在启动前验证主人私聊规则。开放群聊前须另行更新策略和启动检查、验证群主授权及跨会话隔离。参见 [官方 QQ 适配器文档](https://docs.maibot.chat/manual/adapters/qq-official)。

## 版本与来源

`dev` 用于迁移验证，真实验收通过后再合并到 `main`。旧版保留在 [legacy/astrbot](https://github.com/114514071107/DSH-MaiBot/tree/legacy/astrbot)。[原人设](personas/ds.md) 来自 [Mentha-Azure/deepseek-chan-qqbot](https://github.com/Mentha-Azure/deepseek-chan-qqbot)，本版重新整理为 MaiBot 人设。原始声明和修改记录见 [legacy](legacy/)。本仓库沿用 AGPL-3.0，独立安装的 MaiBot 遵循其上游许可。
