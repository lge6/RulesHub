# RulesHub

为 Loon、Surge 和 Mihomo 生成可直接订阅的域名和 IP 分流规则。规则文件不绑定策略，Apple、Microsoft 和 Google 使用完整域名分类。

## 订阅

点击条数打开原始文件，复制链接即可订阅。文件头的 `UPDATED` 是规则内容最后变更的 UTC 时间。各类型条数与 `TOTAL` 按补充、排除和去重后的正文统计，空缺类型显示 0。

<!-- subscriptions -->

| 规则集 | Loon | Surge | Mihomo | IPv4 / IPv6 | 内容更新（UTC） |
| --- | ---: | ---: | ---: | ---: | --- |
| Netflix | [146](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Netflix.list) | [146](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Netflix.list) | [146](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Netflix.yaml) | 36 / 86 | 2026-12-30 01:14:46 |
| Meta | [681](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Meta.list) | [681](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Meta.list) | [681](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Meta.yaml) | 80 / 45 | 2026-12-30 01:14:46 |
| PlayStation | [5](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/PlayStation.list) | [5](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/PlayStation.list) | [5](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/PlayStation.yaml) | 0 / 0 | 2026-12-29 09:02:05 |
| Synology | [20](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Synology.list) | [20](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Synology.list) | [20](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Synology.yaml) | 0 / 0 | 2026-12-29 09:02:05 |
| Apple | [1,682](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Apple.list) | [1,682](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Apple.list) | [1,682](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Apple.yaml) | 10 / 3 | 2026-12-30 01:14:46 |
| Microsoft | [805](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Microsoft.list) | [805](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Microsoft.list) | [805](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Microsoft.yaml) | 33 / 59 | 2026-12-30 01:14:46 |
| Google | [1,380](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Google.list) | [1,380](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Google.list) | [1,380](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Google.yaml) | 299 / 98 | 2026-12-30 01:14:46 |
| OpenAI | [888](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/OpenAI.list) | [888](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/OpenAI.list) | [888](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/OpenAI.yaml) | 859 / 0 | 2026-12-30 01:14:46 |
| WeChat | [91](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/WeChat.list) | [91](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/WeChat.list) | [91](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/WeChat.yaml) | 12 / 67 | 2026-12-30 01:14:46 |

<!-- /subscriptions -->

## IP 覆盖范围

补充源只提取 IPv4、IPv6 网段，统一加 `no-resolve`，避免仅为匹配 IP 额外发起 DNS 查询。表中的 IP 数量按规则条数统计，单个网段可能覆盖多个地址。所有原有订阅链接保持不变。

