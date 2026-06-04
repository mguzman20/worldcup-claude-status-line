#!/usr/bin/env python3
"""Tests for worldcup_statusline.py render logic."""

import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from worldcup_statusline import abbr, fmt_countdown, render


def make_event(home, away, kickoff_utc, home_score=None, away_score=None, status=""):
    return {
        "strHomeTeam": home,
        "strAwayTeam": away,
        "strTimestamp": kickoff_utc.strftime("%Y-%m-%dT%H:%M:%S") + "Z",
        "intHomeScore": home_score,
        "intAwayScore": away_score,
        "strStatus": status,
        "strProgress": "",
    }


NOW = datetime(2026, 6, 15, 18, 0, 0, tzinfo=timezone.utc)


def render_at(events, now=NOW):
    with patch("worldcup_statusline.datetime") as mock_dt:
        mock_dt.now.return_value = now
        mock_dt.strptime = datetime.strptime
        return render(events)


class TestAbbr(unittest.TestCase):
    def test_known_country_has_flag(self):
        result = abbr("Brazil")
        self.assertIn("🇧🇷", result)
        self.assertIn("BRA", result)

    def test_flag_and_code_separated_by_space(self):
        result = abbr("Argentina")
        self.assertEqual(result, "🇦🇷 ARG")

    def test_unknown_country_fallback(self):
        result = abbr("Wakanda")
        self.assertEqual(result, "WAK")

    def test_empty_name(self):
        self.assertEqual(abbr(""), "???")


class TestFmtCountdown(unittest.TestCase):
    def test_days(self):
        self.assertEqual(fmt_countdown(86400 + 3600), "1d 1h")

    def test_hours(self):
        self.assertEqual(fmt_countdown(7380), "2h 3m")

    def test_minutes(self):
        self.assertEqual(fmt_countdown(300), "5m")

    def test_negative_clamps_to_zero(self):
        self.assertEqual(fmt_countdown(-60), "0m")


class TestRenderLive(unittest.TestCase):
    def test_single_live_match(self):
        ko = NOW - timedelta(minutes=45)
        events = [make_event("Brazil", "Argentina", ko, 1, 0)]
        out = render_at(events)
        self.assertIn("🔴", out)
        self.assertIn("🇧🇷 BRA", out)
        self.assertIn("🇦🇷 ARG", out)
        self.assertIn("1-0", out)

    def test_two_simultaneous_live_matches(self):
        ko = NOW - timedelta(minutes=30)
        events = [
            make_event("Brazil", "Argentina", ko, 1, 0),
            make_event("France", "Germany", ko, 2, 1),
        ]
        out = render_at(events)
        self.assertIn("🔴", out)
        self.assertIn("🇧🇷 BRA", out)
        self.assertIn("🇫🇷 FRA", out)
        self.assertIn("🇩🇪 GER", out)
        # Both live matches appear in the output
        self.assertIn("🇧🇷 BRA", out)
        self.assertIn("🇫🇷 FRA", out)

    def test_three_live_matches_all_shown(self):
        ko = NOW - timedelta(minutes=20)
        events = [
            make_event("Brazil", "Argentina", ko, 1, 0),
            make_event("France", "Germany", ko, 0, 0),
            make_event("Spain", "Italy", ko, 3, 1),
        ]
        out = render_at(events)
        self.assertIn("🇧🇷 BRA", out)
        self.assertIn("🇫🇷 FRA", out)
        self.assertIn("🇪🇸 ESP", out)

    def test_finished_match_not_shown_as_live(self):
        ko = NOW - timedelta(minutes=100)
        events = [make_event("Brazil", "Argentina", ko, 1, 0, status="FT")]
        out = render_at(events)
        self.assertNotIn("🔴 LIVE", out)

    def test_live_match_with_minute_progress(self):
        ko = NOW - timedelta(minutes=67)
        ev = make_event("Mexico", "USA", ko, 1, 1)
        ev["strProgress"] = "67"
        out = render_at([ev])
        self.assertIn("67'", out)

    def test_prefix_always_present(self):
        ko = NOW - timedelta(minutes=45)
        events = [make_event("Brazil", "Argentina", ko, 1, 0)]
        out = render_at(events)
        self.assertTrue(out.startswith("🏆 FIFA World Cup 2026 |"))


