# 启动监听回归证据

修复前双组件临时实例真实超时；两个地址族的原生监听PID检查均失败。startup-native-diagnosis记录仅由临时测试创建的端口/PID：Windows ALL/监听专用表均返回正确所有者但state为0。

修复后原生套接字测试在PS7.6.9、7.6.5、5.1各执行一次，每次覆盖IPv4/IPv6、已连接socket、仅BIND socket。startup-ownership使用7.6.9执行原3项测试，startup-related使用7.6.9选择执行controller/独立入口/shell选择共6项，均通过。未跳过或放宽版本/权限/未就绪的原断言。完整双Shell矩阵7项：5通过、2处PS5.1 AuthorizationManager执行失败；原pwsh路径通过。生产原cmd以PS7.6.9启动及重复reuse通过，5份快照跨71.1秒保持就绪；旁证401/403仍有效；不得把原生C#在5.1通过当作整套5.1启动通过。

全部离线实例均是临时目录、合成配置与凭据。生产证据只含版本/状态/计数及进程归属，不含密钥或聊天正文。