- Netflix 和 Meta 分别使用 MetaCubeX 的 [Netflix](https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geoip/netflix.list) 和 [Facebook](https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geoip/facebook.list) 网段。Meta 的其他服务仍可按域名匹配。
- Apple、WeChat 分别使用 blackmatrix7 引用的 [sve1r](https://github.com/sve1r/Rules-For-Quantumult-X/blob/develop/Rules/Services/Apple.list) 和 [NobyDa](https://github.com/NobyDa/Script/blob/master/Surge/WeChat.list)。WeChat 保留 ACL4SSR 原有 IP，另跳过 NobyDa 中两条主机位非零的 `/60`，具体地址见 [sources.toml](sources.toml)。
- Google 按[官方方法](https://docs.cloud.google.com/vpc/docs/configure-private-google-access)从 `goog.json` 中扣除 `cloud.json` 的云客户网段。Microsoft 仅补充 [Microsoft 365 全球版](https://learn.microsoft.com/en-us/microsoft-365/networking/microsoft-365-ip-web-service)的 Allow 和 Optimize 端点。OpenAI 仅补充 [ChatGPT 语音服务](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)地址。
- PlayStation 和 Synology 暂无可靠的专用 IP 清单，继续按域名匹配。为减少误匹配，不收录整段共享云或 CDN 地址。

三端统一使用共同支持的规则类型。[Mihomo Classical](https://github.com/MetaCubeX/mihomo/blob/v1.19.36/rules/parser.go) 不支持 `USER-AGENT`，因此不导入微信补充源中的 UA 条目，文件头保留零值统计。

## 客户端配置

先确认客户端能通过现有网络访问 `raw.githubusercontent.com`，否则首次订阅会失败。以下以 Netflix 为例，请将 `PROXY` 换成已有的策略名。订阅多组规则时，优先匹配的规则放在前面。

**[Loon](https://nsloon.app/docs/Loon/config-example/)**

```ini
[Remote Rule]
https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Netflix.list,policy=PROXY,tag=Netflix,enabled=true
```

**[Surge](https://manual.nssurge.com/rules/ruleset.html)**

```ini
[Rule]
RULE-SET,https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Netflix.list,PROXY,update-interval=86400
```

**[Mihomo](https://wiki.metacubex.one/config/rule-providers/)**

```yaml
rule-providers:
  Netflix:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Netflix.yaml
    path: ./rules/Netflix.yaml
    interval: 86400
rules:
  - RULE-SET,Netflix,PROXY
```

## 更新与维护

[GitHub Actions](https://github.com/lge6/RulesHub/actions/workflows/update.yml) 每天 09:17 UTC 检查日期，以 2026-12-29 为起点每 72 小时拉取一次，跨月不重置。点击 **Run workflow** 可立即更新，不影响周期。GitHub 可能延迟或漏跑，公开仓库连续 60 天无活动时[可能停用定时任务](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)。

- 每次下载最多尝试 3 次。三端都通过格式、参数和内容一致性校验后才发布。只要规则不变，就保留原有文件和时间。遇到空文件、异常增减、错误行或不支持的语法，该组保留旧版，其他组照常提交。查看运行摘要可定位异常和数量变化。
- 在 [sources.toml](sources.toml) 复制一个配置段即可新增。段名决定文件名，`url` 指向 HTTPS 原文，`format` 为 `domain` 或 `classical`，`license` 标明来源许可。换源时一并核对这些字段。`enabled = false` 暂停并保留旧版，删除配置段将在下次更新时移除订阅文件。
- `limits` 限制主源去重后的条数。可选的 `[名称.ip]` 段指定 IP 补充源，格式可选 `cidr`、`ip-list`、`prefixes`、`microsoft365`，用 `ipv4` 和 `ipv6` 分别限制条数。仅停用 IP 补充时，在该段设置 `enabled = false`，下次更新会移除补充源贡献的规则，保留主源和自定义内容。
- 有 IP 补充源时，域名、IPv4、IPv6 分开检查。首次引入按配置范围校验，之后每类新增或删除超过该类旧条数的 `max_change`（默认 35%）时保留整组旧版。确认大幅变化合理后，可单独调整该组阈值再手动运行。
- 本地使用 Python 3.11+，无需安装第三方包。执行 `python3 -m unittest discover -s tests -v` 测试，`python3 update.py` 更新。请勿直接编辑 `rules/` 和自动生成的订阅表。

## 补充与排除

按需编辑 `custom/<规则集名>.toml`，更新程序不会改动这些文件。下面的 [WeChat.toml](custom/WeChat.toml) 示例添加两个域名规则，并移除一个 IP。

```toml
add = ["DOMAIN-SUFFIX,wx.qq.com", "DOMAIN,weixin110.qq.com"]
exclude = ["IP-CIDR,101.32.104.4/32"]
```

排除优先于上游和补充，按规范化后的类型与值精确删除，IP 忽略 `no-resolve`。如果某个域名仍被后缀规则覆盖，请在客户端把该域名的例外规则放在订阅之前。

支持 `DOMAIN`、`DOMAIN-SUFFIX`、`DOMAIN-KEYWORD`、`IP-CIDR` 和 `IP-CIDR6`，保留 IP 的 `no-resolve`。`domain` 源中，裸域名精确匹配，`+.` 包含根域和所有子域。正则、其他通配符、进程规则和额外策略参数会报错，不做近似转换。

自定义示例默认未启用。微信网页版及[二维码资源](https://meeting.tencent.com/support/topic/1929/)可补 `wx.qq.com` 后缀，[安全中心](https://weixin110.qq.com/)可补精确域名。[PlayStation.toml](custom/PlayStation.toml) 提供[中国官网入口](https://www.playstation.com.cn/)和[官方短链](https://play.st/PSPlusTerms)的首跳规则。

## 来源与许可

- 程序采用 [GPL-3.0](LICENSE)。除 WeChat 外的域名取自 [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的完整 `geo/geosite` 分类，保留[原项目许可](https://github.com/MetaCubeX/meta-rules-dat/blob/master/LICENSE)和 [v2fly 的 MIT 声明](licenses/MIT-v2fly.txt)。
- Netflix 和 Facebook 的 GeoIP 数据上游为 [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip#license)（CC BY-SA 4.0 和 GPL-3.0）。This product includes GeoLite2 data created by MaxMind, available from [MaxMind](https://www.maxmind.com).
- WeChat 中 [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/Wechat.list) 的内容保留 [CC BY-SA 4.0](licenses/CC-BY-SA-4.0.txt)，[NobyDa](https://github.com/NobyDa/Script/blob/master/LICENSE) 的网段保留 GPL-3.0。Apple 补充源保留 [sve1r 的 MIT 声明](licenses/MIT-sve1r.txt)。各厂商公布的端点数据遵循各自的使用条款。
- RulesHub 对源数据进行筛选、规范化、去重和格式转换，并合并自定义项。原文地址见文件头及 [来源配置](sources.toml)。感谢 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 提供 IP 来源、目录和订阅方式参考。
