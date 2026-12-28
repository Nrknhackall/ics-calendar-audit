# ICS Calendar Audit

The audit also reports duplicate `DTSTART` and `DTEND` properties within an event. It compares end-before-start ordering for DATE values, floating local date-times, and UTC date-times. It does not evaluate `VTIMEZONE`, so it leaves `TZID`-qualified local date-time ordering unchecked instead of comparing wall-clock values that may use different offsets.

Check a local iCalendar `.ics` file for VEVENT boundaries, required `DTSTART`, `DTEND`, and `SUMMARY` properties, matching start/end value types, and end times that precede start times. Explicit `VALUE=DATE` and `VALUE=DATE-TIME` parameters are parsed as distinct types. The invalid combination of `TZID` with a DATE value or UTC DATE-TIME is rejected. Folded content lines are unfolded before checking. CRLF is the standard line ending; LF and CR are also accepted. Other Unicode separators remain part of property values. The tool reads the file and reports findings without modifying it.

Required properties are read only from the VEVENT itself. Properties inside nested components such as `VALARM` do not count toward the event checks.

```powershell
python ics_calendar_audit.py schedule.ics
```

Requires Python 3.10+ and the standard library only. Exit status is 0 when the audit passes, 1 when issues are found, and 2 when the input cannot be read.

Run tests with `python -m unittest discover -s tests -v`.
