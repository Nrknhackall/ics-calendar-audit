# ICS Calendar Audit

Check a local iCalendar `.ics` file for VEVENT boundaries, required `DTSTART`, `DTEND`, and `SUMMARY` properties, and end times that precede start times. Folded content lines are unfolded before checking. The tool reads the file and reports findings without modifying it.

```powershell
python ics_calendar_audit.py schedule.ics
```

Requires Python 3.10+ and the standard library only. Exit status is 0 when the audit passes, 1 when issues are found, and 2 when the input cannot be read.

Run tests with `python -m unittest discover -s tests -v`.
