# Class Widgets 2 · SecRandom 闪抽

此插件提供一个「SecRandom 闪抽」组件。点击后通过官方集成 SDK 的 Python 客户端发起一次闪抽，由 SecRandom 选择名单、执行抽取、完成本机验证并显示结果。组件不保存名单和结果。

## 使用

1. 在同一系统用户下启动桌面版 SecRandom 3.2.0 或更新版本，完成首次设置并开启自动化 IPC。
2. 在 Class Widgets 2 插件管理中导入 `.cwplugin` 并启用，然后把「SecRandom 闪抽」加入组件栏。适配插件 API 0.7.x。
3. 退出布局编辑模式，点击「闪抽」。抽取过程中不会重复提交。按钮置灰时，悬停查看原因。连接中断或抽取响应超时时，请先检查 SecRandom 历史记录。若 Windows 管道仍在等待响应，组件会保持禁用，直到收到回复或连接断开。

支持 `system.integration.status` 的 `quickDraw` 字段时，课程限制、集控锁定和功能关闭会使按钮变灰，限制解除后自动恢复。旧版缺少状态字段时仍可发起闪抽，由 SecRandom 在执行时判断。

## 构建与测试

使用 Python 3.12 或 3.13。默认从相邻目录 `SecRandom-Integration-SDK` 读取 [官方 SDK v1.2.0](https://github.com/SECTL/SecRandom-Integration-SDK/tree/v1.2.0) 的标准库 Python 绑定。运行 `python build.py` 生成 `out/SecRandom-ClassWidgets2-1.0.0.cwplugin`，可传入 `--sdk` 指定 SDK 根目录。

测试需要相邻目录的 [Class Widgets 2](https://github.com/RinLit-233-shiroko/Class-Widgets-2) 源码及其 Python 依赖。运行 `python smoke.py` 调用宿主安装器、插件加载器和 Qt 离屏界面，模拟 IPC 回复，验证限制、恢复、编辑模式、防重复点击和卸载。测试不会向实际的 SecRandom 发起抽取。

插件及随附 SDK 以 GPL-3.0-only 分发，见 [LICENSE](LICENSE)。
