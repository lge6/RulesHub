# RulesHub

为 Loon、Surge 和 Mihomo 生成可直接订阅的分流规则。规则文件不绑定策略，Apple、Microsoft 和 Google 使用完整分类。

## 订阅

点击条数打开原始文件，复制链接即可订阅。文件头的 `UPDATED` 是规则内容最后变更的 UTC 时间。各类型条数与 `TOTAL` 按补充、排除和去重后的正文统计，空缺类型显示 0。

<!-- subscriptions -->

| 规则集 | Loon | Surge | Mihomo | 内容更新（UTC） |
| --- | ---: | ---: | ---: | --- |
| Netflix | [24](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Netflix.list) | [24](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Netflix.list) | [24](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Netflix.yaml) | 2026-12-29 09:02:05 |
| Meta | [556](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Meta.list) | [556](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Meta.list) | [556](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Meta.yaml) | 2026-12-29 09:02:05 |
| PlayStation | [5](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/PlayStation.list) | [5](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/PlayStation.list) | [5](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/PlayStation.yaml) | 2026-12-29 09:02:05 |
| Synology | [20](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Synology.list) | [20](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Synology.list) | [20](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Synology.yaml) | 2026-12-29 09:02:05 |
| Apple | [1,669](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Apple.list) | [1,669](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Apple.list) | [1,669](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Apple.yaml) | 2026-12-29 09:02:05 |
| Microsoft | [713](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Microsoft.list) | [713](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Microsoft.list) | [713](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Microsoft.yaml) | 2026-12-29 09:02:05 |
| Google | [983](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/Google.list) | [983](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/Google.list) | [983](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/Google.yaml) | 2026-12-29 09:02:05 |
| OpenAI | [29](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/OpenAI.list) | [29](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/OpenAI.list) | [29](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/OpenAI.yaml) | 2026-12-29 09:02:05 |
| WeChat | [21](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Loon/WeChat.list) | [21](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Surge/WeChat.list) | [21](https://raw.githubusercontent.com/lge6/RulesHub/main/rules/Mihomo/WeChat.yaml) | 2026-12-29 09:02:05 |

<!-- /subscriptions -->

八个 MetaCubeX 订阅使用完整的 [GeoSite 域名分类](https://github.com/MetaCubeX/meta-rules-dat/tree/meta/geo/geosite)，未合并另行发布的 [GeoIP 网段](https://github.com/MetaCubeX/meta-rules-dat/tree/meta/geo/geoip)。WeChat 同时包含域名和 IPv4。当前来源均无 `USER-AGENT` 规则，[Mihomo Classical](https://github.com/MetaCubeX/mihomo/blob/v1.19.36/rules/parser.go) 也不支持此类型，因此仅保留统计栏。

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
- `limits` 约束上游去重后的最少和最多条数。与已发布版相比，新增、删除任一项超过旧条数的 `max_change`（默认 35%）会拦截整组。确认大幅变化合理后，可单独调整该组阈值再手动运行。
- 本地使用 Python 3.11+，无需安装第三方包。执行 `python3 -m unittest discover -s tests -v` 测试，`python3 update.py` 更新。请勿直接编辑 `rules/` 和自动生成的订阅表。

## 补充与排除

按需编辑 `custom/<规则集名>.toml`，更新程序不会改动这些文件。下面的 [WeChat.toml](custom/WeChat.toml) 示例添加两个域名规则，并移除一个 IP。

```toml
add = ["DOMAIN-SUFFIX,wx.qq.com", "DOMAIN,weixin110.qq.com"]
exclude = ["IP-CIDR,101.32.104.4/32"]
```

排除优先于上游和补充，按规范化后的类型与值精确删除，IP 忽略 `no-resolve`。如果某个域名仍被后缀规则覆盖，请在客户端把该域名的例外规则放在订阅之前。

支持 `DOMAIN`、`DOMAIN-SUFFIX`、`DOMAIN-KEYWORD`、`IP-CIDR` 和 `IP-CIDR6`，保留 IP 的 `no-resolve`。`domain` 源中，裸域名精确匹配，`+.` 包含根域和所有子域。正则、其他通配符、进程规则和额外策略参数会报错，不做近似转换。

默认未开启补充。微信网页版及[二维码资源](https://meeting.tencent.com/support/topic/1929/)可补 `wx.qq.com` 后缀，[安全中心](https://weixin110.qq.com/)可补精确域名。[PlayStation.toml](custom/PlayStation.toml) 提供[中国官网入口](https://www.playstation.com.cn/)和[官方短链](https://play.st/PSPlusTerms)的首跳规则。

## 来源与许可

- 程序采用 [GPL-3.0](LICENSE)。除 WeChat 外的规则取自 [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的完整 `geo/geosite` 分类，保留[该项目许可](https://github.com/MetaCubeX/meta-rules-dat/blob/master/LICENSE)和上游 [v2fly/domain-list-community 的 MIT 声明](licenses/MIT-v2fly.txt)。
- WeChat 取自 [ACL4SSR/ACL4SSR 的 Wechat.list](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/Wechat.list)，转换后的规则仍按 [CC BY-SA 4.0](licenses/CC-BY-SA-4.0.txt) 共享。
- RulesHub 对源数据进行规范化、去重和格式转换，可能合并本仓库的自定义项。原文地址见文件头及 [来源配置](sources.toml)。感谢 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 提供目录和订阅方式的参考。
