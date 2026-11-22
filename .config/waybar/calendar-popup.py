from pathlib import Path
from urllib.parse import quote, urlencode

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gio, GLib, Gtk, GtkLayerShell

from month_view import MonthView


def day_uri(day):
    iso = day.isoformat()
    vault = Path.home() / "Documents" / "Obsidian Vault"
    days = vault / "Calendar" / "Days"
    if not days.is_dir():
        raise FileNotFoundError(f"Restore the planner folder: {days}")
    note = days / f"{iso}.md"
    params = {"vault": vault.name, "file": str(note.relative_to(vault))}
    if note.is_file():
        action = "open"
    elif note.exists():
        raise OSError(f"Move the non-note item at {note}")
    else:
        # Let Obsidian create and open the note without racing its file index.
        action = "new"
        params["content"] = (
            "[[Calendar/Planner|Week planner]]\n\n"
            f'```fc-calendar\nview: timeGridDay\ndefaultDate: "{iso}"\nweather: false\n```\n\n'
            "## Notes\n"
        )
    return f"obsidian://{action}?{urlencode(params, quote_via=quote)}"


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

    def open_day(day):
        try:
            # Dispatch before destroying the layer surface; GTK's parent-window export is async.
            context = window.get_display().get_app_launch_context()
            context.set_timestamp(Gtk.get_current_event_time())
            Gio.AppInfo.launch_default_for_uri(day_uri(day), context)
        except OSError as exc:
            error.set_text(str(exc))
        except GLib.Error as exc:
            error.set_text(f"Check the Obsidian URI handler: {exc.message}")
        else:
            window.destroy()
            return
        error.show()

    view = MonthView(open_day)
    error = Gtk.Label(wrap=True, max_width_chars=40, xalign=0)
    error.set_no_show_all(True)
    view.pack_end(error, False, False, 0)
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
