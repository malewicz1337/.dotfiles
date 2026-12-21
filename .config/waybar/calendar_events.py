from calendar import monthrange
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dateutil import rrule, tz
from ruamel.yaml import YAML, YAMLError


def _frontmatter(path):
    with path.open('rb') as note:
        if note.readline().removeprefix(b'\xef\xbb\xbf').rstrip() != b'---':
            return None
        header = bytearray()
        for line in note:
            if line.rstrip() in (b'---', b'...'):
                return YAML(typ='safe').load(header.decode('utf-8'))
            header.extend(line)
    return None


def _date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.fromisoformat(value.strip()).date()


def _clock(value):
    value = value.strip()
    if value[-2:].upper() in ('AM', 'PM'):
        return datetime.strptime(value, '%I:%M %p').time()
    hour, rest = value.split(':', 1)
    return time.fromisoformat(f'{hour.zfill(2)}:{rest}')


def _days(first, last):
    return map(date.fromordinal, range(first.toordinal(), last.toordinal() + 1))


def _native_starts(event, anchor, first, last):
    first = max(first, anchor)
    if event.get('endRecur'):
        last = min(last, _date(event['endRecur']))
    interval = event.get('repeatInterval', 1)
    if type(interval) is not int or interval < 1:
        return
    weekdays = event.get('daysOfWeek')
    ordinal = event.get('repeatOn')
    month_day = event.get('dayOfMonth')
    month = event.get('month')
    daily = event.get('fcrDaily') is True
    if sum(map(bool, (daily, weekdays, ordinal, month_day))) != 1 or month and not month_day:
        return
    if weekdays:
        if not isinstance(weekdays, list) or not set(weekdays) <= set('MTWRFSU'):
            return
        weekdays = {'MTWRFSU'.index(day) for day in weekdays}
    if ordinal:
        week, weekday = ordinal['week'], ordinal['weekday']
        if week not in (-1, 1, 2, 3, 4) or weekday not in range(7):
            return
    for day in _days(first, last):
        if daily:
            periods = (day - anchor).days
        elif weekdays:
            if day.weekday() not in weekdays:
                continue
            periods = ((day - anchor).days + anchor.weekday()) // 7
        else:
            if ordinal:
                if (day.weekday() + 1) % 7 != weekday:
                    continue
                if week == -1:
                    if day.day + 7 <= monthrange(day.year, day.month)[1]:
                        continue
                elif (day.day - 1) // 7 + 1 != week:
                    continue
            elif day.day != month_day or month and day.month != month:
                continue
            periods = day.year - anchor.year
            if not month:
                periods = periods * 12 + day.month - anchor.month
        if periods % interval == 0:
            yield day


def _rrule_starts(text, start, first, last):
    # Full Note writes DTSTART separately (startDate, startTime, timezone).
    rule = text.strip().upper().removeprefix('RRULE:')
    parts = dict(part.split('=', 1) for part in rule.split(';'))
    if parts.get('FREQ') not in ('DAILY', 'WEEKLY', 'MONTHLY', 'YEARLY'):
        return
    if int(parts.get('INTERVAL', 1)) < 1 or parts.keys() & {'BYHOUR', 'BYMINUTE', 'BYSECOND'}:
        return
    until = parts.get('UNTIL', '')
    if len(until) == 8 and until.isdigit():
        # A date-only UNTIL includes that whole date in the event's zone.
        end = datetime.combine(_date(until), time(23, 59, 59), start.tzinfo)
        parts['UNTIL'] = end.astimezone(tz.UTC).strftime('%Y%m%dT%H%M%SZ')
        rule = ';'.join(f'{key}={value}' for key, value in parts.items())
    schedule = rrule.rrulestr(rule, dtstart=start)
    for occurrence in schedule.xafter(datetime.combine(first, time.min, start.tzinfo), inc=True):
        if occurrence.date() > last:
            break
        yield occurrence.date()


def _note_days(event, first, last, local):
    kind = event.get('type')
    if kind == 'recurring':
        anchor = _date(event.get('startRecur') or date.today().replace(month=1, day=1))
    elif kind == 'rrule':
        anchor = _date(event['startDate'])
    else:
        keys = ('date', 'due', 'scheduled', 'start', 'startDate')
        anchor = _date(next((event[k] for k in keys if event.get(k) is not None), None))

    all_day = event.get('allDay', not event.get('startTime'))
    if type(all_day) is not bool:
        return
    end_day = _date(event['endDate']) if event.get('endDate') else anchor
    zone = local
    start_time = time.min
    duration = timedelta(0)
    if not all_day:
        if event.get('timezone'):
            try:
                zone = ZoneInfo(event['timezone'])
            except ZoneInfoNotFoundError:
                pass  # Full Calendar falls back to its display zone.
        start_time = _clock(event['startTime'])
        duration = timedelta(hours=1)
        if event.get('endTime'):
            end = datetime.combine(end_day, _clock(event['endTime']))
            duration = end - datetime.combine(anchor, start_time)
            if duration < timedelta(0):
                duration += timedelta(days=1)
            if duration < timedelta(0):
                return
            if not duration:
                duration = timedelta(hours=1)

    skipped = set()
    if kind in ('recurring', 'rrule'):
        # Source and displayed dates can differ; include starts before the grid
        # whose duration reaches into it, even across the date line.
        padding = 0 if all_day else 2
        lower = date.fromordinal(max(1, first.toordinal() - duration.days - padding))
        upper = date.fromordinal(min(date.max.toordinal(), last.toordinal() + padding))
        skipped = {_date(d) for d in event.get('skipDates', [])}
        if kind == 'recurring':
            starts = _native_starts(event, anchor, lower, upper)
        else:
            start = datetime.combine(anchor, start_time, zone)
            starts = _rrule_starts(event['rrule'], start, lower, upper)
    else:
        starts = (anchor,)

    for day in starts:
        if day in skipped:
            continue
        if all_day:
            finish = end_day if kind not in ('recurring', 'rrule') else day
            begin = day
        else:
            start = datetime.combine(day, start_time, zone)
            begin = start.astimezone(local).date()
            end = (start + duration).astimezone(local)
            finish = (end.replace(tzinfo=None) - timedelta(microseconds=1)).date()
        yield from _days(max(first, begin), min(last, finish))


def event_days(directory: Path, first: date, last: date) -> set[date]:
    marked = set()
    local = tz.gettz()
    for path in directory.rglob('*.md'):
        try:
            event = _frontmatter(path)
            if isinstance(event, dict):
                marked.update(_note_days(event, first, last, local))
        except (OSError, YAMLError, ValueError, TypeError, AttributeError, KeyError,
                IndexError, OverflowError, RecursionError):
            continue
    return marked
