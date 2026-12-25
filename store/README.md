# Playwright Local Bridge · 商店提交资料

[开发者后台](https://chrome.google.com/webstore/devconsole) · [Google 首发指南](https://developer.chrome.com/docs/webstore/publish) · [图片要求](https://developer.chrome.com/docs/webstore/cws-dashboard-listing)

**商店条目已创建。** 后续只更新 Item ID 为 `lhpekfnkpphfcggdddbmnchhhfongchc` 的现有条目，不再创建新项目。初始化 ZIP 仅用于取得商店身份。当前 GitHub 和 PyPI 正式版为 [v1.66.0.1](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.1)，商店首发候选版为 1.66.0.2。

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

本次保留原有的 `debugger`、`tabs`、`tabGroups` 和 `storage` 四项权限。Python 配对默认不分组。兼容入口仍提供本机 MCP 中继、令牌校验、标签页选择和按请求分组，需由指向本扩展 ID 的客户端使用。请勿将微软官方扩展 ID 填入申请。

上传扩展包中的 128×128 图标和每种语言对应的 5 张 1280×800 截图。440×280 与 1400×560 宣传图片为两种语言共用。检查图片不含真实账号、个人网页、有效凭据或可用的配对码。

## 提交前核对

在仓库根目录验证后台公钥、Python 目标 ID 和记录的商店 ID 是否一致。输出应包含 `lhpekfnkpphfcggdddbmnchhhfongchc`。如果不符，停止提交，核对后台 **Package → View public key** 和所选条目。不要替换为微软官方扩展或原解压版的 ID。

```sh
python scripts/configure_store.py --check
```

使用[干净构建](../CONTRIBUTING.md#build)验证两种 ZIP、四个平台的 Python 包及隔离浏览器中的首次配对、自动重连、兼容入口和撤销。确保中英文隐私政策已在 main 公开且无需登录即可访问。

## 首次提审

1. 选择已合入 main、身份绑定完成且 CI 通过的候选提交，记录其完整 SHA。下载该次构建的 `chrome-web-store`，取出 `playwright-local-bridge-store.zip`（1.66.0.2）。在原商店条目中更新包。不要上传外层制品、预览包或 GitHub 解压安装版。
2. 填写上表中的资料，在无登录状态下验证所有链接。逐项复核实际权限、运行时数据处理、隐私披露及后台认证声明。
3. 在 **Test instructions** 填入下方英文说明。把两处 `CANDIDATE_SHA` 换成同一完整提交哈希，核对文中的扩展 ID。打开最终的固定链接验证指南。测试无需填写账号或密码。

```text
Playwright Local Bridge 1.66.0.2 is a developer tool that requires a matching local Python client. No test account is needed. Please use a fresh Chrome test profile on Windows or macOS and the submitted extension. Build the client at commit CANDIDATE_SHA. Confirm that it reports the store ID lhpekfnkpphfcggdddbmnchhhfongchc before pairing. The older PyPI 1.66.0.1 client is for the previous unpacked extension only.

The following guide includes exact build commands, a local test page and checks for consent, automatic reconnection, tab scope, disconnect and revocation. It also describes the local MCP compatibility path with tab selection, token validation and optional grouping.
https://github.com/gyj126/playwright-local-bridge/blob/CANDIDATE_SHA/store/reviewer-instructions.md
```

4. 提交审核前取消自动发布，选择 **Deferred publishing**。记录上传包 SHA-256、代码提交和审核状态。若 Google 要求修改，保留现有正式版，递增已上传的版本号并同步调整配套包、说明和测试记录。

## 通过后上线

在后台显示的暂缓发布期限内，从已通过审核的同一提交推送对应版本标签。确认 PyPI 三个 wheel、GitHub 解压安装版和校验文件均可公开下载，复核 Actions 商店 ZIP 与已审版本一致，再手动上线。使用全新 Chrome 配置从公开商店链接安装并复测，检查搜索收录，最后更新中英文项目首页。

后续版本沿用同一个商店条目和 ID。推送新版本标签后，从 Actions 下载 `chrome-web-store` 制品，人工上传里面的商店 ZIP 并提审。复查公开安装和老用户升级。禁止覆盖已发布版本。
