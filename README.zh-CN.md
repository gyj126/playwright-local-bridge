# Playwright Local Bridge

[English](README.md) · 简体中文 · [下载 v0.1.0](https://github.com/gyj126/playwright-local-bridge/releases/tag/v0.1.0)

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![macOS Intel and Apple Silicon](https://img.shields.io/badge/macOS-Intel%20%7C%20Apple%20Silicon-282C34)
![Windows x64 and ARM64](https://img.shields.io/badge/Windows-x64%20%7C%20ARM64-0078D4)

用 Playwright Python 操作 Chrome 里已经打开的网页，沿用原来的登录状态。安装一次扩展和定制版 wheel 后，已有脚本只需改连接地址。

```diff
- browser = p.chromium.connect_over_cdp("extension://chrome", timeout=120_000)
+ browser = p.chromium.connect_over_cdp("extension://chrome?bridge=local", timeout=120_000)
```

> **授权范围** · 持有配对凭据的本机程序可以读取和操作该 Chrome 配置下**所有可调试的普通标签页**，包括已登录的网站和连接期间新开的网页。如需隔离私人标签，请使用单独的 Chrome 配置。

| 对比项 | [官方扩展](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension) | Local Bridge |
|---|---|---|
| 连接地址 | `extension://chrome` | `extension://chrome?bridge=local` |
| 首次连接 | 选择标签或配置 Token | 每个配置核对配对码并授权一次 |
| 再次连接 | 重新选择标签或使用 Token | 自动使用已保存的配对凭据 |
| 标签分组 | 默认自动分组 | 默认关闭自动分组，保留已有分组 |
| 连接方式 | 默认切到前台 | 配对后，已运行的 Chrome 通过后台标签连接 |

## 安装 v0.1.0

本项目独立维护的 wheel 会替换**当前 Python 环境**中的 `playwright` 包。建议使用项目虚拟环境，要求 Python 3.10 或更高版本，推荐 3.12。请先安装桌面版 Google Chrome。四个下载文件的校验值见 [SHA256SUMS.txt](https://github.com/gyj126/playwright-local-bridge/releases/download/v0.1.0/SHA256SUMS.txt)。

### 1. 加载 Chrome 扩展

1. [下载扩展 ZIP](https://github.com/gyj126/playwright-local-bridge/releases/download/v0.1.0/playwright-local-bridge-extension.zip)，解压到一个可以长期保留的文件夹。
2. 在要自动化的 Chrome 配置中打开 `chrome://extensions/`，打开「开发者模式」，点击「加载已解压的扩展程序」，选择包含 `manifest.json` 的文件夹。
3. 确认扩展名为 **Playwright Local Bridge**，ID 为 `bdoodafiliebmbglndmpcbikejndihkh`。可以同时保留官方扩展。

### 2. 选择对应的 wheel

按 Python 解释器架构选择下方一条命令。pip 会联网安装依赖。此连接方式直接使用本机 Chrome，无需单独安装连接模块、启动常驻服务或执行 `playwright install`。

**macOS · Intel 或 Apple 芯片**

```sh
python -m pip install "https://github.com/gyj126/playwright-local-bridge/releases/download/v0.1.0/playwright-1.66.0%2Blocalbridge.1-py3-none-macosx_11_0_universal2.whl"
```

**Windows · x64**

```powershell
python -m pip install "https://github.com/gyj126/playwright-local-bridge/releases/download/v0.1.0/playwright-1.66.0%2Blocalbridge.1-py3-none-win_amd64.whl"
```

**Windows · ARM64**

```powershell
python -m pip install "https://github.com/gyj126/playwright-local-bridge/releases/download/v0.1.0/playwright-1.66.0%2Blocalbridge.1-py3-none-win_arm64.whl"
```

执行 `python -m pip show playwright`，确认版本为 `1.66.0+localbridge.1`。建议在项目依赖文件中固定该 wheel 的下载地址，避免后续安装依赖时覆盖定制版。

### 3. 配对并运行

先在目标配置中打开一个普通网页，在终端运行下方任一示例。首次连接会显示 8 位十六进制配对码。只有在你刚刚启动了脚本，并且 Chrome 页面上的配对码与终端一致时，才点击「授权并配对」。全程无需复制 Token。

两个示例默认连接 `Default`，在本机打印标签标题后断开。如需指定其他[配置和路径](#配置和路径)，请先修改地址。如果网页标题包含敏感信息，请勿公开终端输出。

### 同步接口

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp(
        "extension://chrome?bridge=local", timeout=120_000
    )
    try:
        for page in browser.contexts[0].pages:
            print(page.title())
    finally:
        browser.close()
```

### 异步接口

```python
import asyncio
from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(
            "extension://chrome?bridge=local", timeout=120_000
        )
        try:
            for page in browser.contexts[0].pages:
                print(await page.title())
        finally:
            await browser.close()


asyncio.run(main())
```

[同步脚本](examples/sync_demo.py) · [异步脚本](examples/async_demo.py) · [多个配置](examples/multiple_profiles.py)

## 配置和路径

打开 `chrome://version/`，查看「个人资料路径」或「Profile Path」末尾的目录名。它可能与 Chrome 中显示的昵称不同。每个配置都要单独加载扩展并配对。同一配置同时只能由一个 Local Bridge 会话控制。

| 目标 | 连接地址 |
|---|---|
| 默认配置 | `extension://chrome?bridge=local` |
| Profile 1 | `extension://chrome/Profile%201?bridge=local` |
| 官方扩展 | `extension://chrome` |
| 已有 CDP 服务 | 继续使用原 HTTP 或 WebSocket 地址 |

本地连接会自行处理身份验证。使用 `bridge=local` 时，请省略自定义 `headers` 和 `is_local=False`。

自定义安装可通过 `userDataDir` 指定用户数据根目录，即配置文件夹的上级目录，通过 `executablePath` 指定 Chrome 可执行文件。两个参数都可选。只使用可信路径，连接时保持路径一致，并对参数做 URL 编码。

```python
from urllib.parse import urlencode

def endpoint(data_root, chrome_binary):
    query = urlencode({
        "bridge": "local",
        "userDataDir": data_root,
        "executablePath": chrome_binary,
    })
    return f"extension://chrome/Profile%201?{query}"
```

## 连接管理和隐私

- 点击扩展图标可查看当前连接的标签、断开脚本或撤销配对。`browser.close()` 断开本次桥接，保留 Chrome 和业务标签。调用 `page.close()` 会真正关闭相应标签。
- 脚本只在会话期间使用 `127.0.0.1` 上的随机端口。Python 将配对凭据保存到 macOS 钥匙串或 Windows 凭据管理器。能读取同一凭据的其他程序也能使用它连接。详见[安全说明](SECURITY.md)。
- Chrome 可能短暂打开连接标签页。后台连接建议使用 [Chrome 158.0.8127.2 或更高版本](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension#working-in-the-background)。若 Chrome 已退出，脚本会启动正常窗口。[Chrome 原生调试提示条](https://developer.chrome.com/docs/extensions/reference/api/debugger#permissions) 在调试期间会显示，点击「取消」会终止会话。

## 常见问题

| 现象 | 处理方式 |
|---|---|
| 提示不认识 `bridge` 参数，或弹出官方选页界面 | 用运行脚本的同一个 Python 解释器检查安装版本，确认连接地址包含 `?bridge=local`。 |
| 连接超时 | 检查配置目录名、扩展 ID 和启用状态。首次配对请预留足够时间。 |
| 页面列表为空或部分标签不可见 | 先打开一个 HTTP 或 HTTPS 网页。扩展也支持 `about:blank`，会跳过无痕窗口、Chrome 内部页、扩展页、本地文件和 Chrome 应用商店。受限子框架或其他调试器也可能影响接入。 |
| 提示已有连接 | 先在扩展管理页断开已有客户端，再重试。 |
| 凭据失效 | 按下方步骤重置配对，再运行脚本。 |

### 重置配对或卸载

先在扩展中点击「撤销授权并断开」，再清除系统保存的对应凭据。请把 `Default` 替换为实际的配置目录名。如果设置了 `userDataDir`，请在命令末尾加上 `--user-data-dir` 和同一目录的路径。单独执行以下命令只会删除系统中的本地副本。

```sh
python -m playwright.local_bridge forget --profile Default
```

重新运行脚本即可配对。如需回退，请移除已加载的扩展，恢复项目原先的依赖配置和连接地址。以下命令可恢复官方 Playwright 1.66.0。

```sh
python -m pip install --force-reinstall --index-url https://pypi.org/simple "playwright==1.66.0"
```

## 源码和许可

本项目基于微软发布的 [Playwright Python 1.66.0](https://github.com/microsoft/playwright-python/tree/v1.66.0) 和 [Playwright 扩展](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension) 修改，由第三方独立维护。定制 wheel 和扩展通过本仓库的 GitHub Releases 分发。参阅[构建和测试说明](CONTRIBUTING.md)、[源码补丁](patches/)、[更新日志](CHANGELOG.md)、[Apache-2.0 许可证](LICENSE)和[版权声明](NOTICE)。
