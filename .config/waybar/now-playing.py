from pathlib import Path

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gtk, GtkLayerShell, Pango

from now_playing_art import Artwork
from now_playing_player import Playback


class NowPlaying(Gtk.EventBox):
    def __init__(self):
        super().__init__(visible_window=False, halign=Gtk.Align.END, valign=Gtk.Align.START)
        self.set_margin_top(40)
        self.set_margin_end(8)
        self.connect("button-press-event", lambda *_: True)
        row = Gtk.Box(spacing=12, name="now-playing-card")
        self.add(row)
        self.cover = Gtk.Image()
        row.add(self.cover)
        details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
        row.add(details)
        self.source = self.label(details, "media-source")
        self.title = self.label(details, "track-title")
        self.artist = self.label(details, "track-artist")
        self.controls = Gtk.Box(spacing=4)
        details.add(self.controls)
        self.previous = self.button("Previous", "Previous track", "media-skip-backward-symbolic")
        self.toggle = self.button("PlayPause", "Play", "media-playback-start-symbolic")
        self.toggle.set_name("play-pause")
        self.next = self.button("Next", "Next track", "media-skip-forward-symbolic")
        self.art_style = Gtk.CssProvider()
        self.toggle.get_style_context().add_provider(self.art_style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        self.art = Artwork(self.show_art)
        self.art_url = ""
        self.connect("notify::scale-factor", lambda *_: self.art.set(self.art_url, self.get_scale_factor()))

    @staticmethod
    def label(box, name):
        label = Gtk.Label(name=name, xalign=0, ellipsize=Pango.EllipsizeMode.END, max_width_chars=24)
        box.add(label)
        return label

    def button(self, method, name, icon):
        button = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
        button.get_accessible().set_name(name)
        button.set_tooltip_text(name)
        button.connect("clicked", lambda *_: self.playback.command(method))
        self.controls.add(button)
        return button

    def start(self):
        self.cover.hide()
        self.playback = Playback(self.update)
        self.connect("destroy", self.close)
        self.toggle.grab_focus()

    def close(self, *_):
        self.playback.close()
        self.art.close()

    def show_art(self, pixbuf, accent):
        if pixbuf is None:
            self.cover.clear()
            self.cover.hide()
            self.art_style.load_from_data(b"")
            return
        self.cover.set_from_surface(Gdk.cairo_surface_create_from_pixbuf(pixbuf, self.get_scale_factor(), None))
        self.cover.show()
        self.art_style.load_from_data(f"#play-pause {{ color: {accent}; }}".encode())

    def update(self, track):
        self.art_url = track.art_url if track else ""
        self.art.set(self.art_url, self.get_scale_factor())
        self.source.set_visible(bool(track))
        self.controls.set_visible(bool(track))
        self.artist.set_visible(bool(track and track.artist))
        title = (track.title or "Untitled track") if track else "No active player"
        self.title.set_text(title)
        self.title.set_tooltip_text(title if track else None)
        if not track:
            return
        self.source.set_text(track.source)
        self.artist.set_text(track.artist)
        self.artist.set_tooltip_text(track.artist or None)
        action = "Pause" if track.playing else "Play"
        self.toggle.get_image().set_from_icon_name(
            "media-playback-pause-symbolic" if track.playing else "media-playback-start-symbolic", Gtk.IconSize.BUTTON
        )
        self.toggle.get_accessible().set_name(action)
        self.toggle.set_tooltip_text(action)
        self.previous.set_sensitive(track.can_previous)
        self.toggle.set_sensitive(track.can_toggle)
        self.next.set_sensitive(track.can_next)


def toggle_card(app):
    window = app.get_active_window()
    if window is not None:
        window.destroy()
        return

    window = Gtk.ApplicationWindow(application=app, title="Now Playing", name="now-playing-overlay")
    window.set_visual(window.get_screen().get_rgba_visual())
    style = Gtk.CssProvider()
    style.load_from_path(str(Path(__file__).with_name("now-playing.css")))
    Gtk.StyleContext.add_provider_for_screen(window.get_screen(), style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    GtkLayerShell.init_for_window(window)
    GtkLayerShell.set_namespace(window, "waybar-now-playing")
    GtkLayerShell.set_layer(window, GtkLayerShell.Layer.OVERLAY)
    GtkLayerShell.set_keyboard_mode(window, GtkLayerShell.KeyboardMode.EXCLUSIVE)
    GtkLayerShell.set_exclusive_zone(window, -1)
    # Leaving the output unspecified places the layer on Hyprland's focused monitor.
    for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM, GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
        GtkLayerShell.set_anchor(window, edge, True)

    def dismiss(*_):
        window.destroy()
        return True

    backdrop = Gtk.EventBox(visible_window=False)
    backdrop.connect("button-press-event", dismiss)
    window.connect("key-press-event", lambda _, event: event.keyval == Gdk.KEY_Escape and dismiss())
    card = NowPlaying()
    backdrop.add(card)
    window.add(backdrop)
    window.show_all()
    card.start()


if __name__ == "__main__":
    app = Gtk.Application(application_id="local.waybar.NowPlaying")
    app.connect("activate", toggle_card)
    raise SystemExit(app.run())
