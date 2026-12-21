import io
import math
import subprocess

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk


def bounds(start, end):
    x1, x2 = sorted((start[0], end[0]))
    y1, y2 = sorted((start[1], end[1]))
    return math.floor(x1), math.floor(y1), math.ceil(x2), math.ceil(y2)


def mark(cr, tool, start, end, width):
    if tool == "Mask":
        left, top, right, bottom = bounds(start, end)
        cr.set_source_rgb(0, 0, 0)
        cr.rectangle(left, top, right - left, bottom - top)
        cr.fill()
        return
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    if not length:
        return
    dx, dy = dx / length, dy / length
    head = min(width * 4, length * 0.6)
    bx, by = end[0] - dx * head, end[1] - dy * head
    cr.set_source_rgb(1, 0.24, 0.18)
    cr.set_line_width(width)
    cr.move_to(*start)
    cr.line_to(bx + dx * head * 0.35, by + dy * head * 0.35)
    cr.stroke()
    cr.move_to(*end)
    cr.line_to(bx - dy * head / 2, by + dx * head / 2)
    cr.line_to(bx + dy * head / 2, by - dx * head / 2)
    cr.close_path()
    cr.fill()


class AnnotationWindow(Gtk.ApplicationWindow):
    def __init__(self, app, png):
        try:
            self.source = cairo.ImageSurface.create_from_png(io.BytesIO(png))
        except cairo.Error as error:
            raise OSError("Could not read capture") from error
        super().__init__(application=app, title="Annotate screenshot", name="screenshot-editor")
        self.set_default_size(840, 540)
        self.original = (0, 0, self.source.get_width(), self.source.get_height())
        self.view = self.original
        self.edits = []
        self.tool = "Mask"
        self.start = self.cursor = None
        self.keyboard = False
        self.width = max(3, min(14, min(self.original[2:]) / 190))

        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        layout.get_style_context().add_class("status-card")
        self.add(layout)
        tools = Gtk.Box(spacing=6)
        layout.add(tools)
        group = None
        for name in ("Mask", "Arrow", "Crop"):
            button = Gtk.RadioButton.new_with_label_from_widget(group, name)
            group = button
            button.set_mode(False)
            button.connect("toggled", self.select, name)
            tools.add(button)
        self.undo = Gtk.Button(label="Undo")
        self.undo.set_sensitive(False)
        self.undo.connect("clicked", self.undo_edit)
        tools.pack_end(self.undo, False, False, 0)

        self.canvas = Gtk.DrawingArea(can_focus=True, hexpand=True, vexpand=True)
        self.canvas.get_accessible().set_name("Screenshot canvas")
        self.canvas.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
                               Gdk.EventMask.BUTTON1_MOTION_MASK)
        self.canvas.connect("draw", self.draw)
        self.canvas.connect("button-press-event", self.press)
        self.canvas.connect("motion-notify-event", self.motion)
        self.canvas.connect("button-release-event", self.release)
        self.canvas.connect("key-press-event", self.canvas_key)
        layout.pack_start(self.canvas, True, True, 0)
        self.status = Gtk.Label(xalign=0, wrap=True)
        self.status.set_text("Drag on the image, or use arrow keys and Space to set both ends.")
        layout.add(self.status)
        actions = Gtk.Box(spacing=6)
        layout.add(actions)
        self.copy = Gtk.Button(label="Copy PNG")
        self.copy.get_style_context().add_class("suggested-action")
        self.copy.connect("clicked", self.export_png, app.copy_png, "copy")
        actions.pack_end(self.copy, False, False, 0)
        self.save = Gtk.Button(label="Save")
        self.save.connect("clicked", self.export_png, app.save_png, "save")
        actions.pack_end(self.save, False, False, 0)
        cancel = Gtk.Button(label="Cancel")
        cancel.connect("clicked", lambda _: self.destroy())
        actions.pack_end(cancel, False, False, 0)
        self.connect("key-press-event", self.window_key)
        self.canvas.grab_focus()

    def select(self, button, tool):
        if button.get_active():
            self.tool = tool
            self.reset_drag()

    def transform(self):
        l, t, r, b = self.view
        aw, ah = self.canvas.get_allocated_width(), self.canvas.get_allocated_height()
        scale = min(aw / (r - l), ah / (b - t))
        return scale, (aw - (r - l) * scale) / 2, (ah - (b - t) * scale) / 2

    def point(self, event, clamp):
        scale, ox, oy = self.transform()
        l, t, r, b = self.view
        x, y = l + (event.x - ox) / scale, t + (event.y - oy) / scale
        if not clamp and not (l <= x <= r and t <= y <= b):
            return None
        return max(l, min(r, x)), max(t, min(b, y))

    def paint(self, cr):
        l, t, r, b = self.view
        cr.rectangle(l, t, r - l, b - t)
        cr.clip()
        cr.set_source_surface(self.source)
        cr.paint()
        for tool, start, end in self.edits:
            if tool != "Crop":
                mark(cr, tool, start, end, self.width)

    def draw(self, canvas, cr):
        style = canvas.get_style_context()
        w, h = canvas.get_allocated_width(), canvas.get_allocated_height()
        Gtk.render_background(style, cr, 0, 0, w, h)
        scale, ox, oy = self.transform()
        cr.save()
        cr.translate(ox, oy)
        cr.scale(scale, scale)
        cr.translate(-self.view[0], -self.view[1])
        self.paint(cr)
        if self.start is not None:
            if self.tool == "Crop":
                l, t, r, b = bounds(self.start, self.cursor)
                cr.rectangle(*self.view[:2], self.view[2] - self.view[0], self.view[3] - self.view[1])
                cr.rectangle(l, t, r - l, b - t)
                cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
                cr.set_source_rgba(0, 0, 0, 0.6)
                cr.fill()
            else:
                mark(cr, self.tool, self.start, self.cursor, self.width)
        if self.keyboard and self.cursor and canvas.has_focus():
            x, y = self.cursor
            for line_width, shade in ((3, 0), (1, 1)):
                cr.set_line_width(line_width / scale)
                cr.set_source_rgb(shade, shade, shade)
                cr.move_to(x - 8 / scale, y)
                cr.line_to(x + 8 / scale, y)
                cr.move_to(x, y - 8 / scale)
                cr.line_to(x, y + 8 / scale)
                cr.stroke()
        cr.restore()
        if canvas.has_visible_focus():
            Gtk.render_focus(style, cr, 0, 0, w, h)
        return False

    def press(self, canvas, event):
        if event.button != 1:
            return False
        point = self.point(event, False)
        if point is not None:
            canvas.grab_focus()
            self.keyboard = False
            self.start = self.cursor = point
            self.copy.set_sensitive(False)
            self.save.set_sensitive(False)
            canvas.queue_draw()
        return True

    def motion(self, canvas, event):
        if self.start is not None and not self.keyboard:
            self.cursor = self.point(event, True)
            canvas.queue_draw()
        return True

    def release(self, _, event):
        if event.button == 1 and self.start is not None and not self.keyboard:
            self.cursor = self.point(event, True)
            self.apply_edit()
        return True

    def reset_drag(self):
        self.start = None
        self.copy.set_sensitive(True)
        self.save.set_sensitive(True)
        self.canvas.queue_draw()

    def apply_edit(self):
        start, end = self.start, self.cursor
        if self.tool == "Arrow":
            valid = start != end
        else:
            valid = start[0] != end[0] and start[1] != end[1]
        if valid:
            self.edits.append((self.tool, start, end))
            if self.tool == "Crop":
                self.view = bounds(start, end)
            self.undo.set_sensitive(True)
        self.reset_drag()

    def undo_edit(self, *_):
        if self.start is None and self.edits:
            self.edits.pop()
            self.view = next((bounds(a, b) for tool, a, b in reversed(self.edits) if tool == "Crop"), self.original)
            self.undo.set_sensitive(bool(self.edits))
        self.reset_drag()

    def canvas_key(self, _, event):
        moves = {Gdk.KEY_Left: (-1, 0), Gdk.KEY_Right: (1, 0), Gdk.KEY_Up: (0, -1), Gdk.KEY_Down: (0, 1)}
        if event.keyval not in moves and event.keyval != Gdk.KEY_space:
            return False
        if self.start is not None and not self.keyboard:
            return True
        self.keyboard = True
        l, t, r, b = self.view
        x, y = self.cursor or ((l + r) // 2, (t + b) // 2)
        if event.keyval in moves:
            dx, dy = moves[event.keyval]
            step = 10 if event.state & Gdk.ModifierType.SHIFT_MASK else 1
            self.cursor = max(l, min(r, x + dx * step)), max(t, min(b, y + dy * step))
        elif self.start is None:
            self.start = self.cursor = (x, y)
            self.copy.set_sensitive(False)
            self.save.set_sensitive(False)
        else:
            self.apply_edit()
        self.canvas.queue_draw()
        return True

    def window_key(self, _, event):
        if event.keyval == Gdk.KEY_Escape:
            self.destroy()
        elif event.state & Gdk.ModifierType.CONTROL_MASK and event.keyval == Gdk.KEY_z:
            self.undo_edit()
        else:
            return False
        return True

    def export_png(self, _, export, action):
        if self.start is not None:
            return
        l, t, r, b = self.view
        try:
            flattened = cairo.ImageSurface(cairo.FORMAT_ARGB32, r - l, b - t)
            cr = cairo.Context(flattened)
            cr.translate(-l, -t)
            self.paint(cr)
            with io.BytesIO() as png:
                flattened.write_to_png(png)
                export(png.getvalue())
        except (OSError, cairo.Error, subprocess.SubprocessError):
            self.status.set_text(f"Could not {action} the image. Your edits are still here.")
            return
        self.destroy()
