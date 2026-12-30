import json
import unittest

from ip_sources import ip_rules


def feed(fmt, raw, **options):
    spec = dict(url="main", format=fmt, ipv4=[0, 10], ipv6=[0, 10])
    if "cloud" in options:
        excluded = options.pop("cloud")
        spec.update(exclude_url="cloud", exclude_limits=[1, 10])
    else:
        excluded = None
    return ip_rules({**spec, **options}, {"main": raw, "cloud": excluded}.__getitem__)


def prefixes(*values, token="1"):
    rows = [{("ipv6Prefix" if ":" in value else "ipv4Prefix"): value} for value in values]
    return json.dumps({"syncToken": token, "prefixes": rows})


class IPSourceTests(unittest.TestCase):
    def test_cidr_canonical_and_public(self):
        raw = "# source\n8.8.8.0/24\n8.8.8.0/24\n2A03:2880::/32"
        self.assertEqual(feed("cidr", raw), {"IP-CIDR,8.8.8.0/24,no-resolve",
                                             "IP-CIDR6,2a03:2880::/32,no-resolve"})
        for invalid in ("<html>", "8.8.8.8", "8.8.8.8/24", "8.8.8.0/24,DIRECT",
                        "0.0.0.0/0", "10.0.0.0/8", "224.0.0.0/8", "2000::/3", "fc00::/8"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                feed("cidr", raw + "\n" + invalid)

    def test_mixed_lists_keep_only_networks_and_remove_known_policy(self):
        raw = ("host,apple.com,Apple\nhost-wildcard,*.example.com,Apple\n"
               "ip-cidr,17.0.0.0/8,Apple\nip6-cidr,2620:149::/32,Apple")
        self.assertEqual(feed("ip-list", raw, policy="Apple"),
                         {"IP-CIDR,17.0.0.0/8,no-resolve", "IP-CIDR6,2620:149::/32,no-resolve"})
        for invalid in ("ip-cidr,17.0.0.0/8,REJECT", "ip-cidr,2620:149::/32,Apple",
                        "ip-cidr6,17.0.0.0/8", "IP-ASN,12345"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                feed("ip-list", raw + "\n" + invalid, policy="Apple")

    def test_only_known_bad_cidrs_are_skipped(self):
        bad = "240e:95c:3003:14::/60"
        raw = (f"USER-AGENT,WeChat*\nDOMAIN-KEYWORD,101.32.104.\nIP-CIDR6,{bad},no-resolve\n"
               "IP-CIDR6,2408:80f1:21::/48,no-resolve")
        self.assertEqual(feed("ip-list", raw, skip_cidrs=[bad]),
                         {"IP-CIDR6,2408:80f1:21::/48,no-resolve"})
        with self.assertRaises(ValueError):
            feed("ip-list", raw.replace(":14:", ":15:"), skip_cidrs=[bad])

    def test_office_endpoint_categories_and_dedup(self):
        data = [{"category": "Optimize", "ips": ["13.107.6.152/31"]},
                {"category": "Allow", "ips": ["13.107.6.152/31", "2603:1006::/36"]},
                {"category": "Default", "ips": ["8.8.8.8/32"]}]
        self.assertEqual(feed("microsoft365", json.dumps(data)),
                         {"IP-CIDR,13.107.6.152/31,no-resolve", "IP-CIDR6,2603:1006::/36,no-resolve"})
        for bad in ({"category": "New"}, {"category": "Allow", "ips": "1.1.1.1/32"}):
            with self.assertRaises(ValueError):
                feed("microsoft365", json.dumps([*data, bad]))

    def test_voice_json_and_invalid_prefixes(self):
        raw = '{"prefixes":[{"ipv4Prefix":"102.37.57.54/32"}]}'
        self.assertEqual(feed("prefixes", raw), {"IP-CIDR,102.37.57.54/32,no-resolve"})
        for bad in ("", "[]", '[{}]', '[{"ipv6Prefix":"8.8.8.8/32"}]',
                    '[{"ipv4Prefix":"8.8.8.8/32","ipv6Prefix":"2607:fb10::/32"}]'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                feed("prefixes", '{"prefixes":' + bad + '}')

    def test_google_excludes_both_families_by_address_not_string(self):
        main = prefixes("8.8.8.0/24", "8.8.4.0/24", "2001:4860::/32")
        cloud = prefixes("8.8.8.128/25", "8.8.4.0/24", "2001:4860:8000::/33")
        self.assertEqual(feed("prefixes", main, cloud=cloud),
                         {"IP-CIDR,8.8.8.0/25,no-resolve", "IP-CIDR6,2001:4860::/33,no-resolve"})
        for bad in ("", prefixes(), prefixes("8.8.8.128/25", token="2"),
                    prefixes("1.1.1.1/32"), main):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                feed("prefixes", main, cloud=bad)
        with self.assertRaises(ValueError):
            feed("prefixes", main, cloud=cloud, exclude_limits=[4, 10])
