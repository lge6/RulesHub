"""The portable subset of Loon, Surge and Mihomo Classical rules."""

from collections import Counter
from datetime import datetime
from ipaddress import ip_network
import re

CLIENTS = {"Loon": "list", "Surge": "list", "Mihomo": "yaml"}
STAMP = "# UPDATED: %Y-%m-%d %H:%M:%S UTC"
COUNT_TYPES = ("DOMAIN", "DOMAIN-KEYWORD", "DOMAIN-SUFFIX", "IP-CIDR", "IP-CIDR6", "USER-AGENT")
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def normalize(line, mode="classical"):
    """Return a canonical policy-free rule. Never broaden a wildcard or a regex."""
    if mode == "domain":
        if line.startswith("+."):
            line = "DOMAIN-SUFFIX," + line[2:]
        elif "." in line and "," not in line:
            line = "DOMAIN," + line
        else:
            raise ValueError("不支持的域名列表格式")
    fields = [s.strip().lower() for s in line.split(",")]
    if len(fields) < 2 or not fields[1]:
        raise ValueError("规则缺少类型或内容")
    kind, value, *options = fields
    kind = kind.upper()
    if kind in ("IP-CIDR", "IP-CIDR6"):
        if options not in ([], ["no-resolve"]):
            raise ValueError("IP 规则仅支持 no-resolve，不允许绑定策略")
        if not re.fullmatch(r"[0-9a-f:.]+/[0-9]{1,3}", value):
            raise ValueError("无效的 CIDR")
        network = ip_network(value, strict=True)
        if network.version != (4 if kind == "IP-CIDR" else 6):
            raise ValueError("IP 版本与规则类型不符")
        value = str(network)
    elif kind in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"):
        if options:
            raise ValueError("域名规则不接受策略或附加参数")
        if kind == "DOMAIN-KEYWORD":
            if not re.fullmatch(r"[a-z0-9_.-]+", value):
                raise ValueError("无效或不支持的域名关键词")
        else:
            value = value.removesuffix(".")
            if (len(value) > 253 or value.split(".")[-1].isdigit()
                    or not all(LABEL.fullmatch(s) for s in value.split("."))):
                raise ValueError("无效域名或不支持的通配符、正则表达式")
    else:
        raise ValueError(f"三端共同格式不支持 {kind[:50]}")
    return ",".join([kind, value, *options])


def parse(lines, mode="classical"):
    result = set()
    for number, raw in enumerate(lines, 1):
        if not isinstance(raw, str):
            raise ValueError(f"第 {number} 条应为字符串")
        line = raw.partition("#")[0].strip()
        if not line or line.startswith((";", "//")):
            continue
        try:
            result.add(normalize(line, mode))
        except ValueError as exc:
            raise ValueError(f"第 {number} 行 {line[:80]!r}：{exc}") from exc
    return result


def customize(upstream, custom):
    if custom.keys() - {"add", "exclude"} or not all(isinstance(v, list) for v in custom.values()):
        raise ValueError("自定义文件仅接受 add 和 exclude 数组")
    additions = parse(custom.get("add", []))
    excludes = {r.removesuffix(",no-resolve") for r in parse(custom.get("exclude", []))}
    return {r for r in upstream | additions if r.removesuffix(",no-resolve") not in excludes}


def statistics(rules):
    counts = Counter(rule.partition(",")[0] for rule in rules)
    return [f"# {kind}: {counts[kind]}" for kind in COUNT_TYPES] + [f"# TOTAL: {len(rules)}"]


def render(client, rules, source, now):
    lines = [now.strftime(STAMP), *statistics(rules), f"# {source['license']} | {source['url']}"]
    ip = source.get("ip")
    if ip and ip.get("enabled", True):
        lines.append(f"# IP source: {ip['label']} | {ip['url']}")
        if "exclude_url" in ip:
            lines.append(f"# IP exclusion: {ip['exclude_url']}")
    if client == "Mihomo":
        lines.append("payload:")
        lines.extend(f"  - '{r}'" for r in sorted(rules))
    else:
        lines.extend(sorted(rules))
    return "\n".join(lines) + "\n"


def validate(client, text):
    """Re-read the exact supported syntax, including the quoted YAML subset."""
    lines = text.splitlines()
    # Timestamp, per-type counts, total, then the upstream attribution.
    attribution = len(COUNT_TYPES) + 2
    if len(lines) <= attribution + 1 or not lines[attribution].startswith("# "):
        raise ValueError(f"{client} 缺少文件头或内容")
    stamp = datetime.strptime(lines[0], STAMP)
    body = lines[attribution + 1:]
    if body[0].startswith("# IP source: "):
        body = body[1:]
        if body and body[0].startswith("# IP exclusion: "):
            body = body[1:]
    if not body:
        raise ValueError(f"{client} 文件缺少规则正文")
    if client == "Mihomo":
        if body[0] != "payload:" or not all(re.fullmatch(r"  - '[^']+'", s) for s in body[1:]):
            raise ValueError("Mihomo Classical YAML 格式无效")
        body = [s[5:-1] for s in body[1:]]
    rules = parse(body)
    if not rules or sorted(rules) != body:
        raise ValueError(f"{client} 输出为空、重复或格式不规范")
    if lines[1:attribution] != statistics(rules):
        raise ValueError(f"{client} 文件头分类统计或总数与正文不符")
    return rules, stamp


def verify(files):
    if set(files) != set(CLIENTS):
        raise ValueError("缺少客户端文件")
    results = [validate(client, text) for client, text in files.items()]
    if any(item != results[0] for item in results):
        raise ValueError("三端规则内容或更新时间不一致")
    return results[0]
