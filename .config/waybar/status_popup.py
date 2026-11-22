from pathlib import Path
import sys

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gio, Gtk, GtkLayerShell


def show_card(app, title, namespace, stylesheet, content, bar_height=0):
    window = Gtk.ApplicationWindow(application=app, title=title, name="status-overlay")
    screen = window.get_screen()
    window.set_visual(screen.get_rgba_visual())
    style = Gtk.CssProvider()
    style.load_from_path(str(Path(__file__).with_name(stylesheet)))
    Gtk.StyleContext.add_provider_for_screen(screen, style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    window.connect("destroy", lambda _: Gtk.StyleContext.remove_provider_for_screen(screen, style))

    GtkLayerShell.init_for_window(window)
    GtkLayerShell.set_namespace(window, namespace)
    GtkLayerShell.set_layer(window, GtkLayerShell.Layer.OVERLAY)
    GtkLayerShell.set_keyboard_mode(window, GtkLayerShell.KeyboardMode.EXCLUSIVE)
    GtkLayerShell.set_exclusive_zone(window, -1)
    for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
                 GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
        GtkLayerShell.set_anchor(window, edge, True)
    # Leave the bar clickable so the user can switch between device cards.
    GtkLayerShell.set_margin(window, GtkLayerShell.Edge.TOP, bar_height)

    def dismiss(*_):
        window.destroy()
        return True

    backdrop = Gtk.EventBox(visible_window=False)
    backdrop.connect("button-press-event", dismiss)
    window.connect("key-press-event", lambda _, event: event.keyval == Gdk.KEY_Escape and dismiss())
    panel = Gtk.EventBox(visible_window=False, halign=Gtk.Align.END, valign=Gtk.Align.START)
    panel.set_margin_top(40 - bar_height)
    panel.set_margin_end(8)
    panel.connect("button-press-event", lambda *_: True)
    panel.add(content)
    backdrop.add(panel)
    window.add(backdrop)
    window.show_all()
    return window


def select_card(app, command):
    args = command.get_arguments()[1:]
    titles = {"wifi": "Wi-Fi", "bluetooth": "Bluetooth", "audio": "Audio routing",
              "battery": "Battery", "notifications": "Notifications"}
    if len(args) != 1 or args[0] not in titles:
        return 2
    kind = args[0]
    title = titles[kind]
    window = app.get_active_window()
    if window:
        same = window.get_title() == title
        window.destroy()
        if same:
            return 0

    if kind == "audio":
        from audio_card import AudioCard
        content = AudioCard()
    elif kind == "battery":
        from battery_card import BatteryCard
        content = BatteryCard()
    elif kind == "notifications":
        from notification_drawer import NotificationDrawer
        content = NotificationDrawer()
    else:
        from connectivity import radio_card
        content = radio_card(kind)
    show_card(app, title, "waybar-device-card", "device-cards.css", content, bar_height=36)
    return 0


if __name__ == "__main__":
    app = Gtk.Application(application_id="local.waybar.DeviceCards", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
    app.connect("command-line", select_card)
    raise SystemExit(app.run(sys.argv))
