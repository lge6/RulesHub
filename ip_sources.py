"""Strict IP-only supplements. Domain and policy fields never enter the result."""

from ipaddress import collapse_addresses, ip_network
import json
import re


def network(value, version=None):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F:.]+/[0-9]{1,3}", value):
        raise ValueError(f"无效 CIDR：{str(value)[:70]}")
    net = ip_network(value, strict=True)
    if version and net.version != version:
        raise ValueError(f"IP 类型不符：{net}")
    if (not net.is_global or net.is_multicast
            or net.prefixlen < (8 if net.version == 4 else 19)):
        raise ValueError(f"非公网或范围过宽：{net}")
    return net


def text_networks(text, spec):
    skipped = set(spec.get("skip_cidrs", []))
    for raw in text.splitlines():
        line = raw.partition("#")[0].strip()
        if not line or line.startswith(("//", ";")):
            continue
        if spec["format"] == "cidr":
            yield network(line)
            continue
        kind, *args = [s.strip() for s in line.split(",")]
        kind = kind.upper()
        if kind in {"HOST", "HOST-SUFFIX", "HOST-KEYWORD", "HOST-WILDCARD",
                    "DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "USER-AGENT"}:
            continue
        if kind not in {"IP-CIDR", "IP-CIDR6", "IP6-CIDR"} or not args:
            raise ValueError(f"未知 IP 来源格式：{line[:80]}")
        value, *params = args
        if params and params != [spec.get("policy", "no-resolve")]:
            raise ValueError(f"IP 规则参数异常：{line[:80]}")
        if value.lower() in skipped:
            continue
        yield network(value, 4 if kind == "IP-CIDR" else 6)


def prefixes(data):
    rows = data["prefixes"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("prefixes 必须是非空数组")
    result = set()
    for row in rows:
        if not isinstance(row, dict) or ("ipv4Prefix" in row) == ("ipv6Prefix" in row):
            raise ValueError("prefixes 缺少唯一的 IPv4 或 IPv6 前缀")
        v = 4 if "ipv4Prefix" in row else 6
        result.add(network(row[f"ipv{v}Prefix"], v))
    return result


def subtract(ranges, exclusions):
    """Subtract whole address ranges, including subnets of a published prefix."""
    for version in (4, 6):
        remaining = list(collapse_addresses(n for n in ranges if n.version == version))
        for cut in collapse_addresses(n for n in exclusions if n.version == version):
            next_ranges = []
            for net in remaining:
                if not net.overlaps(cut):
                    next_ranges.append(net)
                elif cut.subnet_of(net):
                    next_ranges.extend(net.address_exclude(cut))
            remaining = next_ranges
        yield from collapse_addresses(remaining)


def office_networks(data):
    if not isinstance(data, list) or not data:
        raise ValueError("Microsoft 365 端点列表为空或无效")
    for row in data:
        if not isinstance(row, dict) or row.get("category") not in ("Allow", "Optimize", "Default"):
            raise ValueError("Microsoft 365 端点类别异常")
        if row["category"] == "Default":
            continue
        if not isinstance(row.get("ips", []), list):
            raise ValueError("Microsoft 365 ips 必须是数组")
        for value in row.get("ips", []):
            yield network(value)


def check_count(label, actual, limits):
    low, high = limits
    if not (type(low) is type(high) is int and 0 <= low <= actual <= high):
        raise ValueError(f"{label} 共 {actual} 条，预期限于 {low}–{high} 条")


def ip_rules(spec, download):
    if spec.keys() - {"url", "format", "label", "ipv4", "ipv6", "policy", "skip_cidrs",
                      "exclude_url", "exclude_limits", "enabled"}:
        raise ValueError("未知 IP 来源配置项")
    if type(spec.get("enabled", True)) is not bool:
        raise ValueError("IP 来源 enabled 无效")
    if not spec.get("enabled", True):
        return set()
    fmt = spec["format"]
    if "exclude_url" in spec and fmt != "prefixes":
        raise ValueError("仅 prefixes 格式支持 exclude_url")
    text = download(spec["url"])
    if fmt in ("cidr", "ip-list"):
        nets = set(text_networks(text, spec))
    elif fmt == "microsoft365":
        nets = set(office_networks(json.loads(text)))
    elif fmt == "prefixes":
        data = json.loads(text)
        nets = prefixes(data)
        if "exclude_url" in spec:
            other = json.loads(download(spec["exclude_url"]))
            if not data.get("syncToken") or data["syncToken"] != other["syncToken"]:
                raise ValueError("IP 与排除表的版本不一致")
            cuts = prefixes(other)
            check_count("排除网段", len(cuts), spec["exclude_limits"])
            if any(subtract(cuts, nets)):
                raise ValueError("排除网段超出 IP 主表范围")
            nets = set(subtract(nets, cuts))
    else:
        raise ValueError(f"未知 IP 来源格式：{fmt}")
    if not nets:
        raise ValueError("IP 来源没有有效网段")
    for v in (4, 6):
        check_count(f"IPv{v}", sum(n.version == v for n in nets), spec[f"ipv{v}"])
    return {f"{'IP-CIDR' if n.version == 4 else 'IP-CIDR6'},{n},no-resolve" for n in nets}
