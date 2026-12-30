"""Update RulesHub using only the Python 3.11+ standard library."""

import argparse
from datetime import UTC, date, datetime
from html import escape
from http.client import HTTPException
import os
from pathlib import Path
import re
import ssl
import sys
import time
import tomllib
from urllib.parse import urlsplit
from urllib.request import urlopen

from ip_sources import ip_rules
from rules import CLIENTS, customize, parse, render, verify

ROOT = Path(__file__).resolve().parent
EPOCH = date(2026, 12, 29)
MAX_BYTES = 4 * 1024 * 1024
BASE = "https://raw.githubusercontent.com/lge6/RulesHub/main/rules"
START, END = "<!-- subscriptions -->", "<!-- /subscriptions -->"


def due(today):
    return (today - EPOCH).days % 3 == 0


def download(url):
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None
            or any(c.isspace() for c in url) or parts.fragment):
        raise ValueError("无效的 HTTPS 上游地址")
    context = ssl.create_default_context()
    if sys.platform == "darwin" and not context.get_ca_certs():
        context.load_verify_locations("/etc/ssl/cert.pem")
    for attempt in range(3):
        try:
            with urlopen(url, timeout=15, context=context) as response:
                if response.status != 200 or urlsplit(response.url).scheme != "https":
                    raise OSError(f"上游响应异常 HTTP {response.status}")
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise ValueError("文件超过 4 MiB")
                size = response.headers.get("Content-Length")
                if size is not None and len(data) != int(size):
                    raise OSError("下载不完整")
                return data.decode("utf-8-sig")
        except (OSError, HTTPException) as exc:
            if attempt == 2:
                raise ValueError(f"下载失败（共 3 次）：{exc}") from exc
            time.sleep(2 ** attempt)


def load(path):
    with path.open("rb") as f:
        return tomllib.load(f)


def check_change(previous, result, limit, label):
    added, removed = len(result - previous), len(previous - result)
    if previous and max(added, removed) > len(previous) * limit:
        raise ValueError(f"{label}候选 +{added} / −{removed}，超过旧版的 {limit:.0%}")


def candidate(source, custom, previous):
    if source.keys() - {"url", "format", "license", "limits", "max_change", "enabled", "ip"}:
        raise ValueError("未知的来源配置项")
    if source["format"] not in ("domain", "classical"):
        raise ValueError("只支持 domain 或 classical 输入")
    if not re.fullmatch(r"[A-Za-z0-9.+-]+", source["license"]):
        raise ValueError("请指定许可证标识")
    low, high = source["limits"]
    limit = source.get("max_change", 0.35)
    if not (type(low) is type(high) is int and 1 <= low <= high
            and type(limit) in (int, float) and 0 < limit < float("inf")):
        raise ValueError("数量保护阈值无效")
    upstream = parse(download(source["url"]).splitlines(), source["format"])
    if not low <= len(upstream) <= high:
        raise ValueError(f"上游去重后 {len(upstream)} 条，预期限于 {low}–{high} 条")
    if "ip" in source:
        try:
            upstream.update(ip_rules(source["ip"], download))
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"IP 补充源异常：{exc}") from exc
    result = customize(upstream, custom)
    if not result:
        raise ValueError("合并和排除后为空")
    if "ip" in source:
        # A new family starts with its configured bounds. Later updates also
        # compare each family independently so a large feed cannot mask loss.
        for prefix, label in (("DOMAIN", "域名"), ("IP-CIDR,", "IPv4"), ("IP-CIDR6,", "IPv6")):
            if prefix != "DOMAIN" and not source["ip"].get("enabled", True):
                continue
            check_change({r for r in previous if r.startswith(prefix)},
                         {r for r in result if r.startswith(prefix)}, limit, label)
    else:
        check_change(previous, result, limit, "")
    return result


def paths(root, name):
    return {c: root / "rules" / c / f"{name}.{ext}" for c, ext in CLIENTS.items()}


