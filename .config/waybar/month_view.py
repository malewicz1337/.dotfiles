from calendar import day_abbr, monthrange
from datetime import date

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk

from calendar_events import event_days


_DAY_STEPS = {
    Gdk.KEY_Left: -1, Gdk.KEY_Right: 1,
    Gdk.KEY_Up: -7, Gdk.KEY_Down: 7,
    Gdk.KEY_KP_Left: -1, Gdk.KEY_KP_Right: 1,
    Gdk.KEY_KP_Up: -7, Gdk.KEY_KP_Down: 7,
}
_LAST_ORDINAL = date.max.toordinal()


class MonthView(Gtk.Box):
    def __init__(self, open_day, events_directory):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_name("month-view")
        self.set_size_request(334, -1)
        self._selected = date.today()
        self._open_day = open_day
        self._events_directory = events_directory
        self._start = None

        header = Gtk.Box()
        self.pack_start(header, False, False, 0)
        self._previous = Gtk.Button(label="‹")
        self._next = Gtk.Button(label="›")
        for button, step, name in ((self._previous, -1, "Previous month"),
                                   (self._next, 1, "Next month")):
            button.get_accessible().set_name(name)
            button.set_tooltip_text(name)
            button.connect("clicked", self._move_month, step)
        self._title = Gtk.Label()
        self._title.get_style_context().add_class("month-title")
        header.pack_start(self._previous, False, False, 0)
        header.pack_start(self._title, True, True, 0)
        header.pack_start(self._next, False, False, 0)

        grid = Gtk.Grid(column_homogeneous=True)
        self.pack_start(grid, False, False, 0)
        for col, text in enumerate(("Wk", *day_abbr)):
            label = Gtk.Label(label=text)
            label.get_style_context().add_class("weekday")
            grid.attach(label, col, 0, 1, 1)
        self._weeks = []
        self._days = []
        for row in range(6):
            week = Gtk.Label()
            week.get_style_context().add_class("week-number")
            grid.attach(week, 0, row + 1, 1, 1)
            self._weeks.append(week)
            for col in range(7):
                button = Gtk.Button()
                button.get_style_context().add_class("day")
                button.connect("clicked", self._click_day, len(self._days))
                button.connect("key-press-event", self._key_day)
                grid.attach(button, col + 1, row + 1, 1, 1)
                self._days.append(button)

        footer = Gtk.Box(spacing=6)
        footer.get_style_context().add_class("calendar-footer")
        self.pack_start(footer, False, False, 0)
        self._date_label = Gtk.Label(xalign=0)
        footer.pack_start(self._date_label, True, True, 0)
        today = Gtk.Button(label="Today")
        today.connect("clicked", lambda _: self._select(date.today()))
        footer.pack_end(today, False, False, 0)
        self._refresh()

    def focus_selected(self):
        self._days[self._selected.toordinal() - self._start].grab_focus()

    def _select(self, value):
        self._selected = value
        self._refresh()
        self.focus_selected()

    def _move_month(self, button, step):
        current = self._selected
        year, month = divmod(current.year * 12 + current.month - 1 + step, 12)
        month += 1
        self._selected = date(year, month, min(current.day, monthrange(year, month)[1]))
        self._refresh()
        if not button.get_sensitive():
            self.focus_selected()

    def _click_day(self, button, index):
        self._select(date.fromordinal(self._start + index))
        self._open_day(self._selected)

    def _key_day(self, button, event):
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            button.clicked()
            return True
        step = _DAY_STEPS.get(event.keyval)
        if step is None:
            return False
        ordinal = self._selected.toordinal() + step
        if 1 <= ordinal <= _LAST_ORDINAL:
            self._select(date.fromordinal(ordinal))
        return True

    def _refresh(self):
        selected = self._selected
        first = selected.replace(day=1)
        start = first.toordinal() - first.weekday()
        if start != self._start:
            last = min(start + len(self._days) - 1, _LAST_ORDINAL)
            self._event_days = event_days(self._events_directory, date.fromordinal(start),
                                          date.fromordinal(last))
            self._start = start
        self._previous.set_sensitive(first != date.min)
        self._next.set_sensitive((selected.year, selected.month) != (9999, 12))
        self._title.set_text(selected.strftime("%B %Y"))
        self._date_label.set_text(selected.strftime("%a, %d %b %Y"))
        today = date.today()
        for row, week in enumerate(self._weeks):
            ordinal = self._start + 7 * row
            number = date.fromordinal(ordinal).isocalendar().week if ordinal <= _LAST_ORDINAL else None
            week.set_text(str(number) if number else "")
        for index, button in enumerate(self._days):
            ordinal = self._start + index
            day = date.fromordinal(ordinal) if ordinal <= _LAST_ORDINAL else None
            button.set_sensitive(day is not None)
            button.set_can_focus(day == selected)
            button.set_label(str(day.day) if day else "")
            name = day.strftime("%A, %d %B %Y") if day else ""
            if day == today:
                name += ", today"
            if day == selected:
                name += ", selected"
            has_events = day in self._event_days
            if has_events:
                name += ", has calendar events"
            button.set_tooltip_text(name if has_events else None)
            button.get_accessible().set_name(name)
            style = button.get_style_context()
            for cls, active in (("today", day == today), ("selected", day == selected),
                                ("has-events", has_events),
                                ("other-month", day is None or day.month != selected.month)):
                if active:
                    style.add_class(cls)
                else:
                    style.remove_class(cls)
