# 简体中文 · zh_CN

## 名称

Playwright Local Bridge

## 简短介绍

通过一次配对，让本机 Playwright Python 脚本连接已有的 Chrome 标签页，随时管理连接和撤销授权。

## 详细介绍

```text
直接在已打开的 Chrome 个人资料中运行 Playwright 测试。你可以先手动登录，再让脚本检查页面，也可以验证跨窗口操作或测试本机开发的网站。

Playwright Local Bridge 让本机 Python 程序连接该个人资料下所有可调试的普通标签页，包括已登录的网页、其他普通窗口中的网页以及连接期间新开的网页。持有已保存凭据的程序可以自动重连，无需再次确认。建议使用独立的测试个人资料，只运行可信脚本。

开始使用

1. 在要自动化的 Chrome 个人资料中安装扩展，打开普通测试网页。
2. 在全新的 Python 环境中，任选以下一条命令安装配套 Python 包。

   uv add playwright-local-bridge
   python -m pip install playwright-local-bridge

3. 在现有 Playwright Python 脚本的 sync_playwright() 上下文中加入下面的连接语句。

   browser = p.chromium.connect_over_cdp("extension://chrome?bridge=local", timeout=120_000)

4. 运行脚本，核对 Chrome 与终端中的 8 位配对码。确认是自己发起的请求，且两边的配对码完全一致后，点击「授权并配对」。

管理连接

• 点击扩展图标即可查看已连接标签页、断开当前会话或撤销配对。
• Python 连接默认关闭自动分组，保留原有标签分组。
• Chrome 会显示原生调试提示条。连接时可能短暂出现一个标签页。无痕窗口及受限页面不会自动接入。

兼容客户端

扩展还保留了 Playwright MCP 的本机中继兼容入口，供能指定本扩展 ID 的工具使用。这类工具可以通过选择器选择标签页或分组，使用有效的扩展令牌再次连接，或启用自动分组。选择标签页只决定初始目标，无法隔离浏览器其他数据。请留意客户端的分组和关闭标签页设置。绑定微软官方扩展 ID 的客户端仍然使用官方扩展。

脚本可以访问哪些数据

扩展通过 Chrome 调试接口与获授权的程序在本机传递指令及结果。脚本可以读取网址、标题、网页内容和调试数据，截取网页画面，在网页中执行代码并操作已登录的网站。标签页选择器和连接管理页面可能向外部服务请求网站图标。本项目不提供云端中继或行为分析服务。你运行的脚本可以自行保存或向外发送数据。

使用条件

支持桌面版 Chrome 和 Python 3.10 或更高版本，适用于 macOS（Intel 或 Apple 芯片）和 Windows（x64 或 ARM64）。请安装支持商店扩展的 playwright-local-bridge 配套包，继续使用 playwright 导入路径和命令行。它与官方 playwright 包应安装在不同的 Python 环境中。同步和异步接口均可使用。

本扩展免费开源，由 gyj126 独立维护，与微软及 Google 无隶属关系，未经两家公司背书。
```
