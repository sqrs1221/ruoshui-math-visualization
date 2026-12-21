"""百集交互 HTML 的静态质检:数量、配置、场景注册与零外部依赖。

运行时逐集执行(参数默认/最小/最大值各跑 16 帧)由 Node 桩环境完成,
见 engine/html_assets/README.md 中的命令;本文件只做无依赖的静态核对。
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine" / "html_assets"))
from episodes_data import EP  # noqa: E402


class HtmlPagesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html_dir = ROOT / "html"
        cls.pages = {p.name: p.read_text(encoding="utf-8")
                     for p in cls.html_dir.glob("*.html")}

    def test_all_100_episodes_and_index_exist(self):
        expected = {f"EP{n:03d}.html" for n in range(1, 101)} | {"index.html"}
        self.assertEqual(set(self.pages), expected)

    def test_episode_config_matches_data(self):
        for n in range(1, 101):
            text = self.pages[f"EP{n:03d}.html"]
            m = re.search(r"window\.EP_CONFIG = (\{.*?\});", text, re.S)
            self.assertIsNotNone(m, f"EP{n:03d} 缺少 EP_CONFIG")
            cfg = json.loads(m.group(1))
            self.assertEqual(cfg["id"], f"EP{n:03d}")
            self.assertEqual(cfg["scene"], EP[n][0])
            label, pmin, pmax, pdef, pstep = EP[n][2]
            self.assertEqual(cfg["param"]["label"], label)
            self.assertLessEqual(pmin, pdef)
            self.assertLessEqual(pdef, pmax)
            self.assertGreater(pstep, 0)

    def test_scene_registered_in_page(self):
        for n in range(1, 101):
            text = self.pages[f"EP{n:03d}.html"]
            self.assertIn(EP[n][0] + "(", text, f"EP{n:03d} 场景未注册")

    def test_no_external_dependencies(self):
        # 唯一允许的外部资源是 KaTeX CDN(公式在线渲染,离线回退文本);
        # 其余外链只有页眉指向仓库本身的锚点
        for name, text in self.pages.items():
            for src in re.findall(r'<script[^>]+src="([^"]+)"', text):
                self.assertTrue(
                    src.startswith("https://cdn.jsdelivr.net/npm/katex@"),
                    f"{name} 非 KaTeX 外部脚本: {src}")
            self.assertNotRegex(text, r'@import|url\(\s*https?:')
            for url in re.findall(r'href="(https?://[^"]+)"', text):
                self.assertTrue(
                    "github.com/sqrs1221/ruoshui-math-visualization" in url
                    or url.startswith("https://cdn.jsdelivr.net/npm/katex@"),
                    f"{name} 未预期外链: {url}")
            if name != "index.html":
                self.assertIn('class="formula tex"', text, f"{name} 缺公式渲染位")
                self.assertIn("data-tex=", text, f"{name} 缺 LaTeX 源码")

    def test_index_links_every_episode(self):
        index = self.pages["index.html"]
        targets = re.findall(r'<a class="epcard" href="(EP[0-9]{3}\.html)(?:\?v=[a-zA-Z0-9]+)?"', index)
        self.assertEqual(targets, [f"EP{n:03d}.html" for n in range(1, 101)])

    def test_topic_navigation_has_ten_unique_targets(self):
        index = self.pages["index.html"]
        links = re.findall(r'href="#(decade[0-9]+)"', index)
        targets = re.findall(r'<section class="decade" id="(decade[0-9]+)"', index)
        self.assertEqual(links, [f"decade{n}" for n in range(1, 11)])
        self.assertEqual(targets, links)


if __name__ == "__main__":
    unittest.main()
