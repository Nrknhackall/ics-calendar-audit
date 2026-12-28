import unittest

from ics_calendar_audit import audit


GOOD = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
DTSTART:20260101T100000Z
DTEND:20260101T110000Z
SUMMARY:Planning
END:VEVENT
END:VCALENDAR
"""


class AuditTests(unittest.TestCase):
    def test_valid_event(self):
        self.assertEqual(audit(GOOD), [])

    def test_missing_required_property(self):
        result = audit(GOOD.replace("SUMMARY:Planning\n", ""))
        self.assertTrue(any("missing SUMMARY" in item for item in result))

    def test_end_before_start(self):
        result = audit(GOOD.replace("T110000Z", "T090000Z"))
        self.assertTrue(any("DTEND precedes DTSTART" in item for item in result))

    def test_duplicate_start_is_reported(self):
        text = GOOD.replace("DTEND:20260101T110000Z", "DTSTART:20260101T100000Z\nDTEND:20260101T110000Z")
        self.assertTrue(any("duplicate DTSTART" in item for item in audit(text)))

    def test_duplicate_end_is_reported(self):
        text = GOOD.replace("DTEND:20260101T110000Z", "DTEND:20260101T110000Z\nDTEND:20260101T120000Z")
        self.assertTrue(any("duplicate DTEND" in item for item in audit(text)))

    def test_folded_summary_and_date_only(self):
        text = GOOD.replace("DTSTART:20260101T100000Z", "DTSTART;VALUE=DATE:20260101").replace("DTEND:20260101T110000Z", "DTEND;VALUE=DATE:20260102").replace("SUMMARY:Planning", "SUMMARY:Plan\n ning")
        self.assertEqual(audit(text), [])

    def test_explicit_date_time_value_type(self):
        text = GOOD.replace("DTSTART:20260101T100000Z", "DTSTART;VALUE=DATE-TIME:20260101T100000Z").replace(
            "DTEND:20260101T110000Z", "DTEND;VALUE=DATE-TIME:20260101T110000Z")
        self.assertEqual(audit(text), [])

    def test_tzid_is_not_allowed_on_date_or_utc_datetime(self):
        date_with_tzid = GOOD.replace("DTSTART:20260101T100000Z", "DTSTART;TZID=America/Los_Angeles;VALUE=DATE:20260101")
        utc_with_tzid = GOOD.replace("DTSTART:20260101T100000Z", "DTSTART;TZID=America/Los_Angeles:20260101T100000Z")
        for text in (date_with_tzid, utc_with_tzid):
            with self.subTest(text=text):
                self.assertTrue(any("unrecognized DTSTART/DTEND value" in issue for issue in audit(text)))

    def test_mismatched_start_and_end_value_types_are_reported(self):
        text = GOOD.replace("DTSTART:20260101T100000Z", "DTSTART;VALUE=DATE:20260101")
        result = audit(text)
        self.assertTrue(any("DTSTART/DTEND value types differ" in item for item in result))

    def test_unicode_line_separator_is_part_of_summary(self):
        text = GOOD.replace("SUMMARY:Planning", "SUMMARY:Plan\u2028ning")
        self.assertEqual(audit(text), [])

    def test_unclosed_event(self):
        result = audit(GOOD.replace("END:VEVENT\n", ""))
        self.assertTrue(any("not closed" in item for item in result))


if __name__ == "__main__":
    unittest.main()
