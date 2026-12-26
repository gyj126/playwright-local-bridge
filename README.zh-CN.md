# Playwright Local Bridge

[English](README.md) · 简体中文 · [隐私政策](PRIVACY.zh-CN.md) · [PyPI](https://pypi.org/project/playwright-local-bridge/) · [Chrome 网上应用店](https://chromewebstore.google.com/detail/playwright-local-bridge/lhpekfnkpphfcggdddbmnchhhfongchc) · [扩展 ZIP](https://github.com/gyj126/playwright-local-bridge/releases/latest/download/playwright-local-bridge-extension.zip)

[![PyPI version](https://img.shields.io/pypi/v/playwright-local-bridge)](https://pypi.org/project/playwright-local-bridge/)
[![Monthly downloads](https://img.shields.io/pypi/dm/playwright-local-bridge)](https://pypi.org/project/playwright-local-bridge/)
[![CI](https://github.com/gyj126/playwright-local-bridge/actions/workflows/ci.yml/badge.svg)](https://github.com/gyj126/playwright-local-bridge/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![macOS Intel and Apple Silicon](https://img.shields.io/badge/macOS-Intel%20%7C%20Apple%20Silicon-282C34)
![Windows x64 and ARM64](https://img.shields.io/badge/Windows-x64%20%7C%20ARM64-0078D4)

用 Playwright Python 操作 Chrome 里已经打开的网页，沿用原来的登录状态。在未安装官方 `playwright` 包的项目中执行 `uv add playwright-local-bridge`，然后[从商店添加到 Chrome](https://chromewebstore.google.com/detail/playwright-local-bridge/lhpekfnkpphfcggdddbmnchhhfongchc)。已有脚本保留原来的导入语句，只需改连接地址。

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

## 安装

支持 macOS（Intel 和 Apple 芯片）及 Windows（x64 和 ARM64），需安装 Python 3.10 或更高版本和桌面版 Google Chrome。本项目由第三方独立维护，安装时使用 [PyPI 包名 `playwright-local-bridge`](https://pypi.org/project/playwright-local-bridge/)，代码仍然导入 `playwright`。

**正在使用 1.66.0.1？** 原来的扩展和配对可以继续使用。切换到商店版前请先阅读[升级说明](#升级)。

### 1. 安装 Python 包

**请使用独立的虚拟环境。** 定制版和官方 `playwright` 包会写入相同的模块目录和命令行入口，不能在同一环境中混装。如果项目已依赖 `playwright`，请先阅读[切换安装包](#切换安装包)。

**uv 项目**

```sh
uv add playwright-local-bridge
```

**已激活虚拟环境的 pip 用户**

```sh
python -m pip install playwright-local-bridge
```

两种方式都会按 Python 解释器架构自动选择安装包。此连接方式直接使用本机 Chrome，无需执行 `playwright install`。

执行 `python -m playwright.local_bridge doctor` 检查安装环境并查看包版本。uv 项目可在 Python 命令前加 `uv run`。版本号前三段对应上游，第四段是定制序号。例如 `1.66.0.2` 表示基于 Playwright 1.66.0 的第二个定制版本。

### 2. 安装 Chrome 扩展

在要连接的 Chrome 配置中打开 [Playwright Local Bridge 商店页面](https://chromewebstore.google.com/detail/playwright-local-bridge/lhpekfnkpphfcggdddbmnchhhfongchc)，点击「添加至 Chrome」，查看权限并确认安装。Chrome 会自动更新扩展，无需开启开发者模式。

**手动安装备用方案。** 1.66.0.2 的商店版和解压版使用同一个扩展 ID，同一配置中任选一种即可。微软官方扩展可以保留。

1. [下载最新版 ZIP](https://github.com/gyj126/playwright-local-bridge/releases/latest/download/playwright-local-bridge-extension.zip)，对照 [SHA256SUMS.txt](https://github.com/gyj126/playwright-local-bridge/releases/latest/download/SHA256SUMS.txt) 核对 SHA-256。如果固定了 Python 包版本，请下载[对应版本的扩展](#升级)。
2. 将 ZIP 解压到长期保留的目录。在 `chrome://extensions/` 启用「开发者模式」，点击「加载已解压的扩展程序」，选择包含 `manifest.json` 的文件夹。无需执行构建命令或安装常驻服务。

### 3. 配对并运行

先在目标配置中打开一个普通网页，在终端运行下方任一示例。首次连接会显示 8 位十六进制配对码。只有在你刚刚启动了脚本，并且 Chrome 页面上的配对码与终端一致时，才点击「授权并配对」。后续连接会自动使用已保存的配对凭据，全程无需复制 Token。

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

原地址 `extension://chrome` 继续使用微软官方扩展。Local Bridge 保留了 Playwright MCP 本机中继兼容入口，供明确指向本扩展 ID 的工具使用。这些工具可以选择标签页或分组，使用有效的扩展令牌连接，或按需启用分组。上面的 Python 连接方式按个人资料配对，默认关闭自动分组。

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
- 脚本只在会话期间使用 `127.0.0.1` 上的随机端口。Python 将配对凭据保存到 macOS 钥匙串或 Windows 凭据管理器。能读取同一凭据的其他程序也能使用它连接。标签选择器和管理页面可能向外部网站请求图标。详见[安全说明](SECURITY.md)及[隐私政策](PRIVACY.zh-CN.md)。
- Chrome 可能短暂打开连接标签页。后台连接建议使用 [Chrome 158.0.8127.2 或更高版本](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension#working-in-the-background)。若 Chrome 已退出，脚本会启动正常窗口。[Chrome 原生调试提示条](https://developer.chrome.com/docs/extensions/reference/api/debugger#permissions) 在调试期间会显示，点击「取消」会终止会话。

## 常见问题

| 现象 | 处理方式 |
|---|---|
| 已装商店扩展，`doctor` 仍显示 1.66.0.1 | 如需切换到商店首版，执行 `uv add "playwright-local-bridge==1.66.0.2" --refresh-package playwright-local-bridge`，再重新配对。该命令会固定版本，后续更新请参阅[升级](#升级)。 |
| 提示不认识 `bridge` 参数，或弹出官方选页界面 | 用运行脚本的同一个 Python 解释器执行 `python -m playwright.local_bridge doctor`，确认连接地址包含 `?bridge=local`。 |
| 找不到 `playwright.local_bridge`，或检测到混装 | 核对 PyCharm 或终端使用的解释器。若两个包曾混装，请按[切换安装包](#切换安装包)中的步骤重建环境。 |
| 连接超时 | 检查配置目录名、扩展 ID 和启用状态。首次配对请预留足够时间。 |
| 页面列表为空或部分标签不可见 | 先打开一个 HTTP 或 HTTPS 网页。扩展也支持 `about:blank`，会跳过无痕窗口、Chrome 内部页、扩展页、本地文件和 Chrome 应用商店。受限子框架或其他调试器也可能影响接入。 |
| 提示已有连接 | 先在扩展管理页断开已有客户端，再重试。 |
| 凭据失效 | 按下方步骤重置配对，再运行脚本。 |

## 切换安装包

两个发行包都提供 `playwright` 目录。卸载其中任何一个都可能删掉另一个需要的文件。即使 `pip check` 通过，也可能存在文件冲突。

- **从官方包或旧版直链迁移**时，在项目依赖声明中移除 `playwright`，一并移除 `[tool.uv.sources]` 中对应的旧网址。保留其余依赖，添加 `playwright-local-bridge`，在新的虚拟环境中安装并更新锁文件。代码的导入语句保持不变。
- 如果**有其他包依赖官方版**，请给 Local Bridge 单独建立项目和虚拟环境。依赖解析器会把两个发行包视为不同的包。
- 如果**已混装**，请在新的环境中只装所需的发行包，再用该环境运行脚本。可通过 `python -m playwright.local_bridge doctor` 检查定制版环境。

## 升级

| Python 包版本 | Chrome 扩展 | 对应 ID |
|---|---|---|
| [1.66.0.2](https://pypi.org/project/playwright-local-bridge/1.66.0.2/) | [Chrome 网上应用店](https://chromewebstore.google.com/detail/playwright-local-bridge/lhpekfnkpphfcggdddbmnchhhfongchc) 或 [v1.66.0.2 解压版 ZIP](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.2) | `lhpekfnkpphfcggdddbmnchhhfongchc` |
| [1.66.0.1](https://pypi.org/project/playwright-local-bridge/1.66.0.1/) | [v1.66.0.1 解压版 ZIP](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.1) | `bdoodafiliebmbglndmpcbikejndihkh` |

**继续使用 1.66.0.1。** 将依赖固定为 `playwright-local-bridge==1.66.0.1`，保留配套解压版扩展，无需重新加载或配对。

**从 1.66.0.1 切换到商店版。** 两个 ID 的扩展存储和系统凭据各自独立。

1. 断开旧版连接。如果打算停用旧版，请在升级前用旧扩展和旧 Python 包[撤销配对并清除凭据](#重置配对或卸载)。
2. 升级 Python 包，并在目标 Chrome 配置中[安装商店版扩展](https://chromewebstore.google.com/detail/playwright-local-bridge/lhpekfnkpphfcggdddbmnchhhfongchc)。
3. 继续使用 `extension://chrome?bridge=local`。运行脚本，核对配对码，每个配置重新授权一次。

uv 项目先调整依赖中的固定版本约束，再执行以下命令。

```sh
uv lock --upgrade-package playwright-local-bridge
uv sync
```

使用 pip 时执行 `python -m pip install --upgrade playwright-local-bridge`。

商店版扩展由 Chrome 自动更新。更新**同一 ID 的解压版扩展**时，先断开连接，将[对应版本 ZIP](https://github.com/gyj126/playwright-local-bridge/releases) 解压到原加载目录，在 `chrome://extensions/` 点击「重新加载」，核对扩展 ID。

## 重置配对或卸载

先在扩展中点击「撤销授权并断开」，再清除系统保存的对应凭据。请把 `Default` 替换为实际的配置目录名。如果设置了 `userDataDir`，请在命令末尾加上 `--user-data-dir` 和同一目录的路径。单独执行以下命令只会删除系统中的本地副本。

```sh
python -m playwright.local_bridge forget --profile Default
```

重新运行脚本即可配对。如需回退，请在 `chrome://extensions/` 移除 Playwright Local Bridge，将项目依赖改回官方包，并恢复原来的连接地址。在单独的干净环境中可用以下命令安装官方 Playwright 1.66.0。

```sh
python -m pip install "playwright==1.66.0"
```

## 源码和许可

本项目基于微软发布的 [Playwright Python 1.66.0](https://github.com/microsoft/playwright-python/tree/v1.66.0) 和 [Playwright 扩展](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension) 修改，由第三方独立维护。Python 包通过 [PyPI](https://pypi.org/project/playwright-local-bridge/) 分发，扩展和校验清单通过 [GitHub Releases](https://github.com/gyj126/playwright-local-bridge/releases/latest) 分发。参阅[构建和测试说明](CONTRIBUTING.md)、[源码补丁](patches/)、[更新日志](CHANGELOG.md)、[Apache-2.0 许可证](LICENSE)和[版权声明](NOTICE)。
