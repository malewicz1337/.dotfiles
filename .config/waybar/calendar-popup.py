from pathlib import Path

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gtk, GtkLayerShell

from month_view import MonthView


def toggle(app):
    window = app.get_active_window()
    if window is not None:
        window.destroy()
        return

    window = Gtk.ApplicationWindow(application=app, title="Calendar")
    window.set_name("calendar-overlay")
    screen = window.get_screen()
    window.set_visual(screen.get_rgba_visual())
    style = Gtk.CssProvider()
    style.load_from_path(str(Path(__file__).with_name("calendar.css")))
    Gtk.StyleContext.add_provider_for_screen(screen, style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    GtkLayerShell.init_for_window(window)
    GtkLayerShell.set_namespace(window, "waybar-calendar")
    GtkLayerShell.set_layer(window, GtkLayerShell.Layer.OVERLAY)
    GtkLayerShell.set_keyboard_mode(window, GtkLayerShell.KeyboardMode.EXCLUSIVE)
    GtkLayerShell.set_exclusive_zone(window, -1)
    for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
                 GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
        GtkLayerShell.set_anchor(window, edge, True)

    # A transparent backdrop consumes the dismissing click, including on the clock.
    backdrop = Gtk.EventBox(visible_window=False)

    def dismiss(*_):
        window.destroy()
        return True

    backdrop.connect("button-press-event", dismiss)
    window.add(backdrop)
    panel = Gtk.EventBox(visible_window=False, halign=Gtk.Align.CENTER, valign=Gtk.Align.START)
    panel.set_margin_top(40)
    panel.connect("button-press-event", lambda *_: True)
    backdrop.add(panel)
    view = MonthView()
    panel.add(view)

    def on_key_press(_, event):
        if event.keyval == Gdk.KEY_Escape:
            window.destroy()
            return True
        return False

    window.connect("key-press-event", on_key_press)
    window.show_all()
    view.focus_selected()


if __name__ == "__main__":
    app = Gtk.Application(application_id="local.waybar.Calendar")
    app.connect("activate", toggle)
    raise SystemExit(app.run())
