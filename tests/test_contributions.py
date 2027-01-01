"""Run with: python3 -m unittest discover tests"""
import contextlib
import copy
import datetime as dt
import importlib.util
import io
import json
import pathlib
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "build-contributions.py"
spec = importlib.util.spec_from_file_location("contributions", SCRIPT)
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

END = dt.date(2027, 1, 1)  # made-up activity, used only for testing
SAMPLE = {100: (2, 1), 101: (4, 1), 200: (6, 2), 250: (10, 3), 300: (17, 4)}


def response(end=END, activity=None, extra_before=0):
    activity = SAMPLE if activity is None else activity
    start = c.date_range(end)[0]
    days = []
    for i in range(-extra_before, c.RANGE_DAYS):
        count, level = activity.get(i, (0, 0))
        days.append({"date": str(start + dt.timedelta(i)), "contributionCount": count,
                     "contributionLevel": c.LEVELS[level]})
    weeks = [{"contributionDays": days[i:i + 7]} for i in range(0, len(days), 7)]
    calendar = {"totalContributions": sum(d["contributionCount"] for d in days), "weeks": weeks}
    return {"data": {"user": {"contributionsCollection": {"contributionCalendar": calendar}}}}


def calendar(payload):
    return payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def day(payload, index):
    return calendar(payload)["weeks"][index // 7]["contributionDays"][index % 7]


class Case(unittest.TestCase):
    def parse(self, payload, end=END):
        return c.parse(payload, *c.date_range(end))

    def rejects(self, payload, message):
        with self.assertRaises(SystemExit) as caught:
            self.parse(payload)
        self.assertIn(message, str(caught.exception))


class DateRange(Case):
    def test_exactly_365_days_ending_on_the_last_day(self):
        for end in (END, dt.date(2028, 2, 29), dt.date(2028, 3, 1), dt.date(2028, 12, 31)):
            start, last = c.date_range(end)
            self.assertEqual((last - start).days + 1, 365)
            self.assertEqual(last, end)

    def test_query_uses_explicit_boundaries(self):
        sent = c.variables("someone", *c.date_range(END))
        self.assertEqual(sent["from"], "2026-01-02T00:00:00Z")
        self.assertEqual(sent["to"], "2027-01-01T23:59:59Z")
        self.assertIn("contributionsCollection(from: $from, to: $to)", c.QUERY)

    def test_days_outside_the_range_are_not_drawn_or_counted(self):
        total, days = self.parse(response(activity={**SAMPLE, -2: (3, 1)}, extra_before=4))
        self.assertEqual(len(days), 365)
        self.assertEqual(days[0][0], dt.date(2026, 1, 2))
        self.assertEqual(total, sum(v[0] for v in SAMPLE.values()))

    def test_missing_repeated_and_shifted_days(self):
        payload = response()
        calendar(payload)["weeks"][5]["contributionDays"].pop()
        self.rejects(payload, "missing, repeated")
        payload = response()
        day(payload, 40)["date"] = day(payload, 41)["date"]
        self.rejects(payload, "missing, repeated")
        self.rejects(response(end=END - dt.timedelta(1)), "missing, repeated")


class Alignment(Case):
    def test_every_square_sits_on_its_weekday(self):
        for end in (END + dt.timedelta(i) for i in range(7)):
            _, days = self.parse(response(end), end)
            svg = c.draw("someone", 0, days)
            squares = {(int(x), int(y)) for x, y in re.findall(r"M(\d+) (\d+)h16v16h-16z", svg)}
            self.assertEqual(len(squares), 365)
            left = min(x for x, _ in squares)
            first_sunday = days[0][0] - dt.timedelta((days[0][0].weekday() + 1) % 7)
            for date, _, _ in days:
                week, row = divmod((date - first_sunday).days, 7)
                self.assertEqual(row, (date.weekday() + 1) % 7)
                self.assertIn((left + week * 20, 104 + row * 20), squares)
            self.assertLessEqual(max(x for x, _ in squares) + 16, 1152)


class BadData(Case):
    def test_counts(self):
        for bad in (-1, 2.0, 2.5, "3", None, True, float("nan")):
            payload = response()
            day(payload, 100)["contributionCount"] = bad
            self.rejects(payload, "whole numbers")
            payload = response()
            calendar(payload)["totalContributions"] = bad
            self.rejects(payload, "whole numbers")

    def test_total_must_match(self):
        payload = response()
        calendar(payload)["totalContributions"] += 1
        self.rejects(payload, "do not add up")

    def test_levels(self):
        for index, level, message in (
            (100, "NONE", "do not match"),            # activity marked as none
            (50, "FIRST_QUARTILE", "do not match"),   # no activity marked as some
            (101, "FOURTH_QUARTILE", "do not match"),  # 4 ranked above 10
            (100, "FIFTH", "unknown"),
            (100, None, "unknown"),
            (100, ["NONE"], "unknown"),
        ):
            payload = response()
            day(payload, index)["contributionLevel"] = level
            self.rejects(payload, message)

    def test_dates(self):
        for bad, message in (("2026-02-30", "impossible"), ("20260412", "look like"), (20260412, "look like"),
                             ('"><script>', "look like"), (None, "look like")):
            payload = response()
            day(payload, 100)["date"] = bad
            self.rejects(payload, message)

    def test_malformed_payloads(self):
        for bad in (None, [], "text", 5, {}, {"data": None}, {"data": {"user": None}}):
            self.rejects(bad, "expected format")
        for weeks in (None, 3, [None], [{}], [{"contributionDays": [None]}], [{"contributionDays": [{}]}]):
            payload = response()
            calendar(payload)["weeks"] = weeks
            self.rejects(payload, "expected format")
        self.rejects({"errors": [{"message": "secret-looking text"}]}, "reported a problem")


class Output(Case):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = pathlib.Path(folder.name)
        patch = mock.patch.object(c, "OUTPUT", self.folder / "contribution.svg")
        patch.start()
        self.addCleanup(patch.stop)

    def run_script(self, payload, end=END, login="someone"):
        source = self.folder / "input.json"
        source.write_text(json.dumps(payload), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            c.main(["--login", login, "--input", str(source), "--end", str(end)])
        return c.OUTPUT.read_bytes()

    def test_text_is_escaped(self):
        _, days = self.parse(response())
        hostile = '</desc><script>alert("x")</script>&'
        svg = c.draw(hostile, 0, days)
        root = ET.fromstring(svg)
        self.assertNotIn("<script", svg)
        self.assertIn(hostile, root.find("{http://www.w3.org/2000/svg}desc").text)

    def test_invalid_username_is_refused(self):
        for bad in ("<b>", "a b", "", "-start", "x" * 40):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.run_script(response(), login=bad)

    def test_bad_data_keeps_the_existing_image(self):
        before = self.run_script(response())
        broken = copy.deepcopy(response())
        calendar(broken)["totalContributions"] = -5
        with self.assertRaises(SystemExit):
            self.run_script(broken)
        self.assertEqual(c.OUTPUT.read_bytes(), before)

    def test_refresh_after_seven_days(self):
        before = self.run_script(response())
        later = lambda n: {i - n: v for i, v in SAMPLE.items()}
        for n in (1, 6):
            end = END + dt.timedelta(n)
            self.assertEqual(self.run_script(response(end, later(n)), end), before)
        end = END + dt.timedelta(7)
        self.assertIn(b"8 Jan 2027", self.run_script(response(end, later(7)), end))

    def test_image_dated_in_the_future_is_not_current(self):
        for ahead in (1, 3, 400):
            self.run_script(response())
            saved = c.OUTPUT.read_text(encoding="utf-8")
            future = f'data-until="{END + dt.timedelta(ahead)}"'
            c.OUTPUT.write_text(saved.replace(f'data-until="{END}"', future), encoding="utf-8")
            self.assertIn(future.encode(), c.OUTPUT.read_bytes())
            self.assertIn(f'data-until="{END}"'.encode(), self.run_script(response()))

    def test_new_activity_redraws_at_once(self):
        before = self.run_script(response())
        end = END + dt.timedelta(1)
        activity = {i - 1: v for i, v in SAMPLE.items()} | {364: (1, 1)}
        self.assertNotEqual(self.run_script(response(end, activity), end), before)

    def test_missing_token_stops(self):
        with mock.patch.dict("os.environ", {}, clear=True), self.assertRaises(SystemExit) as caught:
            c.main([])
        self.assertIn("GITHUB_TOKEN is not set", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
