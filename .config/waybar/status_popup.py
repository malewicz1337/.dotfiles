from pathlib import Path

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gtk, GtkLayerShell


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
    # Connectivity indicators remain clickable so the user can switch cards directly.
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
