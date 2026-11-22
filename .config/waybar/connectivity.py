import sys

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, Gtk, Pango

from status_popup import show_card


def label(style, wrap=False):
    widget = Gtk.Label(xalign=0, max_width_chars=33)
    widget.get_style_context().add_class(style)
    if wrap:
        widget.set_line_wrap(True)
        widget.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    else:
        widget.set_ellipsize(Pango.EllipsizeMode.END)
    return widget


class DeviceRow(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.button = Gtk.Button()
        self.button.get_style_context().add_class("device-row")
        self.add(self.button)
        line = Gtk.Box(spacing=10)
        self.button.add(line)
        self.icon = Gtk.Image()
        line.add(self.icon)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        line.pack_start(text, True, True, 0)
        self.name = label("device-name")
        self.detail = label("secondary")
        text.add(self.name)
        text.add(self.detail)
        self.on_click = None
        self.button.connect("clicked", lambda _: self.on_click() if self.on_click else None)

    def update(self, name, detail, icon, active, on_click):
        self.on_click = on_click
        self.button.set_sensitive(on_click is not None)
        self.name.set_text(name)
        self.detail.set_text(detail)
        self.detail.set_visible(bool(detail))
        self.icon.set_from_icon_name(icon, Gtk.IconSize.BUTTON)
        self.button.get_accessible().set_name(f"{name}, {detail}" if detail else name)
        self.button.set_tooltip_text(name)
        style = self.get_style_context()
        if active:
            style.add_class("active-device")
        else:
            style.remove_class("active-device")


class Card(Gtk.Box):
    def __init__(self, kind):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8, name="connectivity-card")
        self.get_style_context().add_class("status-card")
        top = Gtk.Box(spacing=10)
        self.add(top)
        icon = "network-wireless-symbolic" if kind == "wifi" else "bluetooth-symbolic"
        top.add(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR))
        heading = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        top.pack_start(heading, True, True, 0)
        self.title = label("card-title")
        self.subtitle = label("secondary")
        heading.add(self.title)
        heading.add(self.subtitle)
        self.power = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.power.get_accessible().set_name("Wi-Fi power" if kind == "wifi" else "Bluetooth power")
        top.add(self.power)
        self.on_power = None
        self.power_signal = self.power.connect("notify::active", self._power_changed)
        self.scroll = Gtk.ScrolledWindow(propagate_natural_height=True, max_content_height=334)
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.scroll.add(self.list_box)
        self.add(self.scroll)
        self.message = label("secondary", wrap=True)
        self.message.set_no_show_all(True)
        self.add(self.message)
        self.footer = Gtk.Button(halign=Gtk.Align.START)
        self.footer.get_style_context().add_class("text-action")
        self.footer.set_no_show_all(True)
        self.add(self.footer)
        self.on_action = None
        self.footer.connect("clicked", lambda _: self.on_action() if self.on_action else None)
        self.devices = {}
        self.prompt_box = None
        self.prompt_row = None

    def _power_changed(self, switch, _):
        if self.on_power:
            self.on_power(switch.get_active())

    def header(self, title, detail, powered, on_power):
        self.title.set_text(title)
        self.subtitle.set_text(detail)
        self.subtitle.set_tooltip_text(detail)
        self.power.set_sensitive(powered is not None and on_power is not None)
        self.on_power = on_power
        with self.power.handler_block(self.power_signal):
            self.power.set_active(bool(powered))

    def action(self, label, callback, sensitive=True):
        self.footer.set_label(label)
        self.on_action = callback
        self.footer.set_sensitive(sensitive and callback is not None)
        self.footer.set_visible(bool(label))

    def status(self, message):
        self.message.set_text(message)
        self.message.set_visible(bool(message))

    def rows(self, items):
        remaining = set(self.devices)
        for index, (key, name, detail, icon, active, on_click) in enumerate(items):
            row = self.devices.get(key)
            if row is None:
                row = self.devices[key] = DeviceRow()
                self.list_box.add(row)
                row.show_all()
            else:
                remaining.remove(key)
            row.update(name, detail, icon, active, on_click)
            if self.list_box.child_get_property(row, "position") != index:
                self.list_box.reorder_child(row, index)
        for key in remaining:
            if self.prompt_row is self.devices[key]:
                self.clear_prompt()
            self.devices.pop(key).destroy()
        self.scroll.set_visible(bool(self.devices))

    def clear_prompt(self):
        if self.prompt_box is not None:
            box, row = self.prompt_box, self.prompt_row
            self.prompt_box = self.prompt_row = None
            box.destroy()
            if row.button.is_sensitive():
                row.button.grab_focus()

    def prompt(self, key, message, *, accept=None, submit=None, entry=None, cancel=None):
        self.clear_prompt()
        row = self.devices[key]
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.get_style_context().add_class("inline-prompt")
        self.prompt_box, self.prompt_row = box, row
        row.add(box)
        text = label("prompt-message", wrap=True)
        text.set_text(message)
        box.add(text)
        field = None
        if entry:
            field = Gtk.Entry()
            field.get_accessible().set_name(message)
            if entry == "password":
                field.set_visibility(False)
                field.set_input_purpose(Gtk.InputPurpose.PASSWORD)
                field.set_input_hints(Gtk.InputHints.NO_SPELLCHECK)
            elif entry == "digits":
                field.set_input_purpose(Gtk.InputPurpose.DIGITS)
            box.add(field)
        actions = Gtk.Box(spacing=4)
        box.add(actions)
        focus = field
        if accept and submit:
            button = Gtk.Button(label=accept)
            button.get_style_context().add_class("text-action")
            button.connect("clicked", lambda _: submit(field.get_text() if field else ""))
            if field:
                field.connect("activate", lambda _, target: target.clicked(), button)
            actions.add(button)
            focus = focus or button
        if cancel:
            button = Gtk.Button(label="Cancel")
            button.connect("clicked", lambda _: cancel())
            actions.add(button)
            if field is None:
                focus = button
        box.show_all()
        if focus:
            focus.grab_focus()

    def dismiss(self):
        self.get_toplevel().destroy()


def select_card(app, command):
    args = command.get_arguments()[1:]
    if len(args) != 1 or args[0] not in ("wifi", "bluetooth"):
        return 2
    kind = args[0]
    title = "Wi-Fi" if kind == "wifi" else "Bluetooth"
    window = app.get_active_window()
    if window:
        same = window.get_title() == title
        window.destroy()
        if same:
            return 0
    if kind == "wifi":
        from wifi_card import Wifi as Controller
    else:
        from bluetooth_card import Bluetooth as Controller
    card = Card(kind)
    window = show_card(app, title, "waybar-connectivity", "connectivity.css", card, bar_height=36)
    controller = Controller(card)
    window.connect("destroy", lambda _: controller.close())
    return 0


if __name__ == "__main__":
    app = Gtk.Application(application_id="local.waybar.Connectivity", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
    app.connect("command-line", select_card)
    raise SystemExit(app.run(sys.argv))
