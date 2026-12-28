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

    def test_nested_alarm_summary_does_not_satisfy_event_summary(self):
        text = GOOD.replace("SUMMARY:Planning\n", "").replace(
            "END:VEVENT",
            "BEGIN:VALARM\nACTION:DISPLAY\nTRIGGER:-PT5M\n"
            "SUMMARY:Reminder text\nDESCRIPTION:Reminder\nEND:VALARM\nEND:VEVENT",
        )
        result = audit(text)
        self.assertTrue(any("missing SUMMARY" in item for item in result))

    def test_end_before_start(self):
        result = audit(GOOD.replace("T110000Z", "T090000Z"))
        self.assertTrue(any("DTEND precedes DTSTART" in item for item in result))

    def test_timezone_local_values_are_not_compared_as_wall_clock_times(self):
        zones = """BEGIN:VTIMEZONE
TZID:Asia/Tokyo
BEGIN:STANDARD
DTSTART:19700101T000000
TZOFFSETFROM:+0900
TZOFFSETTO:+0900
END:STANDARD
END:VTIMEZONE
BEGIN:VTIMEZONE
TZID:America/Los_Angeles
BEGIN:STANDARD
DTSTART:19700101T000000
TZOFFSETFROM:-0800
TZOFFSETTO:-0800
END:STANDARD
END:VTIMEZONE
"""
        text = GOOD.replace("BEGIN:VEVENT", zones + "BEGIN:VEVENT").replace(
            "DTSTART:20260101T100000Z", "DTSTART;TZID=Asia/Tokyo:20260102T200000").replace(
            "DTEND:20260101T110000Z", "DTEND;TZID=America/Los_Angeles:20260102T033000")
        self.assertEqual(audit(text), [])

    def test_timezone_local_values_are_not_compared_across_daylight_saving_transition(self):
        zone = """BEGIN:VTIMEZONE
TZID:America/New_York
BEGIN:STANDARD
DTSTART:19701101T020000
TZOFFSETFROM:-0400
TZOFFSETTO:-0500
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU
END:STANDARD
BEGIN:DAYLIGHT
DTSTART:19700308T020000
TZOFFSETFROM:-0500
TZOFFSETTO:-0400
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU
END:DAYLIGHT
END:VTIMEZONE
"""
        text = GOOD.replace("BEGIN:VEVENT", zone + "BEGIN:VEVENT").replace(
            "DTSTART:20260101T100000Z", "DTSTART;TZID=America/New_York:20261101T013000").replace(
            "DTEND:20260101T110000Z", "DTEND;TZID=America/New_York:20261101T011500")
        self.assertEqual(audit(text), [])

    def test_utc_end_before_start_is_still_reported(self):
        text = GOOD.replace("DTSTART:20260101T100000Z", "DTSTART:20260101T110000Z").replace(
            "DTEND:20260101T110000Z", "DTEND:20260101T100000Z")
        result = audit(text)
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
