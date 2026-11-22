from html.parser import HTMLParser

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, Gtk, Pango


SERVICE = "org.freedesktop.Notifications"
PATH = "/fr/emersion/Mako"
INTERFACE = "fr.emersion.Mako"
DND = "do-not-disturb"


class _BodyText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag == "br":
            self.parts.append("\n")
        elif tag == "img":
            self.parts.append(dict(attrs).get("alt") or "")
        elif tag not in ("a", "b", "i", "u", "p"):
            self.parts.append(self.get_starttag_text())

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag == "p":
            self.parts.append("\n")
        elif tag not in ("a", "b", "i", "u", "br", "img"):
            self.parts.append(f"</{tag}>")


def _body_text(body):
    if "<" not in body and "&" not in body:
        return body.strip()
    parser = _BodyText()
    parser.feed(body)
    parser.close()
    return "".join(parser.parts).strip()


def _label(text, style=None):
    label = Gtk.Label(label=text, xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR,
                      max_width_chars=40)
    if style:
        label.get_style_context().add_class(style)
    return label


class NotificationDrawer(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8, name="notification-drawer")
        self.get_style_context().add_class("status-card")
        self.add(_label("Notifications", "card-title"))
        controls = Gtk.Box(spacing=10)
        self.mode_label = _label("Do Not Disturb")
        controls.pack_start(self.mode_label, True, True, 0)
        self.switch = Gtk.Switch(sensitive=False, valign=Gtk.Align.CENTER)
        self.switch.get_accessible().set_name("Do Not Disturb")
        self.switch_signal = self.switch.connect("notify::active", self._toggle)
        controls.add(self.switch)
        self.add(controls)

        self.rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        scroll = Gtk.ScrolledWindow(min_content_width=320, max_content_height=344,
                                    propagate_natural_height=True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(self.rows)
        self.add(scroll)
        self.rows.add(_label("Loading notifications…", "secondary"))
        self.snapshot = ()
        self.cancel = Gio.Cancellable()
        self.timer = 0
        self.subscription = 0
        self.reading = False
        self.dirty = False
        self.changing_mode = False
        self.connect("destroy", self._close)
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, self.cancel)
        except GLib.Error:
            self._render(None)
            return
        self.subscription = self.bus.signal_subscribe(
            SERVICE, "org.freedesktop.DBus.Properties", "PropertiesChanged", PATH, INTERFACE,
            Gio.DBusSignalFlags.NONE, self._refresh)
        # Mako 1.11 does not invalidate Notifications on same-ID replacements.
        self.timer = GLib.timeout_add_seconds(5, self._refresh)
        self._refresh()

    def _call(self, method, args, reply_type, ready, interface=INTERFACE):
        def finished(bus, result):
            try:
                reply = bus.call_finish(result).unpack()
            except GLib.Error:
                reply = None
            if not self.cancel.is_cancelled():
                ready(reply)

        self.bus.call(SERVICE, PATH, interface, method, args, GLib.VariantType.new(reply_type),
                      Gio.DBusCallFlags.NO_AUTO_START, 1500, self.cancel, finished)

    def _refresh(self, *_):
        if self.reading:
            self.dirty = True
            return GLib.SOURCE_CONTINUE
        self.reading = True
        self._call("GetAll", GLib.Variant("(s)", (INTERFACE,)), "(a{sv})", self._properties,
                   interface="org.freedesktop.DBus.Properties")
        return GLib.SOURCE_CONTINUE

    def _properties(self, reply):
        props = reply[0] if reply else {}
        modes = props.get("Modes")
        if not self.changing_mode:
            self.switch.set_sensitive(modes is not None)
            with self.switch.handler_block(self.switch_signal):
                self.switch.set_active(modes is not None and DND in modes)
        active = props.get("Notifications")
        if active is None:
            self._history(None, None)
            return
        self._call("ListHistory", None, "(aa{sv})", lambda result: self._history(result, active))

    def _history(self, reply, active):
        groups = None
        if reply is not None:
            # IDs increase at creation; Mako exposes no timestamp and may sort active rows by urgency.
            records = {item["id"]: item for item in reply[0]}
            records.update((item["id"], item) for item in active)
            groups = {}
            for number in sorted(records, reverse=True):
                item = records[number]
                app = item["app-name"] or item.get("desktop-entry") or "Other notifications"
                if app != "hardware-meter":
                    groups.setdefault(app, []).append((item["summary"], item["body"]))
        self._render(groups)
        self.reading = False
        if self.dirty:
            self.dirty = False
            self._refresh()

    def _render(self, groups):
        # Keep group order in the snapshot: a new arrival can move an app to the top.
        snapshot = list(groups.items()) if groups is not None else None
        if self.snapshot == snapshot:
            return
        self.snapshot = snapshot
        for row in self.rows.get_children():
            row.destroy()
        if not groups:
            message = "Notifications unavailable" if groups is None else "No recent notifications"
            self.rows.add(_label(message, "secondary"))
        else:
            for app, entries in groups.items():
                group = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
                self.rows.add(group)
                group.add(_label(app, "section-label"))
                for summary, body in entries:
                    row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                    group.add(row)
                    text = _body_text(body)
                    if summary or not text:
                        row.add(_label(summary or "Notification"))
                    if text:
                        row.add(_label(text, "secondary"))
        self.rows.show_all()

    def _toggle(self, switch, _):
        wanted = switch.get_active()
        self.changing_mode = True
        switch.set_sensitive(False)

        def got_modes(reply):
            if reply is None:
                self._mode_changed(None)
                return
            modes = reply[0]
            if (DND in modes) == wanted:
                self._mode_changed(())
                return
            modes = [*modes, DND] if wanted else [mode for mode in modes if mode != DND]
            self._call("SetModes", GLib.Variant("(as)", (modes,)), "()", self._mode_changed)

        # Mako has no add/remove D-Bus method; read current modes rather than a UI snapshot.
        self._call("ListModes", None, "(as)", got_modes)

    def _mode_changed(self, reply):
        self.changing_mode = False
        self.mode_label.set_text("Do Not Disturb" if reply is not None else "Couldn’t change Do Not Disturb")
        self.switch.set_sensitive(reply is not None)
        if reply is None:
            self._refresh()

    def _close(self, *_):
        self.cancel.cancel()
        if self.subscription:
            self.bus.signal_unsubscribe(self.subscription)
            self.subscription = 0
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        self.snapshot = None
