# RulesHub

为 Loon、Surge 和 Mihomo 生成可直接订阅的分流规则。规则文件不绑定策略，Apple、Microsoft 和 Google 使用完整分类。

## 订阅

点击条数打开原始文件，复制链接即可订阅。每个规则集独立去重，三端的条数分别列出。时间只在规则内容变化时更新。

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

## 客户端配置

以下示例使用 Netflix。请将 `PROXY` 换成已有的策略名，并注意多组规则重叠时的匹配顺序。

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

在 `custom/<规则集名>.toml` 按需设置，更新程序只读这些文件。例如 [WeChat.toml](custom/WeChat.toml) 可写为

```toml
add = ["DOMAIN-SUFFIX,wx.qq.com", "DOMAIN,weixin110.qq.com"]
exclude = ["IP-CIDR,101.32.104.4/32"]
```

排除优先于上游和补充，按规范化后的类型与值精确删除，IP 忽略 `no-resolve`。删除单个域名无法在更宽的后缀中挖出例外，这种情况需要在客户端前置更具体的规则。

支持 `DOMAIN`、`DOMAIN-SUFFIX`、`DOMAIN-KEYWORD`、`IP-CIDR` 和 `IP-CIDR6`，保留 IP 的 `no-resolve`。`domain` 源中，裸域名精确匹配，`+.` 包含根域和所有子域。正则、其他通配符、进程规则和额外策略参数会报错，不做近似转换。

默认未开启补充。微信网页版及[二维码资源](https://meeting.tencent.com/support/topic/1929/)可补 `wx.qq.com` 后缀，[安全中心](https://weixin110.qq.com/)可补精确域名。[PlayStation.toml](custom/PlayStation.toml) 提供[中国官网入口](https://www.playstation.com.cn/)和[官方短链](https://play.st/PSPlusTerms)的首跳规则。

## 来源与许可

- 程序采用 [GPL-3.0](LICENSE)。除 WeChat 外的规则取自 [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的完整 `geo/geosite` 分类，保留[该项目许可](https://github.com/MetaCubeX/meta-rules-dat/blob/master/LICENSE)和上游 [v2fly/domain-list-community 的 MIT 声明](licenses/MIT-v2fly.txt)。
- WeChat 取自 [ACL4SSR/ACL4SSR 的 Wechat.list](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/Wechat.list)，转换后的规则仍按 [CC BY-SA 4.0](licenses/CC-BY-SA-4.0.txt) 共享。
- RulesHub 对源数据进行规范化、去重和格式转换，可能合并本仓库的自定义项。原文地址见文件头及 [来源配置](sources.toml)。感谢 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 提供目录和订阅方式的参考。
