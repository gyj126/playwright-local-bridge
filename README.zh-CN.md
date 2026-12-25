# Playwright Local Bridge

[English](README.md) · 简体中文 · [隐私政策](PRIVACY.zh-CN.md) · [PyPI](https://pypi.org/project/playwright-local-bridge/) · [下载 Chrome 扩展](https://github.com/gyj126/playwright-local-bridge/releases/latest/download/playwright-local-bridge-extension.zip)

[![PyPI version](https://img.shields.io/pypi/v/playwright-local-bridge)](https://pypi.org/project/playwright-local-bridge/)
[![Monthly downloads](https://img.shields.io/pypi/dm/playwright-local-bridge)](https://pypi.org/project/playwright-local-bridge/)
[![CI](https://github.com/gyj126/playwright-local-bridge/actions/workflows/ci.yml/badge.svg)](https://github.com/gyj126/playwright-local-bridge/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![macOS Intel and Apple Silicon](https://img.shields.io/badge/macOS-Intel%20%7C%20Apple%20Silicon-282C34)
![Windows x64 and ARM64](https://img.shields.io/badge/Windows-x64%20%7C%20ARM64-0078D4)

用 Playwright Python 操作 Chrome 里已经打开的网页，沿用原来的登录状态。安装一次 Python 包和 Chrome 扩展后，已有脚本只需改连接地址。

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

**当前正式版为 1.66.0.1。** 现有用户可以继续使用原来的 Python 包、解压版扩展和配对。1.66.0.2 已提交 Chrome 网上应用店审核，通过后将自动上架。如果商店扩展先上线，请等 PyPI 发布配套版本后再一起切换。商店扩展使用新 ID，首次使用需要重新配对。

| Python 包版本 | Chrome 扩展 | 对应 ID |
|---|---|---|
| [1.66.0.1](https://pypi.org/project/playwright-local-bridge/1.66.0.1/) · 正式版 | [v1.66.0.1 解压版 ZIP](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.1) | `bdoodafiliebmbglndmpcbikejndihkh` |
| 1.66.0.2 · 源码候选版 | [商店候选包及配套解压版](CONTRIBUTING.md#build) | `lhpekfnkpphfcggdddbmnchhhfongchc` |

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

执行 `python -m playwright.local_bridge doctor` 检查安装环境，用 `python -m playwright --version` 查看版本。uv 项目可在 Python 命令前加 `uv run`。版本号前三段对应上游，第四段是定制序号。例如 `1.66.0.1` 表示基于 Playwright 1.66.0 的第一个定制版本。

### 2. 加载 Chrome 扩展

1. 使用 Python 包 1.66.0.1 时，[下载配套扩展 ZIP](https://github.com/gyj126/playwright-local-bridge/releases/download/v1.66.0.1/playwright-local-bridge-extension.zip)，对照 [SHA256SUMS.txt](https://github.com/gyj126/playwright-local-bridge/releases/download/v1.66.0.1/SHA256SUMS.txt) 核对 SHA-256。解压到一个可以长期保留的文件夹。
2. 在要自动化的 Chrome 配置中打开 `chrome://extensions/`，启用「开发者模式」，点击「加载已解压的扩展程序」，选择包含 `manifest.json` 的文件夹。
3. 确认扩展名为 **Playwright Local Bridge**，ID 与上表中 Python 包版本对应。可以同时保留微软官方扩展。

ZIP 解压后即可加载。无需在扩展目录执行命令，也无需安装常驻服务。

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

**继续使用原版。** 将依赖固定为 `playwright-local-bridge==1.66.0.1`，保留 [v1.66.0.1 的解压版](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.1)，无需重新加载或配对。

**切换扩展 ID。** 等待配套版本正式发布，或在独立的测试配置中[验证候选版](store/reviewer-instructions.md)。两个 ID 的扩展存储和系统凭据各自独立。停用原版前，请先用旧版扩展和 Python 包[撤销配对并清除凭据](#重置配对或卸载)。切换时一起升级 Python 包和扩展，核对新 ID，每个配置重新配对一次。连接地址保持不变。

uv 项目先调整依赖中的固定版本约束，再执行以下命令。

```sh
uv lock --upgrade-package playwright-local-bridge
uv sync
```

使用 pip 时执行 `python -m pip install --upgrade playwright-local-bridge`。更新同一 ID 的解压版扩展时，先断开连接，将[对应版本 ZIP](https://github.com/gyj126/playwright-local-bridge/releases) 解压到原加载目录，在 `chrome://extensions/` 点击「重新加载」，核对扩展 ID。商店版可安装后，同一配置中请在商店版和解压版之间任选一种。通过商店安装的扩展由 Chrome 自动更新。

## 重置配对或卸载

先在扩展中点击「撤销授权并断开」，再清除系统保存的对应凭据。请把 `Default` 替换为实际的配置目录名。如果设置了 `userDataDir`，请在命令末尾加上 `--user-data-dir` 和同一目录的路径。单独执行以下命令只会删除系统中的本地副本。

```sh
python -m playwright.local_bridge forget --profile Default
```

重新运行脚本即可配对。如需回退，请移除已加载的扩展，将项目依赖改回官方包，并恢复原来的连接地址。在单独的干净环境中可用以下命令安装官方 Playwright 1.66.0。

```sh
python -m pip install "playwright==1.66.0"
```

## 源码和许可

本项目基于微软发布的 [Playwright Python 1.66.0](https://github.com/microsoft/playwright-python/tree/v1.66.0) 和 [Playwright 扩展](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension) 修改，由第三方独立维护。Python 包通过 [PyPI](https://pypi.org/project/playwright-local-bridge/) 分发，扩展和校验清单通过 [GitHub Releases](https://github.com/gyj126/playwright-local-bridge/releases/latest) 分发。参阅[构建和测试说明](CONTRIBUTING.md)、[源码补丁](patches/)、[更新日志](CHANGELOG.md)、[Apache-2.0 许可证](LICENSE)和[版权声明](NOTICE)。
