from contextlib import redirect_stdout
from datetime import UTC, date, datetime, timedelta
from io import StringIO
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, MagicMock

import update

NOW = datetime(2026, 12, 29, 9, 17, tzinfo=UTC)
BASE = "+.one.test\n+.two.test\n+.three.test\n+.four.test\n+.five.test"
SOURCE = """
[{name}]
url = "https://example.org/{name}"
license = "MIT"
format = "domain"
limits = [3, 8]
"""


class ScheduleAndNetworkTests(unittest.TestCase):
    def test_72h_across_months_years_and_leap_day(self):
        dates = [date(2026, 12, 29) + timedelta(days=i) for i in range(1100)]
        self.assertEqual(list(filter(update.due, dates)), dates[::3])

    def test_invalid_link(self):
        for url in ["", "http://example.org", "https:///missing", "file:///dev/null", "https://a b/setup"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                update.download(url)

    @patch("update.time.sleep")
    @patch("update.urlopen")
    def test_retry_and_content_length(self, fetch, sleep):
        response = MagicMock(status=200, url="https://a.example/")
        response.headers = {"Content-Length": "5"}
        response.read.side_effect = [b"x", b"\xef\xbb\xbfOK"]
        success = MagicMock()
        success.__enter__.return_value = response
        fetch.side_effect = [TimeoutError(), success, success]
        self.assertEqual(update.download(response.url), "OK")
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    @patch("update.time.sleep")
    @patch("update.urlopen", side_effect=OSError("offline"))
    def test_retry_exhausted(self, fetch, sleep):
        with self.assertRaisesRegex(ValueError, "3 次"):
            update.download("https://a.example/")
        self.assertEqual(fetch.call_count, 3)


class UpdateTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.doc = self.root / "README.md"
        self.doc.write_text(f"intro\n{update.START}\n{update.END}\ntail\n")
        self.cfg = self.root / "sources.toml"
        self.cfg.write_text(SOURCE.format(name="First") + SOURCE.format(name="Second"))
        self.data = {"First": BASE, "Second": BASE}
        self.assertEqual(self.execute(), 0)

    def execute(self, now=NOW, scheduled=False):
        def fetch(url):
            content = self.data[url.rsplit("/", 1)[1]]
            if isinstance(content, Exception):
                raise content
            return content

        summary = self.root / "summary"
        with (patch.object(update, "download", side_effect=fetch) as self.fetch,
              patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary)}),
              redirect_stdout(StringIO()) as log):
            code = update.run(self.root, now, scheduled)
        self.log = log.getvalue().strip()
        self.assertIn(self.log, summary.read_text())
        return code

    def files(self, key):
        return {c: p.read_bytes() for c, p in update.paths(self.root, key).items()}

    def test_order_comments_dedup_and_no_timestamp_churn(self):
        before = self.files("First"), self.files("Second"), self.doc.read_bytes()
        self.data["First"] = "\n".join(reversed(BASE.splitlines())) + "\n# changed\n+.ONE.test"
        self.assertEqual(self.execute(NOW + timedelta(days=7)), 0)
        self.assertEqual(before, (self.files("First"), self.files("Second"), self.doc.read_bytes()))
        self.assertIn("无变化 | 5 | 5 | 0 | 0", self.log)

    def test_skip_and_manual_override(self):
        off_day = NOW + timedelta(days=1)
        self.assertEqual(self.execute(off_day, scheduled=True), 0)
        self.fetch.assert_not_called()
        self.assertEqual(self.execute(off_day), 0)
        self.assertEqual(self.fetch.call_count, 2)
        self.assertEqual(self.execute(NOW + timedelta(days=3), scheduled=True), 0)
        self.assertEqual(self.fetch.call_count, 2)

    def test_bad_source_does_not_block_other_updates(self):
        before = self.files("First")
        for i, bad in enumerate([OSError("offline"), "", "# empty", "<html>", BASE + "\n*.bad.example",
                                 "+.one.test", BASE + "\n+.six.test\n+.seven.test",
                                 BASE.split("\n+.four")[0], BASE.replace("test", "invalid")]):
            with self.subTest(bad=bad):
                self.data.update(First=bad, Second=BASE + f"\n+.extra{i}.test")
                self.assertEqual(self.execute(NOW + timedelta(days=i+1)), 2)
                self.assertEqual(before, self.files("First"))
                for body in self.files("Second").values():
                    self.assertIn(f"extra{i}.test".encode(), body)
                self.assertIn("保留旧版 | 5 | 5 | 0 | 0", self.log)
                self.assertIn("Second | 更新", self.log)
                self.assertIn("2026-12-29 09:17:00", self.doc.read_text())

    def test_one_broken_client_vetoes_entire_set(self):
        before = self.files("First")
        self.data["First"] += "\n+.six.test"
        real = update.render

        def broken(client, *args):
            text = real(client, *args)
            return text.replace("payload:", "rules:") if client == "Mihomo" else text

        with patch.object(update, "render", side_effect=broken):
            self.assertEqual(self.execute(), 2)
        self.assertEqual(before, self.files("First"))
        self.assertIn("Mihomo", self.log)

    def test_incorrect_statistics_block_publication(self):
        before = self.files("First"), self.doc.read_bytes()
        self.data["First"] += "\n+.six.test"
        real = update.render

        def broken(client, *args):
            text = real(client, *args)
            return text.replace("# TOTAL: 6", "# TOTAL: 5") if client == "Loon" else text

        with patch.object(update, "render", side_effect=broken):
            self.assertEqual(self.execute(), 2)
        self.assertIn("Loon 文件头分类统计", self.log)
        self.assertEqual(before, (self.files("First"), self.doc.read_bytes()))

    def test_missing_prior_file_is_isolated(self):
        update.paths(self.root, "First")["Mihomo"].unlink()
        row = next(s for s in self.doc.read_text().splitlines() if s.startswith("| First |"))
        self.data["Second"] += "\n+.six.test"
        self.assertEqual(self.execute(), 2)
        self.assertIn("旧版异常", self.log)
        self.assertIn(row, self.doc.read_text())
        self.assertIn(b"six.test", self.files("Second")["Surge"])

    def test_failed_first_download_does_not_publish(self):
        self.cfg.write_text(self.cfg.read_text() + SOURCE.format(name="Third"))
        self.data["Third"] = ""
        self.assertEqual(self.execute(), 2)
        self.assertIn("未发布", self.log)
        self.assertFalse(any(p.exists() for p in update.paths(self.root, "Third").values()))
        self.assertNotIn("Third", self.doc.read_text())

    def test_empty_config_cannot_remove_subscriptions(self):
        self.cfg.write_text("")
        before = self.files("First"), self.files("Second")
        with self.assertRaises(ValueError):
            self.execute()
        self.assertEqual(before, (self.files("First"), self.files("Second")))

    def test_custom_and_readme(self):
        path = self.root / "custom/First.toml"
        path.parent.mkdir()
        custom = 'add = ["DOMAIN,extra.test", "DOMAIN-SUFFIX,two.test"]\nexclude = ["DOMAIN-SUFFIX,two.test"]'
        path.write_text(custom)
        self.assertEqual(self.execute(NOW + timedelta(days=1)), 0)
        self.assertEqual(path.read_text(), custom)
        self.assertIn("更新 | 5 | 5 | 1 | 1", self.log)
        for c, text in self.files("First").items():
            self.assertTrue(text.startswith(b"# UPDATED: 2026-12-30 09:17:00 UTC\n"))
            self.assertIn(b"# DOMAIN-SUFFIX: 4\n", text)
            self.assertIn(b"# TOTAL: 5\n", text)
            self.assertIn(b"DOMAIN,extra.test", text)
            self.assertNotIn(b"two.test", text)
            self.assertIn(b"two.test", self.files("Second")[c])
            link = f"[5]({update.BASE}/{c}/First.{update.CLIENTS[c]})"
            self.assertEqual(self.doc.read_text().count(link), 1)
        self.assertEqual(self.doc.read_text().count("2026-12-30 09:17:00"), 1)

    def test_pause_add_remove_and_switch(self):
        old = self.files("First")
        self.cfg.write_text(SOURCE.format(name="First") + "enabled = false\n" + SOURCE.format(name="Third"))
        self.data["Third"] = BASE
        self.assertEqual(self.execute(), 0)
        self.fetch.assert_called_once_with("https://example.org/Third")
        self.assertEqual(old, self.files("First"))
        self.assertNotIn("Second", self.doc.read_text())
        self.assertFalse(any(p.exists() for p in update.paths(self.root, "Second").values()))
        self.assertEqual(len(self.files("Third")), 3)
        self.cfg.write_text(self.cfg.read_text().replace("/Third", "/New"))
        self.data["New"] = BASE + "\n+.added.test"
        self.assertEqual(self.execute(), 0)
        self.assertIn(b"added.test", self.files("Third")["Loon"])

    def add_ips(self):
        self.cfg.write_text(self.cfg.read_text() + """
[First.ip]
url = "https://example.org/IP"
format = "cidr"
label = "Addresses"
ipv4 = [2, 6]
ipv6 = [1, 3]
""")
        self.data["IP"] = "8.8.8.0/24\n1.1.1.1/32\n8.8.4.0/24\n2001:4860::/32"
        self.assertEqual(self.execute(NOW + timedelta(days=1)), 0)
        self.assertIn("First | 更新 | 5 | 9 | 4 | 0", self.log)

    def test_ip_merge_statistics_and_stability(self):
        self.add_ips()
        old, doc = self.files("First"), self.doc.read_bytes()
        for text in old.values():
            self.assertIn(b"# IP-CIDR: 3\n# IP-CIDR6: 1\n", text)
            self.assertIn(b"# TOTAL: 9\n", text)
            self.assertIn(b"# IP source: Addresses | https://example.org/IP\n", text)
            self.assertIn(b"IP-CIDR6,2001:4860::/32,no-resolve", text)
        self.assertIn(b"| 3 / 1 | 2026-12-30 09:17:00 |", doc)
        self.data["IP"] = "\n".join(reversed(self.data["IP"].splitlines())) + "\n1.1.1.1/32"
        self.assertEqual(self.execute(NOW + timedelta(days=2)), 0)
        self.assertEqual((old, doc), (self.files("First"), self.doc.read_bytes()))

    def test_ip_failure_isolated_and_each_family_guarded(self):
        self.add_ips()
        before = self.files("First")
        good = self.data["IP"]
        for i, bad in enumerate([OSError("offline"), "", "<html>", "8.8.8.0/24",
                                 good.split("\n2001")[0], good + "\n8.8.8.1/24",
                                 good + "\n1.0.0.1/32\n1.0.0.2/32", good + "\n2607:fb10::/32"]):
            with self.subTest(bad=bad):
                self.data.update(IP=bad, First=BASE + "\n+.six.test", Second=BASE + f"\n+.ok{i}.test")
                self.assertEqual(self.execute(NOW + timedelta(days=i+2)), 2)
                self.assertEqual(before, self.files("First"))
                self.assertIn("保留旧版 | 9 | 9 | 0 | 0", self.log)
                self.assertIn("Second | 更新", self.log)
        self.data.update(IP=good, First=BASE + "\n+.six.test\n+.seven.test")
        self.assertEqual(self.execute(), 2)
        self.assertIn("域名候选", self.log)
        self.assertEqual(before, self.files("First"))

    def test_ip_custom_exclusion_and_disabling_supplement(self):
        self.add_ips()
        custom = self.root / "custom/First.toml"
        custom.parent.mkdir()
        text = ('add = ["IP-CIDR,8.8.8.0/24", "IP-CIDR,9.9.9.9/32,no-resolve"]\n'
                'exclude = ["IP-CIDR,8.8.8.0/24"]')
        custom.write_text(text)
        self.assertEqual(self.execute(), 0)
        for body in self.files("First").values():
            self.assertIn(b"9.9.9.9/32,no-resolve", body)
            self.assertNotIn(b"8.8.8.0/24", body)
        self.cfg.write_text(self.cfg.read_text() + "enabled = false\n")
        self.assertEqual(self.execute(), 0)
        self.assertEqual(self.fetch.call_count, 2)
        for body in self.files("First").values():
            self.assertNotIn(b"# IP source:", body)
            self.assertIn(b"# TOTAL: 6\n", body)
            self.assertIn(b"9.9.9.9/32,no-resolve", body)
        self.assertEqual(custom.read_text(), text)
