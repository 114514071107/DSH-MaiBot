# 2026-10-29 启动器监听识别修复

用户报告双击现有入口后，PowerShell 7.6.9 能创建 Bot/Console，但两者均在30秒后启动超时并被关闭。本轮仅修复启动器，不修改聊天功能、身份/记忆规则、积分、凭据、访问控制、ACL或依赖。

## 原因与修改

开发基线 `dev / 629a365`。运行入口四文件与源码一致，运行功能已是 `20261029-conversations-1`。失败日志显示：Bot在05:31:20监听6185，Console在05:31:42监听7850；Bot心跳还曾报告QQ ready1/1。用户看到的超时来自启动器，应用并非始终未监听。

`scripts/launcher-process.cs` 原先读取 `TCP_TABLE_OWNER_PID_ALL=5`，再只接受 `state==2`。用本机真实IPv4/IPv6监听套接字直接调用Windows API复现：返回成功、端口/PID正确，但监听行state为0，因此旧实现返回空PID集合，连带就绪判断失败。此处只记录实际返回值，不猜测系统、驱动或第三方软件为何这样返回。

改为查询 `TCP_TABLE_OWNER_PID_LISTENER=3`，由Windows API筛选监听者，再按实际端口提取PID。没有在ALL表中简单放行state0；普通连接、仅绑定未监听的端口仍被拒绝。原worker nonce/创建时间/实例归属、进程家族、版本、有效心跳、QQ就绪和Console认证检查保持。

## 验证及运行交付

先新增 `tests/test_repair_tcp_listener.py`：真实IPv4/IPv6监听所有者应为测试进程，普通已连接socket和仅BIND的socket不得被识别。旧代码两项地址族均失败，修改后通过。PowerShell 7.6.9、7.6.5及Windows PowerShell 5.1分别编译并执行此检查通过。

临时实例使用原始启动器和实际Python/Node替身验证启动、重复Start、错误版本/无心跳/QQ未就绪、失败清理和双组件汇总；假凭据仅用于临时目录，不把端口存在当作服务通过。其他启动器、controller、退出码及Job相关结果和本轮实际发布/恢复状态见下方补充与evidence。

运行恢复只允许安装 `launcher-process.cs` 一个辅助文件。原文件及10个入口/配置/版本文件的哈希保存在本机受保护备份 `D:\dsbot\deployment-backups\20261028-user-directory\independent-repair\startup-listener`，不覆盖业务数据或配置。部署前后确认应用源码和版本保持；通过实际用户cmd入口启动Bot/Console，再验证认证、有效心跳、QQ就绪及重复启动复用。

回退：先按当前nonce/进程创建时间核验本实例，停止受影响的受管组件，恢复备份中的 `launcher-process.before.cs`；其他文件不回滚。旧版监听识别缺陷会随回退恢复，不能以还原成功宣称可正常启动。未push或合并main，未发真实QQ测试消息/调用付费模型；QQ连接就绪不等于客户端投递验收。

## 实际收尾结果（2026-10-29，Asia/Shanghai）

功能提交 `2d01ce4c717d2b9379771d4fdaadfe66913ff47c`，仅将新 `launcher-process.cs` 安装到运行根，哈希与提交一致。其余核对的9个入口、应用版本和配置/凭据文件哈希不变；未重复部署会话功能或执行数据清理。原有未跟踪审阅材料保持。

| 检查 | 实际结果 |
| --- | --- |
| 原生监听测试（3种Shell各一次） | 全通过；每次含IPv4/IPv6、正确PID、连接/仅绑定排除 |
| PS7.6.9启动就绪及原实例保护 | 3/3通过 |
| controller/Console入口/Shell选择 | 6/6通过 |
| 原完整launcher、worker Job、Console生命周期、旧Console停止集合 | 7项：5通过、2失败；pwsh完整路径通过 |
| 失败保留 | 两处均为PS5.1子场景的 `AuthorizationManager check failed / UnauthorizedAccess`，未修改断言或系统策略；不宣称5.1整套启动已通过 |
| 生产原cmd启动 | 05:46使用正常Windows PATH选中PS7.6.9，Bot/Console均 succeeded / ready，退出码0 |
| 原cmd再次执行 | 两组件均reuse，PID不变，没有重复启动或重启 |
| 启动入口退出后观察 | 71.1秒、5份快照，Bot35372/Console41468保持；心跳年龄0.034—0.124秒，QQ ready1/1 |
| 版本与认证 | 插件/API/前端均20261029-conversations-1；无凭据401、跨来源403 |

当前Bot和管理控制台已恢复运行，可以继续使用原 `D:\dsbot\start-bot.cmd`。这次成功启动不等于长期稳定性或QQ客户端发送验收；未执行新真实QQ消息、付费模型调用、回退或远端推送。两处5.1回归失败独立保留。

[脱敏证据](evidence/2026-10-29-startup-listener/)保留修复前失败、Windows原生返回、完整矩阵失败、生产启动/重复调用和心跳核验。私有备份同时保留旧helper、安装清单和原启动结果。
