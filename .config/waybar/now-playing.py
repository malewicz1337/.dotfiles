import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk, Pango

from now_playing_art import Artwork
from now_playing_player import Playback
from now_playing_waveform import Waveform
from status_popup import show_card


class NowPlaying(Gtk.Box):
    def __init__(self):
        super().__init__(spacing=12, name="now-playing-card")
        self.get_style_context().add_class("status-card")
        self.cover = Gtk.Image()
        self.add(self.cover)
        details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
        self.add(details)
        self.source = self.label(details, "media-source")
        self.title = self.label(details, "track-title")
        self.artist = self.label(details, "track-artist")
        self.waveform = Waveform()
        details.add(self.waveform)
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
        self.waveform.set_playing(bool(track and track.playing))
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

    card = NowPlaying()
    show_card(app, "Now Playing", "waybar-now-playing", "now-playing.css", card)
    card.start()


if __name__ == "__main__":
    app = Gtk.Application(application_id="local.waybar.NowPlaying")
    app.connect("activate", toggle_card)
    raise SystemExit(app.run())
