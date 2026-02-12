import unittest
from datetime import datetime

from app.services.calendar_links import build_google_calendar_link


class CalendarLinksTest(unittest.TestCase):
    def test_build_google_calendar_link_has_required_params(self):
        start = datetime(2026, 2, 20, 15, 0, 0)
        end = datetime(2026, 2, 20, 15, 50, 0)

        link = build_google_calendar_link(
            title="Supervisao Clinica",
            start_time=start,
            end_time=end,
            details="Solicitacao abc123",
            location="https://meet.example.com/room",
        )

        self.assertIn("calendar.google.com", link)
        self.assertIn("action=TEMPLATE", link)
        self.assertIn("text=Supervisao+Clinica", link)
        self.assertIn("dates=20260220T150000Z%2F20260220T155000Z", link)


if __name__ == "__main__":
    unittest.main()
