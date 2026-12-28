"""Read-only structural checks for local iCalendar files."""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path


@dataclass
class Event:
    start_line: int
    props: dict[str, list[tuple[str, int, str]]]


def unfold(text: str) -> list[tuple[str, int]]:
    result: list[tuple[str, int]] = []
    # iCalendar content lines use CRLF. Accept common LF/CR files too, while
    # keeping Unicode separators such as U+2028 inside property values.
    raw_lines = re.split(r"\r\n|\n|\r", text) if text else []
    if text.endswith(("\r", "\n")):
        raw_lines.pop()
    for number, raw in enumerate(raw_lines, 1):
        if raw.startswith((" ", "\t")) and result:
            previous, origin = result[-1]
            result[-1] = (previous + raw[1:], origin)
        else:
            result.append((raw, number))
    return result


def parse_datetime(value: str, params: str):
    value_type = None
    has_tzid = False
    for parameter in params.split(";"):
        name, separator, parameter_value = parameter.partition("=")
        normalized_name = name.strip().upper()
        if normalized_name == "TZID":
            has_tzid = True
        if separator and normalized_name == "VALUE":
            if value_type is not None:
                raise ValueError("duplicate VALUE parameter")
            value_type = parameter_value.strip().strip('"').upper()
    if value_type not in (None, "DATE", "DATE-TIME"):
        raise ValueError("unsupported DTSTART/DTEND value type")

    date_only = re.fullmatch(r"\d{8}", value) is not None
    if value_type == "DATE" or value_type is None and date_only:
        if has_tzid:
            raise ValueError("TZID cannot be used with DATE values")
        if not date_only:
            raise ValueError("DATE value must use YYYYMMDD")
        return datetime.strptime(value, "%Y%m%d").date()
    if not re.fullmatch(r"\d{8}T\d{6}Z?", value, re.IGNORECASE):
        raise ValueError("DATE-TIME value must use YYYYMMDDTHHMMSS with optional Z")
    if has_tzid and value[-1:].upper() == "Z":
        raise ValueError("TZID cannot be used with UTC DATE-TIME values")
    clean = value[:-1] if value[-1:].upper() == "Z" else value
    return datetime.strptime(clean.upper(), "%Y%m%dT%H%M%S")


def audit(text: str) -> list[str]:
    issues: list[str] = []
    stack: list[str] = []
    events: list[Event] = []
    current: Event | None = None
    for line, number in unfold(text):
        if not line or ":" not in line:
            issues.append(f"line {number}: malformed content line")
            continue
        left, value = line.split(":", 1)
        key, *params = left.split(";")
        key = key.upper()
        if key == "BEGIN":
            component = value.upper()
            stack.append(component)
            if component == "VEVENT":
                if current is not None:
                    issues.append(f"line {number}: nested VEVENT")
                current = Event(number, {})
            continue
        if key == "END":
            component = value.upper()
            if not stack or stack[-1] != component:
                issues.append(f"line {number}: unmatched END:{component}")
            else:
                stack.pop()
            if component == "VEVENT" and current is not None:
                events.append(current)
                current = None
            continue
        if current is not None and stack and stack[-1] == "VEVENT":
            current.props.setdefault(key, []).append((value, number, ";".join(params)))
    if stack:
        issues.append("file: unclosed component(s): " + ", ".join(stack))
    if current is not None:
        issues.append(f"line {current.start_line}: VEVENT is not closed")
    if not events:
        issues.append("file: no complete VEVENT found")
    for index, event in enumerate(events, 1):
        for required in ("DTSTART", "DTEND", "SUMMARY"):
            if not event.props.get(required):
                issues.append(f"VEVENT {index} (line {event.start_line}): missing {required}")
        for single in ("DTSTART", "DTEND"):
            occurrences = event.props.get(single, [])
            if len(occurrences) > 1:
                lines = ", ".join(str(item[1]) for item in occurrences)
                issues.append(f"VEVENT {index}: duplicate {single} properties on lines {lines}")
        starts, ends = event.props.get("DTSTART", []), event.props.get("DTEND", [])
        if starts and ends:
            try:
                start = parse_datetime(starts[0][0], starts[0][2])
                end = parse_datetime(ends[0][0], ends[0][2])
                if type(start) is not type(end):
                    issues.append(f"VEVENT {index}: DTSTART/DTEND value types differ")
                elif type(start) is date:
                    if end < start:
                        issues.append(f"VEVENT {index} (line {ends[0][1]}): DTEND precedes DTSTART")
                else:
                    start_utc = starts[0][0].upper().endswith("Z")
                    end_utc = ends[0][0].upper().endswith("Z")
                    start_tzid = any(item.partition("=")[0].strip().upper() == "TZID" for item in starts[0][2].split(";"))
                    end_tzid = any(item.partition("=")[0].strip().upper() == "TZID" for item in ends[0][2].split(";"))
                    # Local times tied to a TZID need the VTIMEZONE rules to
                    # compare their actual instants, including DST changes.
                    comparable = (start_utc and end_utc) or (not start_utc and not end_utc and not start_tzid and not end_tzid)
                    if comparable and end < start:
                        issues.append(f"VEVENT {index} (line {ends[0][1]}): DTEND precedes DTSTART")
            except ValueError:
                issues.append(f"VEVENT {index}: unrecognized DTSTART/DTEND value")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit VEVENT structure in a local .ics file")
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        text = args.file.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    issues = audit(text)
    if issues:
        print("\n".join(issues))
        return 1
    print("ICS audit passed: complete VEVENTs have required properties and valid time order.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
