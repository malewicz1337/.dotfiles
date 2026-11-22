import json
from dataclasses import dataclass
from threading import Thread

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, Gtk, Pango


@dataclass(frozen=True, slots=True)
class Route:
    kind: str
    device: str
    port: str | None
    title: str
    detail: str
    selected: bool

    @property
    def key(self):
        return self.kind, self.device, self.port


def device_routes(kind, devices, default):
    for device in devices:
        # pactl calls pa_source_info.monitor_of_sink_name "monitor_source".
        if kind == "source" and device["monitor_source"]:
            continue
        name = device["name"]
        description = device["description"] or name
        if not device["ports"]:
            yield Route(kind, name, None, description, "", name == default)
        for port in device["ports"]:
            if port["availability"] == "not available":
                continue
            selected = name == default and port["name"] == device["active_port"]
            yield Route(kind, name, port["name"], port["description"] or port["name"], description, selected)


def pactl_launcher():
    flags = Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE
    launcher = Gio.SubprocessLauncher.new(flags)
    # pactl localizes JSON availability and subscription facility values.
    launcher.setenv("LC_ALL", "C.UTF-8", True)
    return launcher


def update_routes(cancel, choice):
    launcher = pactl_launcher()

    def pactl(*args):
        cancel.set_error_if_cancelled()
        process = launcher.spawnv(["pactl", "--format=json", "--", *args])
        try:
            _, stdout, _ = process.communicate_utf8(None, cancel)
        except GLib.Error:
            process.force_exit()
            raise
        if not process.get_successful():
            raise RuntimeError("pactl command failed")
        return json.loads(stdout) if stdout else None

    message = ""
    if choice is not None:
        try:
            if choice.port is not None:
                pactl(f"set-{choice.kind}-port", choice.device, choice.port)
            # WirePlumber owns stream-following policy, including explicit targets.
            pactl(f"set-default-{choice.kind}", choice.device)
        except (GLib.Error, RuntimeError):
            message = "Could not switch devices. Check the connection and try again."

    info = pactl("info")
    routes = []
    for kind in ("sink", "source"):
        devices = pactl("list", kind + "s")
        routes.extend(device_routes(kind, devices, info[f"default_{kind}_name"]))
    return routes, message


def label(text, style, **properties):
    widget = Gtk.Label(label=text, xalign=0, **properties)
    widget.get_style_context().add_class(style)
    return widget


class AudioCard(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.get_style_context().add_class("status-card")
        self.add(label("Audio devices", "card-title"))
        self.scroll = Gtk.ScrolledWindow(propagate_natural_height=True, max_content_height=334)
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroll.set_no_show_all(True)
        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.scroll.add(self.list_box)
        self.add(self.scroll)
        self.message = label("", "secondary", wrap=True, max_width_chars=34)
        self.message.set_no_show_all(True)
        self.add(self.message)
        self.retry = Gtk.Button(label="Reconnect", halign=Gtk.Align.START)
        self.retry.connect("clicked", self._connect)
        self.retry.set_no_show_all(True)
        self.add(self.retry)
        self.monitor = self.query = None
        self.dirty = False
        self.routes = None
        self.buttons = {}
        self.return_focus = None
        self.connect("destroy", self._stop)
        self._connect()

    def _status(self, message):
        self.message.set_text(message)
        self.message.set_visible(bool(message))

    def _stop(self, *_):
        if self.monitor is not None:
            self.monitor.force_exit()
            self.monitor = None
        if self.query is not None:
            self.query.cancel()
            self.query = None
        self.dirty = False

    def _offline(self):
        self._stop()
        self.scroll.hide()
        self._status("Audio service unavailable.")
        self.retry.show()

    def _connect(self, *_):
        self.retry.hide()
        self.switch_error = ""
        self._status("Finding audio devices…")
        try:
            self.monitor = pactl_launcher().spawnv(["pactl", "--format=json", "subscribe"])
        except GLib.Error:
            self._offline()
            return
        stream = Gio.DataInputStream.new(self.monitor.get_stdout_pipe())
        stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self._event, self.monitor)
        self._refresh()

    def _event(self, stream, result, monitor):
        if monitor != self.monitor:
            return
        try:
            line, _ = stream.read_line_finish_utf8(result)
            if not line:
                self._offline()
                return
            if json.loads(line)["on"] in ("card", "server", "sink", "source"):
                self._refresh()
        except (GLib.Error, ValueError, KeyError):
            self._offline()
            return
        stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self._event, monitor)

    def _refresh(self, choice=None):
        if self.query is not None:
            if choice is None:
                self.dirty = True
                return
            self.query.cancel()
        cancel = self.query = Gio.Cancellable()
        self.dirty = False

        def work():
            try:
                routes, message = update_routes(cancel, choice)
            except (GLib.Error, RuntimeError, ValueError, KeyError, TypeError):
                routes, message = None, ""
            if not cancel.is_cancelled():
                GLib.idle_add(self._loaded, cancel, routes, message)

        Thread(target=work, daemon=True).start()

    def _loaded(self, cancel, routes, message):
        if self.query != cancel:
            return
        self.query = None
        if routes is None:
            self._offline()
            return
        if self.routes != routes:
            self._render(routes)
            self.routes = routes
        self.list_box.set_sensitive(True)
        self.scroll.show()
        if self.return_focus in self.buttons:
            self.buttons[self.return_focus].grab_focus()
        self.return_focus = None
        self.switch_error = message or self.switch_error
        self._status(self.switch_error)
        if self.dirty:
            self._refresh()

    def _choose(self, button, route):
        if route.selected:
            return
        if button.has_focus():
            self.return_focus = route.key
        self.list_box.set_sensitive(False)
        self.switch_error = ""
        self._status("Switching device…")
        self._refresh(route)

    def _render(self, routes):
        for key, button in self.buttons.items():
            if button.has_focus():
                self.return_focus = key
                break
        self.buttons.clear()
        for child in self.list_box.get_children():
            child.destroy()
        for kind, heading, empty in (("sink", "Output", "No outputs available"),
                                     ("source", "Input", "No inputs available")):
            self.list_box.add(label(heading, "section-label"))
            choices = [route for route in routes if route.kind == kind]
            if not choices:
                self.list_box.add(label(empty, "secondary"))
            elif kind == "source":
                self.list_box.add(label("Changing input can affect active recordings.", "secondary",
                                        wrap=True, max_width_chars=34))
            for route in choices:
                button = Gtk.Button()
                button.get_style_context().add_class("route-row")
                row = Gtk.Box(spacing=8)
                button.add(row)
                names = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                row.pack_start(names, True, True, 0)
                title = Gtk.Label(label=route.title, xalign=0, max_width_chars=30,
                                  ellipsize=Pango.EllipsizeMode.END)
                names.add(title)
                accessible = f"{heading}: {route.title}"
                if route.detail:
                    names.add(label(route.detail, "secondary", max_width_chars=30,
                                    ellipsize=Pango.EllipsizeMode.END))
                    accessible += f", {route.detail}"
                if route.selected:
                    row.add(label("Default", "selected-device"))
                    accessible += ", default"
                button.set_tooltip_text(accessible)
                button.get_accessible().set_name(accessible)
                button.connect("clicked", self._choose, route)
                self.buttons[route.key] = button
                self.list_box.add(button)
        self.scroll.get_child().show_all()
