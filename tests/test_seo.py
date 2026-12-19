"""Tests for tools/seo.py: python3 -m unittest discover -s tests"""
import json
import pathlib
import re
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import seo  # noqa: E402


def shop(i, city, lat=32.0, lon=34.8, **tags):
    return [f"n{i}", lat, lon, {"addr:city": city, **tags}]


def many(city, n, **kw):
    return [shop(i, city, amenity="pharmacy", name=f"P{i}", **kw) for i in range(n)]


class Normalise(unittest.TestCase):
    def test_tel_aviv_spellings_are_one_city(self):
        for raw in ("תל אביב - יפו", "תל אביב -יפו", "תל אביב-יפו", "תל אביב"):
            self.assertEqual(seo.normalise(raw), "תל אביב-יפו")

    def test_other_cities_are_untouched(self):
        self.assertEqual(seo.normalise(" חיפה "), "חיפה")


class Collect(unittest.TestCase):
    def test_counts_by_group_and_drops_foreign_and_unlisted_and_tiny_cities(self):
        shops = (many("חיפה", 25) + many("חיפה", 3, ) + [shop(900, "חיפה", amenity="fuel", name="F")]
                 + many("עמאן", 40) + many("חיפה", 5, lat=31.9, lon=35.9)  # outside Israel's box
                 + many("ערד", 5))                                         # fewer than 20 places
        got = seo.collect(shops)
        self.assertEqual(list(got), ["חיפה"])
        self.assertEqual(got["חיפה"]["n"], 29)
        self.assertEqual(got["חיפה"]["groups"]["pharmacy"]["n"], 28)
        self.assertEqual(got["חיפה"]["groups"]["fuel"]["n"], 1)

    def test_listed_rows_are_capped(self):
        got = seo.collect(many("חיפה", 40))
        self.assertEqual(len(got["חיפה"]["groups"]["pharmacy"]["rows"]), seo.PER_GROUP)


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = pathlib.Path(cls.tmp.name)
        data = d / "shops.json"
        shops = many("חיפה", 30) + many("ירושלים", 30, ) + [shop(5000, "חיפה", amenity="cafe", name='<b>x</b> "q"')]
        data.write_text(json.dumps({"updated": "2026-12-18T06:32:00Z", "shops": shops}), encoding="utf-8")
        cls.out = d / "out"
        seo.build(cls.out, data)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_a_page_per_city_and_language_plus_two_landings(self):
        for p in ("c/haifa", "ru/c/haifa", "en/c/haifa", "c/jerusalem", "ru", "en"):
            self.assertTrue((self.out / p / "index.html").is_file(), p)
        self.assertFalse((self.out / "index.html").exists(), "the Hebrew home page is the app itself")

    def test_hreflang_is_reciprocal_and_canonical_is_own_url(self):
        pages = {l: (self.out / seo.prefix(l) / "c/haifa/index.html").read_text(encoding="utf-8") for l in seo.LANGS}
        for lang, text in pages.items():
            self.assertIn(f'<link rel="canonical" href="{seo.city_url(lang, "haifa")}">', text)
            for other in seo.LANGS:
                self.assertIn(f'hreflang="{other}" href="{seo.city_url(other, "haifa")}"', text)

    def test_markup_is_escaped(self):
        text = (self.out / "c/haifa/index.html").read_text(encoding="utf-8")
        self.assertNotIn("<b>x</b>", text)
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", text)

    def test_json_ld_parses(self):
        text = (self.out / "ru/c/haifa/index.html").read_text(encoding="utf-8")
        block = re.search(r'<script type="application/ld\+json">(.*?)</script>', text, re.S).group(1)
        self.assertEqual(json.loads(block)["@type"], "BreadcrumbList")

    def test_sitemap_lists_every_page_with_alternates(self):
        xml = (self.out / "sitemap.xml").read_text(encoding="utf-8")
        locs = re.findall(r"<loc>([^<]+)</loc>", xml)
        self.assertEqual(len(locs), 3 + 2 * 3)  # 3 home pages + 2 cities x 3 languages
        self.assertEqual(len(locs), len(set(locs)))
        self.assertIn("<lastmod>2026-12-18</lastmod>", xml)
        self.assertIn('hreflang="x-default"', xml)

    def test_map_link_carries_language_and_position(self):
        text = (self.out / "en/c/haifa/index.html").read_text(encoding="utf-8")
        self.assertRegex(text, r'href="/\?lang=en#32\.0,34\.8,14"')


class StaticFiles(unittest.TestCase):
    def test_every_city_has_unique_slug_and_three_names(self):
        slugs = [v[0] for v in seo.CITIES.values()]
        self.assertEqual(len(slugs), len(set(slugs)))
        for v in seo.CITIES.values():
            self.assertRegex(v[0], r"^[a-z-]+$")
            self.assertTrue(v[1] and v[2])

    def test_index_html_links_only_to_existing_city_slugs(self):
        text = (ROOT / "index.html").read_text(encoding="utf-8")
        slugs = {v[0] for v in seo.CITIES.values()}
        linked = re.findall(r'href="c/([a-z-]+)/"', text)
        self.assertTrue(linked)
        self.assertLessEqual(set(linked), slugs)

    def test_index_html_has_canonical_and_alternates_matching_the_generated_homes(self):
        text = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('<link rel="canonical" href="https://betahopen.app/">', text)
        for lang in seo.LANGS:
            self.assertIn(f'hreflang="{lang}" href="{seo.home_url(lang)}"', text)

    def test_robots_points_to_the_sitemap(self):
        self.assertIn("Sitemap: https://betahopen.app/sitemap.xml", (ROOT / "robots.txt").read_text())


if __name__ == "__main__":
    unittest.main()
