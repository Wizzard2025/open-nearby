"""Regression tests for tools/update_data.py and tools/chains.py: python3 -m unittest discover -s tests"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import chains  # noqa: E402
import update_data  # noqa: E402


class DuplicateIds(unittest.TestCase):
    def test_repeat_is_dropped_and_its_sources_kept(self):
        shops = [["c1", 32.1, 34.8, {"src": "chain:x@2026-11-21"}], ["n1", 32.2, 34.8, {}],
                 ["c1", 32.1, 34.8, {"src": "chain:x@2026-11-21;ovt@2026-11-02"}]]
        self.assertEqual(update_data.drop_duplicate_ids(shops), ["c1"])
        self.assertEqual([s[0] for s in shops], ["c1", "n1"])
        self.assertEqual(shops[0][3]["src"], "chain:x@2026-11-21;ovt@2026-11-02")

    def test_repeat_elsewhere_is_another_place_and_kept(self):
        shops = [["c1", 32.1, 34.8, {}], ["c1", 31.7, 34.9, {}]]
        update_data.drop_duplicate_ids(shops)
        self.assertEqual([s[0] for s in shops], ["c1", "c1~2"])

    def test_unique_ids_are_left_alone(self):
        shops = [["a", 0, 0, {}], ["b", 0, 0, {}]]
        self.assertEqual(update_data.drop_duplicate_ids(shops), [])
        self.assertEqual(len(shops), 2)


class BranchIds(unittest.TestCase):
    ROWS = [("חדרה", "השלום 1 חדרה"), ("בת ים", "העמל 20 בת ים"), ("חדרה", 'תרנ"א 20 חדרה')]

    def test_shared_names_get_the_street_whatever_the_order(self):
        ids = dict(zip(self.ROWS, chains.branch_ids(self.ROWS)))
        rev = dict(zip(self.ROWS[::-1], chains.branch_ids(self.ROWS[::-1])))
        self.assertEqual(ids, rev)
        self.assertEqual(ids[self.ROWS[0]], "חדרה השלום 1 חדרה")
        self.assertEqual(ids[self.ROWS[1]], "בת ים")

    def test_id_does_not_depend_on_other_branches_geocoding(self):
        # ids are given before geocoding, so a branch that fails to geocode never hands its id to another
        self.assertEqual(chains.branch_ids(self.ROWS)[2], 'חדרה תרנ"א 20 חדרה')


class RamiLevyPage(unittest.TestCase):
    """ramilevy() end to end on a stub page, with one branch failing to geocode."""
    PAGE = "".join(
        f'<h2 class="mt-1 mb-0 title-list">{name}<small>{addr}</small></h2>'
        for name, addr in (("חדרה", "השלום 1, חדרה"), ("חדרה", 'תרנ"א 20, חדרה'), ("בת ים", "העמל 20, בת ים")))

    def setUp(self):
        self.old = chains.get, chains.geocode
        chains.get = lambda url, *a, **k: self.PAGE

    def tearDown(self):
        chains.get, chains.geocode = self.old

    def ids(self, failing=()):
        chains.geocode = lambda street, city: None if street in failing else [32.4, 34.9]
        return sorted(b["id"] for b in chains.ramilevy())

    def test_failed_geocode_does_not_move_an_id(self):
        both = self.ids()
        self.assertEqual(both, ["בת ים", "חדרה השלום 1", 'חדרה תרנ"א 20'])
        self.assertEqual(self.ids(failing=("השלום 1",)), ["בת ים", 'חדרה תרנ"א 20'])


class SharedPins(unittest.TestCase):
    def setUp(self):
        self.old = chains.geocode
        chains.geocode = lambda street, city: {"בת ים": [32.005564, 34.747903], "עמק חפר": [32.39894, 34.896757]}.get(city)

    def tearDown(self):
        chains.geocode = self.old

    def branch(self, addr):
        return {"lat": 32.400589, "lon": 34.900231, "tags": {"addr:street": addr}}

    def test_branch_far_from_the_shared_pin_moves_to_its_address(self):
        bat_yam, hefer = self.branch("העמל 11, בת ים"), self.branch("נחל אלכסנדר 3, עמק חפר")
        chains._fix_shared_pins([bat_yam, hefer])
        self.assertEqual((bat_yam["lat"], bat_yam["lon"]), (32.005564, 34.747903))
        self.assertEqual((hefer["lat"], hefer["lon"]), (32.400589, 34.900231))   # the pin is right for it

    def test_own_pins_are_not_geocoded(self):
        a, b = self.branch("העמל 11, בת ים"), dict(self.branch("x, y"), lat=31.0)
        chains._fix_shared_pins([a, b])
        self.assertEqual(a["lat"], 32.400589)


class GoodPharmHours(unittest.TestCase):
    WINTER = ["שעון חורף, א׳ - ה׳ 08:30-21:30", "שעון חורף, ו׳ 08:30-15:00", "שעון חורף, שבת/חג סגור",
              "שעון קיץ, א׳ - ה׳08:30-21:30", "שעון קיץ, ו׳ 08:30-16:30", "שעון קיץ, שבת/חג סגור", "צלע ההר 17, מודיעין"]

    def test_season_is_chosen(self):
        self.assertEqual(chains.goodpharm_hours(self.WINTER, summer=False), "Su-Th 08:30-21:30; Fr 08:30-15:00")
        self.assertEqual(chains.goodpharm_hours(self.WINTER, summer=True), "Su-Th 08:30-21:30; Fr 08:30-16:30")

    def test_after_shabbat_and_typo(self):
        lines = ["שעון חורף, א׳ - ה׳ 08:00-22:00", "שעון חורף, ו׳ 08:00:14:30", "שעון חורף, שבת/חג חצי שעה מצאת שבת - 22:00"]
        self.assertEqual(chains.goodpharm_hours(lines, summer=False),
                         "Su-Th 08:00-22:00; Fr 08:00-14:30; Sa (sunset+01:10)-22:00")

    def test_days_named_inside_the_line(self):
        lines = ["שעון חורף, א׳ - ה׳  א׳ 10:00-20:00 | ב׳-ה׳ 09:00-20:30", "שעון חורף, ו׳ 09:00-15:00"]
        self.assertEqual(chains.goodpharm_hours(lines, summer=False), "Su 10:00-20:00; Mo-Th 09:00-20:30; Fr 09:00-15:00")

    def test_unreadable_page_gives_no_hours(self):
        self.assertIsNone(chains.goodpharm_hours(["צלע ההר 17, מודיעין", "אודות"], summer=False))


class GoodPharmPlace(unittest.TestCase):
    STORES = [{"addr": "בן גוריון 4", "city": "הרצלייה", "lat": 32.166, "lon": 34.842},
              {"addr": "הרצל 23", "city": "נתניה", "lat": 32.33, "lon": 34.85},
              {"addr": "הרצל 32", "city": "נתניה", "lat": 32.32, "lon": 34.86},
              {"addr": "שד' הנשיא ויצמן 1", "city": "אור עקיבא", "lat": 32.5, "lon": 34.92}]

    def place(self, address, title):
        street, town = chains._gp_address(address, title)
        return chains._gp_place(street, town, title, self.STORES)

    def test_town_spelling_and_street_prefixes(self):
        self.assertEqual(self.place("רחוב בן גוריון 4, הרצליה", "בן גוריון, הרצליה"), (32.166, 34.842))
        self.assertEqual(self.place("רחוב שד' נשיא ויצמן 1 (קניון אורות), אור עקיבא", "קניון אורות, אור עקיבא"), (32.5, 34.92))

    def test_nearest_house_number_on_the_street(self):
        self.assertEqual(self.place("רחוב הרצל 32, נתניה", "הרצל 32, נתניה"), (32.32, 34.86))
        self.assertIsNone(self.place("רחוב הרצל 60, נתניה", "הרצל 60, נתניה"))

    def test_other_town_is_not_matched(self):
        self.assertIsNone(self.place("רחוב הרצל 23, רחובות", "הרצל 23, רחובות"))

    def test_town_from_the_title_when_the_address_names_a_mall(self):
        self.assertEqual(chains._gp_address("שד' שבעת הכוכבים 8, קניון שבעת הכוכבים", "שבעת הכוכבים, הרצליה"),
                         ("שד' שבעת הכוכבים 8", "הרצליה"))


class GeocodeNetworkFailure(unittest.TestCase):
    def test_failure_is_not_cached(self):
        import tempfile
        old = (chains.get, chains.DATA, chains._geocache, chains.time.sleep)
        tmp = tempfile.TemporaryDirectory()
        try:
            chains.DATA, chains._geocache, chains.time.sleep = pathlib.Path(tmp.name), None, lambda s: None
            chains.get = lambda *a, **k: (_ for _ in ()).throw(OSError("network down"))
            self.assertIsNone(chains.geocode("הרצל 1", "חיפה"))
            self.assertNotIn("הרצל 1|חיפה", chains._geocache)
        finally:
            chains.get, chains.DATA, chains._geocache, chains.time.sleep = old
            tmp.cleanup()


class AtmHours(unittest.TestCase):
    def merge(self, shops, record):
        import registries
        old = registries.FETCHERS, registries.fetch
        registries.FETCHERS = {"boi_atms": (None, ("atm", "bank"), 40)}
        registries.fetch = lambda name: [record]
        try:
            registries.merge_into(shops)
        finally:
            registries.FETCHERS, registries.fetch = old

    ATM = {"id": "boi20-1", "lat": 32.1, "lon": 34.8, "src": "boi@2026-11-20",
           "tags": {"amenity": "atm", "opening_hours": "24/7", "source:hours": "estimate", "operator": "דיסקונט"}}

    def test_wall_atm_hours_do_not_go_to_the_bank_branch(self):
        shops = [["n1", 32.1, 34.8, {"amenity": "bank", "name": "בנק דיסקונט"}]]
        self.merge(shops, self.ATM)
        self.assertNotIn("opening_hours", shops[0][3])
        self.assertIn("boi@2026-11-20", shops[0][3]["src"])

    def test_wall_atm_hours_go_to_the_same_atm(self):
        shops = [["n2", 32.1, 34.8, {"amenity": "atm"}]]
        self.merge(shops, self.ATM)
        self.assertEqual((shops[0][3]["opening_hours"], shops[0][3]["source:hours"]), ("24/7", "estimate"))


class LeumiBranches(unittest.TestCase):
    PAGE = ('<div id="BranchDetails"><h3 class="open_hours_title"> שעות פעילות </h3>'
            '<span class="hour_label">יום א\':</span></div><div><span class="hours">08:30 - 13:30</span></div>'
            '<span class="hour_label">יום ב\':</span></div><div><span class="hours">08:30 - 13:00</span>'
            '<span class="hours">16:00 - 18:00</span></div>'
            '<span class="hour_label">יום ו\':</span></div><div><span class="hours">סגור</span></div>'
            '<h3>פעולות שימושיות</h3><span class="hours">07:00 - 23:00</span>')

    def test_hours_block(self):
        self.assertEqual(chains.leumi_hours(self.PAGE), "Su 08:30-13:30; Mo 08:30-13:00,16:00-18:00")

    def test_branch_list(self):
        rec = lambda code, name, street, lat, **kw: dict({"Bank_Code": 10, "Branch_Type": "רגיל", "Close_Date": "",
            "Branch_Code": code, "Branch_Name": name, "Branch_Address": street, "X_Coordinate": lat, "Y_Coordinate": 34.8}, **kw)
        rows = [rec(948, "הרצליה", "בן גוריון 2 ללא", 32.16), rec(904, "שער העיר", "יפו 206", 31.78),
                rec(904, "שלוחת ביתר עילית", "בנין דוד 23", 31.70), rec(918, "מזרח ירושלים", "המלך ג'ורג' 22 בתוך סניף קינג ג'ורג'", 31.78),
                rec(902, "המלך ג'ורג'", "המלך ג'ורג' 22", 31.78), rec(1, "x", "y", 32.0, Close_Date="01/01/2026"),
                rec(2, "עסקים", "y", 32.1, Branch_Type="מיוחד"), rec(3, "x", "y", 32.2, Bank_Code=12)]
        got = [(r["Branch_Code"], r["street"]) for r in chains._leumi_branches(rows)]
        self.assertEqual(got, [(948, "בן גוריון 2"), (904, "יפו 206")])

    def test_failed_page_keeps_the_last_good_record(self):
        import json, tempfile
        rows = [{"Bank_Code": 10, "Branch_Type": "רגיל", "Close_Date": "", "Branch_Code": c, "Branch_Name": "x",
                 "Branch_Address": "y", "X_Coordinate": lat, "Y_Coordinate": 34.8} for c, lat in ((948, 32.1), (904, 31.7), (777, 31.5))]
        cached = {"chain": "leumi", "id": "904", "lat": 31.7, "lon": 34.8, "opening_hours": "Su 08:30-13:30", "tags": {}}
        tmp = tempfile.TemporaryDirectory()
        old = (chains.DATA, chains.get, chains.registries.records, chains.time.sleep)
        try:
            chains.DATA = pathlib.Path(tmp.name)
            (chains.DATA / "chains").mkdir()
            (chains.DATA / "chains" / "leumi.json").write_text(json.dumps({"branches": [cached]}), encoding="utf-8")
            chains.registries.records = lambda rid: rows
            chains.time.sleep = lambda s: None

            def get(url, *a, **k):
                if "904_0" in url or "777_0" in url:
                    raise OSError("timeout")
                return self.PAGE
            chains.get = get
            got = {b["id"]: b for b in chains.leumi()}
        finally:
            chains.DATA, chains.get, chains.registries.records, chains.time.sleep = old
            tmp.cleanup()
        self.assertEqual(sorted(got), ["904", "948"])
        self.assertEqual(got["904"], cached)
        self.assertEqual(got["948"]["opening_hours"], "Su 08:30-13:30; Mo 08:30-13:00,16:00-18:00")

    def test_registry_position_far_from_the_address(self):
        old = chains.geocode
        try:
            chains.geocode = lambda street, city: [31.315704, 34.622868]
            # Ofakim: right latitude, longitude 15 km off -> the address wins
            self.assertEqual(chains._checked_position(31.31547, 34.78528, "יהדות דרום אפריקה 14", "אופקים"), (31.315704, 34.622868))
            # about 2 km inside a town -> the registry stays (a street of the same name may be elsewhere)
            self.assertEqual(chains._checked_position(31.3157, 34.6440, "x 1", "אופקים"), (31.3157, 34.6440))
            chains.geocode = lambda street, city: None
            self.assertEqual(chains._checked_position(31.0, 34.8, "x 1", "y"), (31.0, 34.8))
        finally:
            chains.geocode = old

    def test_page_without_hours(self):
        self.assertIsNone(chains.leumi_hours("<title>איתור סניפים</title>"))

    def test_only_this_bank_and_only_banks(self):
        self.assertFalse(chains.matches("leumi", {"name": "הבנק הבינלאומי", "amenity": "bank"}))
        self.assertTrue(chains.matches("leumi", {"name": "בנק לאומי", "amenity": "bank"}))
        branch = {"chain": "leumi", "id": "948", "lat": 32.1, "lon": 34.8, "opening_hours": "Su 08:30-13:30",
                  "tags": {"name": "בנק לאומי הרצליה", "amenity": "bank"}}
        shops = [["n1", 32.1, 34.8, {"name": "בנק לאומי", "amenity": "atm"}],
                 ["n2", 32.1003, 34.8, {"name": "בנק לאומי", "amenity": "bank"}]]
        chains.merge_into(shops, [branch])
        self.assertNotIn("opening_hours", shops[0][3])
        self.assertEqual(shops[1][3]["opening_hours"], "Su 08:30-13:30")
        self.assertEqual(len(shops), 2)


if __name__ == "__main__":
    unittest.main()