class TestRenderUpcoming(unittest.TestCase):
    def test_next_match_shown(self):
        ko = NOW + timedelta(hours=3)
        events = [make_event("Spain", "Morocco", ko)]
        out = render_at(events)
        self.assertIn("⏭ NEXT", out)
        self.assertIn("🇪🇸 ESP", out)
        self.assertIn("🇲🇦 MAR", out)

    def test_next_match_countdown_hours(self):
        ko = NOW + timedelta(hours=5, minutes=30)
        events = [make_event("France", "Germany", ko)]
        out = render_at(events)
        self.assertIn("5h 30m", out)

    def test_next_match_is_soonest(self):
        ko1 = NOW + timedelta(hours=2)
        ko2 = NOW + timedelta(hours=5)
        events = [
            make_event("Spain", "Italy", ko2),
            make_event("France", "Germany", ko1),
        ]
        out = render_at(events)
        self.assertIn("🇫🇷 FRA", out)
        self.assertNotIn("🇪🇸 ESP", out)

    def test_prefix_always_present(self):
        ko = NOW + timedelta(hours=1)
        events = [make_event("Brazil", "Argentina", ko)]
        out = render_at(events)
        self.assertTrue(out.startswith("🏆 FIFA World Cup 2026 |"))


class TestRenderFinished(unittest.TestCase):
    def test_most_recent_result_shown(self):
        ko = NOW - timedelta(hours=3)
        events = [make_event("Brazil", "Argentina", ko, 2, 1, status="FT")]
        out = render_at(events)
        self.assertIn("🏁", out)
        self.assertIn("2-1", out)
        self.assertIn("🇧🇷 BRA", out)
        self.assertIn("🇦🇷 ARG", out)

    def test_most_recent_of_multiple(self):
        ko1 = NOW - timedelta(hours=6)
        ko2 = NOW - timedelta(hours=2)
        events = [
            make_event("Spain", "Italy", ko1, 1, 0, status="FT"),
            make_event("France", "Germany", ko2, 3, 2, status="FT"),
        ]
        out = render_at(events)
        self.assertIn("🇫🇷 FRA", out)
        self.assertNotIn("🇪🇸 ESP", out)

    def test_prefix_always_present(self):
        ko = NOW - timedelta(hours=3)
        events = [make_event("Brazil", "Argentina", ko, 2, 1, status="FT")]
        out = render_at(events)
        self.assertTrue(out.startswith("🏆 FIFA World Cup 2026 |"))


class TestRenderCombined(unittest.TestCase):
    def test_all_three_segments_shown_together(self):
        events = [
            make_event("Brazil", "Argentina", NOW - timedelta(hours=3), 2, 1, status="FT"),
            make_event("France", "Germany", NOW - timedelta(minutes=60), 1, 0),
            make_event("Spain", "Italy", NOW + timedelta(hours=2)),
        ]
        out = render_at(events)
        self.assertIn("🔴", out)       # live
        self.assertIn("🏁", out)       # finished
        self.assertIn("⏭", out)       # upcoming
        self.assertIn("🇫🇷 FRA", out)  # live match
        self.assertIn("🇧🇷 BRA", out)  # finished match
        self.assertIn("🇪🇸 ESP", out)  # upcoming match

    def test_live_match_not_duplicated_in_finished(self):
        events = [
            make_event("France", "Germany", NOW - timedelta(minutes=60), 1, 0),
        ]
        out = render_at(events)
        # FRA should appear once (in live), not again in finished
        self.assertEqual(out.count("🇫🇷 FRA"), 1)

    def test_two_live_plus_finished_plus_upcoming(self):
        events = [
            make_event("Brazil", "Argentina", NOW - timedelta(hours=3), 2, 1, status="FT"),
            make_event("France", "Germany", NOW - timedelta(minutes=45), 1, 0),
            make_event("Mexico", "USA", NOW - timedelta(minutes=45), 0, 0),
            make_event("Spain", "Italy", NOW + timedelta(hours=2)),
        ]
        out = render_at(events)
        self.assertIn("🇫🇷 FRA", out)
        self.assertIn("🇲🇽 MEX", out)
        self.assertIn("🇧🇷 BRA", out)
        self.assertIn("🇪🇸 ESP", out)


class TestRenderEmpty(unittest.TestCase):
    def test_no_events_returns_fallback(self):
        out = render_at([])
        self.assertIn("World Cup", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
