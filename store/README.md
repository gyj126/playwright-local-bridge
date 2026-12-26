# Playwright Local Bridge · 商店提交资料

[开发者后台](https://chrome.google.com/webstore/devconsole) · [Google 首发指南](https://developer.chrome.com/docs/webstore/publish) · [图片要求](https://developer.chrome.com/docs/webstore/cws-dashboard-listing)

**2026 年 12 月 26 日，1.66.0.2 首次在 [Chrome 网上应用店](https://chromewebstore.google.com/detail/playwright-local-bridge/lhpekfnkpphfcggdddbmnchhhfongchc) 公开上架。** 配套版本见 [PyPI](https://pypi.org/project/playwright-local-bridge/1.66.0.2/) 和 [GitHub Release](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.2)。后续更新沿用同一条目，扩展 ID 为 `lhpekfnkpphfcggdddbmnchhhfongchc`。

## 首发记录

- 送审提交为 [`17f4cca846ceac74768382b2b76d3aee30971e8c`](https://github.com/gyj126/playwright-local-bridge/commit/17f4cca846ceac74768382b2b76d3aee30971e8c)。
- [构建记录](https://github.com/gyj126/playwright-local-bridge/actions/runs/51808977506)中的商店 ZIP 的 SHA-256 为 `1c7be2b8a89e66a89792ca0163110a8e6f31a0842776b8eccee18124a2f059e0`。
- 首版通过审核后自动上架。从送审提交推送 `v1.66.0.2` 后，[正式发布工作流](https://github.com/gyj126/playwright-local-bridge/actions/runs/51920058395)完成四平台验证、PyPI 与 GitHub 发布以及公开下载检查。正式构建的商店 ZIP 与送审文件逐字节相同。

## 商店字段

| 后台字段 | 填写内容 |
| --- | --- |
| 名称、类别 | Playwright Local Bridge · Developer Tools |
| 价格、可见性 | Free · Public，选择准备提供服务的可用地区 |
| 语言和介绍 | [英文 en](listing/en.md) · [简体中文 zh_CN](listing/zh-CN.md)，复制详细介绍的纯文本部分。简短介绍从扩展包中的本地化资源读取 |
| 首页 | https://github.com/gyj126/playwright-local-bridge |
| 支持 | https://github.com/gyj126/playwright-local-bridge/issues |
| 隐私政策 | https://github.com/gyj126/playwright-local-bridge/blob/main/PRIVACY.md |
| 隐私申报 | [单一用途、权限说明、数据处理与认证检查](permissions.md) |
| 审核说明 | [可复现的英文测试指南](reviewer-instructions.md) |

扩展使用 `debugger`、`tabs`、`tabGroups` 和 `storage` 四项权限。Python 配对默认不分组。兼容入口仍提供本机 MCP 中继、令牌校验、标签页选择和按请求分组，需由指向本扩展 ID 的客户端使用。请勿将微软官方扩展 ID 填入申请。

上传扩展包中的 128×128 图标和每种语言对应的 5 张 1280×800 截图。440×280 与 1400×560 宣传图片为两种语言共用。检查图片不含真实账号、个人网页、有效凭据或可用的配对码。

## 提交前核对

在仓库根目录验证后台公钥、Python 目标 ID 和记录的商店 ID 是否一致。输出应包含 `lhpekfnkpphfcggdddbmnchhhfongchc`。如果不符，停止提交，核对后台 **Package → View public key** 和所选条目。不要替换为微软官方扩展或原解压版的 ID。

```sh
python scripts/configure_store.py --check
```

使用[干净构建](../CONTRIBUTING.md#build)验证两种 ZIP、四个平台的 Python 包及隔离浏览器中的首次配对、自动重连、兼容入口和撤销。确保中英文隐私政策已在 main 公开且无需登录即可访问。

## 后续版本提审

1. 先更新[审核指南](reviewer-instructions.md)中的版本和测试步骤，再按[版本发布流程](../CONTRIBUTING.md#later-updates)推送新标签。等待 GitHub Actions 完成四平台验证及 PyPI 和 GitHub 发布。确认三个 wheel、GitHub 解压安装版 ZIP 和校验文件均可公开下载。
2. 从对应标签的 Release 工作流下载 `chrome-web-store` 制品，解开外层归档，取出 `playwright-local-bridge-store.zip`。记录提交哈希和商店 ZIP 的 SHA-256。在现有商店条目上传该 ZIP，复核版本及扩展 ID。外层归档和 GitHub 解压安装版均不可用于商店提交。
3. 对照上表检查商店资料、权限、隐私声明与实际行为。使用未登录的浏览器验证公开链接。在 **Test instructions** 中给出可复现的英文说明和指向对应提交的审核指南链接。提交审核后跟进结果。若 Google 要求重新上传扩展包，递增版本号并同步更新配套包、说明和测试记录。
4. 上架后核实公开版本和安装入口，检查搜索收录。在独立 Chrome 配置中测试新安装、旧版升级、配对、重连和撤销。更新中英文首页与版本记录。

## 首版审核说明示例

以下示例使用首版 1.66.0.2，替换两处 `CANDIDATE_SHA` 后不超过 500 字符。后续提交请改用新版本、相应提交和最新测试指南。

```text
No login needed. Use a clean Chrome profile on Windows or macOS with the submitted extension. Build the 1.66.0.2 Python client from CANDIDATE_SHA. Verify ID lhpekfnkpphfcggdddbmnchhhfongchc before pairing. PyPI 1.66.0.1 targets another ID. Follow the guide to test pairing, reconnect, tab scope, disconnect and revocation.
https://github.com/gyj126/playwright-local-bridge/blob/CANDIDATE_SHA/store/reviewer-instructions.md
```