def generate(name, root, source, previous, now):
    path = root / "custom" / f"{name}.toml"
    new = candidate(source, load(path) if path.exists() else {}, previous)
    if new == previous:
        return None
    output = {c: render(c, new, source, now) for c in CLIENTS}
    checked, stamp = verify(output)
    if checked != new:
        raise ValueError("转换前后规则不一致")
    return output, checked, stamp


def subscription(name, rules, stamp):
    count = len(rules)
    links = [f"[{count:,}]({BASE}/{c}/{name}.{ext})" for c, ext in CLIENTS.items()]
    ips = " / ".join(str(sum(r.startswith(k) for r in rules)) for k in ("IP-CIDR,", "IP-CIDR6,"))
    return "| " + " | ".join([name, *links, ips, str(stamp)]) + " |"


def readme(text, rows):
    before, start, rest = text.partition(START)
    _, end, after = rest.partition(END)
    if not start or not end:
        raise ValueError("README 缺少订阅表格标记")
    table = ["| 规则集 | Loon | Surge | Mihomo | IPv4 / IPv6 | 内容更新（UTC） |",
             "| --- | ---: | ---: | ---: | ---: | --- |", *rows]
    return before + start + "\n\n" + "\n".join(table) + "\n\n" + end + after


def report(lines):
    text = "\n".join(lines) + "\n"
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text + "\n")


def run(root, now, scheduled=False):
    config = load(root / "sources.toml")
    if (not config or not all(isinstance(s, dict) for s in config.values())
            or len({k.lower() for k in config}) != len(config)):
        raise ValueError("来源配置为空、结构无效或名称重复")
    if not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", k) for k in config):
        raise ValueError("规则集名称只允许字母、数字、下划线和连字符")
    skip = scheduled and not due(now.date())
    summary = ["## " + ("未到 72 小时更新日，未拉取上游" if skip else "分流规则更新"),
               "", "| 规则集 | 状态 | 更新前 | 更新后 | 新增 | 删除 | 异常 |",
               "| --- | --- | ---: | ---: | ---: | ---: | --- |"]
    changes, rows = {}, []
    doc = root / "README.md"
    original = doc.read_text(encoding="utf-8")
    retired = {p.stem for p in (root / "rules/Loon").glob("*.list")} - config.keys()
    failed = False
    for name in [*config, *sorted(retired)]:
        files = paths(root, name)
        try:
            existing = {c: p.read_text(encoding="utf-8") for c, p in files.items() if p.exists()}
            previous, stamp = verify(existing) if existing else (set(), None)
        except (ValueError, OSError) as exc:
            failed = True
            rows.extend(s for s in original.splitlines() if s.startswith(f"| {name} |"))
            summary.append(f"| {name} | 旧版异常 | ? | ? | 0 | 0 | {escape(str(exc))} |")
            continue
        current, error = previous, ""
        source = config.get(name, {})
        try:
            if type(source.get("enabled", True)) is not bool:
                raise ValueError("来源配置或 enabled 无效")
            if not source.get("enabled", True):
                status = "已暂停"
            elif skip:
                status = "未到期"
            elif name in retired:
                changes.update(dict.fromkeys(files.values()))
                current, status = set(), "移除"
            else:
                result = generate(name, root, source, previous, now)
                if result is None:
                    status = "无变化"
                else:
                    output, current, stamp = result
                    changes.update({files[c]: text for c, text in output.items()})
                    status = "更新" if previous else "首次生成"
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            failed = True
            status = "保留旧版" if previous else "未发布"
            error = escape(str(exc)).replace("|", "／").replace("\n", " ")
        if current:
            rows.append(subscription(name, current, stamp))
        summary.append(f"| {name} | {status} | {len(previous)} | {len(current)} | "
                       f"{len(current - previous)} | {len(previous - current)} | {error} |")

    if changes:
        changes[doc] = readme(original, rows)
        # All validation precedes local writes. Actions publishes one Git commit.
        for path, text in changes.items():
            if text is None:
                path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")
    report(summary)
    return 2 if failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scheduled", action="store_true", help="仅在固定 UTC 更新日拉取")
    args = parser.parse_args()
    sys.exit(run(ROOT, datetime.now(UTC), args.scheduled))
