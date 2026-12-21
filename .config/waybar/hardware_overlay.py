from math import exp
from pathlib import Path

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell

_ICONS = {
    "brightness": "display-brightness-symbolic",
    "volume": "audio-volume-high-symbolic",
    "muted": "audio-volume-muted-symbolic",
}
_SEGMENTS = 32
_RESPONSE_US = 27_000


class Meter(Gtk.Window):
    def __init__(self):
        super().__init__(name="status-overlay", decorated=False, resizable=False, width_request=232)
        screen = self.get_screen()
        self.set_visual(screen.get_rgba_visual())
        self.input_shape_combine_region(cairo.Region())
        style = Gtk.CssProvider()
        style.load_from_path(str(Path(__file__).with_name("hardware-overlay.css")))
        Gtk.StyleContext.add_provider_for_screen(screen, style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.connect("destroy", self._close, screen, style)

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, "hardware-meter")
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.NONE)
        GtkLayerShell.set_exclusive_zone(self, -1)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, 40)

        self.revealer = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.CROSSFADE,
                                     transition_duration=120)
        self.revealer.connect("notify::child-revealed", self._transition_finished)
        self.add(self.revealer)
        self.card = Gtk.Box(spacing=9)
        self.card.get_style_context().add_class("status-card")
        self.revealer.add(self.card)
        self.symbol = Gtk.Image(pixel_size=16)
        self.card.add(self.symbol)
        self.strip = Gtk.DrawingArea(height_request=16, hexpand=True)
        self.strip.connect("draw", self._draw_strip)
        self.card.add(self.strip)
        self.readout = Gtk.Label(name="meter-readout", width_chars=4)
        self.card.add(self.readout)

        self.mode = None
        self.level = 0
        self.tick = self.timeout = 0

    def update_level(self, kind: str, percent: int, muted: bool, previous: int):
        mode = "muted" if muted else kind
        changed = mode != self.mode
        if changed:
            self.mode = mode
            self.card.set_name(mode)
            self.symbol.set_from_icon_name(_ICONS[mode], Gtk.IconSize.BUTTON)
        value = "Muted" if muted else f"{percent}%"
        self.readout.set_text(value)
        self.get_accessible().set_name(f"{kind.title()}: {value}")

        if self.tick and not changed:
            # Finish the old target's share of the frame before retargeting.
            self._interpolate(GLib.get_monotonic_time())
        self.target = 0 if muted else percent
        if changed:
            self.level = 0 if muted else previous
        if self.target == self.level or not self.get_settings().get_property("gtk-enable-animations"):
            if self.tick:
                self.strip.remove_tick_callback(self.tick)
                self.tick = 0
            self.level = self.target
            self.strip.queue_draw()
        elif not self.tick:
            self.lead = self.level
            self.last_frame = GLib.get_monotonic_time()
            self.tick = self.strip.add_tick_callback(self._advance)
        elif changed or (self.lead - self.level) * (self.target - self.lead) < 0:
            self.lead = self.level

        self.revealer.set_reveal_child(True)
        if not self.get_visible():
            self.show_all()
        if self.timeout:
            GLib.source_remove(self.timeout)
        self.timeout = GLib.timeout_add(1200, self._dismiss)

    def _interpolate(self, now):
        if now <= self.last_frame:
            return
        dt = (now - self.last_frame) / _RESPONSE_US
        self.last_frame = now
        # Two exponential stages preserve speed across repeats without overshooting.
        decay = exp(-dt)
        offset = self.lead - self.target
        self.lead = self.target + offset * decay
        self.level = self.target + (self.level - self.target + dt * offset) * decay

    def _advance(self, strip, clock):
        self._interpolate(clock.get_frame_time())
        if abs(self.level - self.target) < 0.03 or not self.get_settings().get_property("gtk-enable-animations"):
            self.level = self.target
            self.tick = 0
        strip.queue_draw()
        return bool(self.tick)

    def _draw_strip(self, strip, cr):
        style = self.card.get_style_context()
        active = style.get_color(self.card.get_state_flags())
        _, inactive = style.lookup_color("muted")
        inactive.alpha = 0.3
        width = strip.get_allocated_width() - 2
        height = strip.get_allocated_height()
        fill = _SEGMENTS * self.level / 100
        lit = int(fill)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_width(2.5)
        for first, last, color in ((0, lit, active), (lit, _SEGMENTS, inactive)):
            Gdk.cairo_set_source_rgba(cr, color)
            for index in range(first, last):
                x = 1 + (index + 0.5) * width / _SEGMENTS
                cr.move_to(x, 4.5)
                cr.line_to(x, height - 4.5)
            cr.stroke()
        if fill > lit:
            active.alpha *= fill - lit
            Gdk.cairo_set_source_rgba(cr, active)
            x = 1 + (lit + 0.5) * width / _SEGMENTS
            cr.move_to(x, 4.5)
            cr.line_to(x, height - 4.5)
            cr.stroke()
        if self.mode != "muted":
            _, marker = style.lookup_color("text")
            Gdk.cairo_set_source_rgba(cr, marker)
            cr.set_line_width(2)
            x = 1 + self.level * width / 100
            cr.move_to(x, 1)
            cr.line_to(x, height - 1)
            cr.stroke()

    def _dismiss(self):
        self.timeout = 0
        self.revealer.set_reveal_child(False)
        return GLib.SOURCE_REMOVE

    def _transition_finished(self, revealer, _):
        if not revealer.get_reveal_child() and not revealer.get_child_revealed():
            self.destroy()

    def _close(self, _, screen, style):
        if self.timeout:
            GLib.source_remove(self.timeout)
        Gtk.StyleContext.remove_provider_for_screen(screen, style)
