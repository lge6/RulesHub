from datetime import datetime
from ipaddress import ip_address, ip_network
import unittest

from rules import CLIENTS, customize, parse, render, validate, verify


def matches(rules, target):
    for line in rules:
        kind, value, *_ = line.split(",")
        if kind == "DOMAIN" and target == value:
            return True
        if kind == "DOMAIN-SUFFIX" and (target == value or target.endswith("." + value)):
            return True
        if kind == "DOMAIN-KEYWORD" and value in target:
            return True
        if kind.startswith("IP-"):
            try:
                if ip_address(target) in ip_network(value):
                    return True
            except ValueError:
                pass
    return False


class RuleTests(unittest.TestCase):
    def test_domain_list(self):
        self.assertEqual(parse(["+.PlayStation", "X.Example.", "x.example", "# a", " // b", "",
                                "+.Test.Example # inline", "; comment"], "domain"),
                         {"DOMAIN-SUFFIX,playstation", "DOMAIN,x.example", "DOMAIN-SUFFIX,test.example"})

    def test_reject_unsupported_or_unsafe(self):
        for line in ["DOMAIN,*", "DOMAIN-SUFFIX,.example", "DOMAIN,foo..bar", "DOMAIN,foo,Proxy",
                     "IP-CIDR,192.0.2.1/24", "IP-CIDR6,10.0.0.1/32", "IP-CIDR,::/0",
                     "IP-CIDR,1.2.3.4/32,REJECT", "IP-CIDR,1.2.3.4", "DOMAIN-KEYWORD,ab'cd",
                     "PROCESS-NAME,Test", "USER-AGENT,Apple*", "DOMAIN-REGEX,.*", "MATCH,DIRECT", "DOMAIN,"]:
            with self.subTest(line=line), self.assertRaises(ValueError):
                parse([line])
        for line in ["*.example.com", ".x.y", "regexp:^abc", "404", "<html>", "DOMAIN,x.y"]:
            with self.subTest(line=line), self.assertRaises(ValueError):
                parse([line], "domain")

    def test_custom_precedence(self):
        original = {"IP-CIDR,192.0.2.1/32,no-resolve", "DOMAIN-SUFFIX,example.com"}
        result = customize(original, {
            "add": ["DOMAIN,example.com", "domain, X.org", "domain,example.COM", "DOMAIN-SUFFIX,EXAMPLE.com"],
            "exclude": ["DOMAIN,X.org", "ip-cidr,192.0.2.1/32", "DOMAIN-SUFFIX,example.com"],
        })
        self.assertEqual(result, {"DOMAIN,example.com"})
        self.assertEqual(len(original), 2)

    def test_header_counts_final_rules_on_all_clients(self):
        upstream = parse(["DOMAIN,x.example", "DOMAIN,y.example", "DOMAIN-SUFFIX,a.example",
                          "IP-CIDR,192.0.2.1/32,no-resolve", "IP-CIDR6,2001:db8::/32"])
        rules = customize(upstream, {"add": ["DOMAIN-KEYWORD,cloud", "DOMAIN,x.example",
                                             "DOMAIN-SUFFIX,b.example"],
                                     "exclude": ["DOMAIN,y.example"]})
        expected = [
            "# UPDATED: 2026-12-29 09:02:05 UTC",
            "# DOMAIN: 1", "# DOMAIN-KEYWORD: 1", "# DOMAIN-SUFFIX: 2",
            "# IP-CIDR: 1", "# IP-CIDR6: 1", "# USER-AGENT: 0", "# TOTAL: 6",
            "# MIT | https://a.example",
        ]
        now = datetime(2026, 12, 29, 9, 2, 5)
        for client in CLIENTS:
            text = render(client, rules, {"license": "MIT", "url": "https://a.example"}, now)
            self.assertEqual(text.splitlines()[:len(expected)], expected)
            self.assertEqual(validate(client, text), (rules, now))
            for line in expected[1:-1]:
                with self.subTest(client=client, field=line), self.assertRaises(ValueError):
                    validate(client, text.replace(line, line + "9"))

    def test_portable_matches(self):
        expected = parse(["+.netflix.com", "fbcdn-a.akamaihd.net", "+.playstation"], "domain")
        expected |= parse(["DOMAIN-KEYWORD,cloud", "IP-CIDR,101.32.104.4/32,NO-RESOLVE",
                           "IP-CIDR6,2001:0db8::/32,no-resolve"])
        self.assertIn("IP-CIDR6,2001:db8::/32,no-resolve", expected)
        files = {c: render(c, expected, {"license": "MIT", "url": "https://a.example"},
                           datetime(2026, 1, 1)) for c in CLIENTS}
        self.assertEqual(verify(files)[0], expected)
        for client, text in files.items():
            rules = validate(client, text)[0]
            for target in ["netflix.com", "a.b.netflix.com", "fbcdn-a.akamaihd.net", "a.playstation",
                           "mycloud.test", "101.32.104.4", "2001:db8::9"]:
                self.assertTrue(matches(rules, target), (client, target))
            for target in ["nonetflix.com", "x.fbcdn-a.akamaihd.net", "a.playstation.net",
                           "101.32.104.5", "2001:db9::1"]:
                self.assertFalse(matches(rules, target), (client, target))
        with self.assertRaises(ValueError):
            validate("Mihomo", files["Mihomo"].replace("payload:", "rules:"))
        files["Surge"] = files["Surge"].replace("netflix.com", "netflix.net")
        with self.assertRaises(ValueError):
            verify(files)
