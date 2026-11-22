import json
import os

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gio, GioUnix, GLib, Gtk


class Waveform(Gtk.DrawingArea):
    def __init__(self):
        super().__init__(name="track-waveform", height_request=16, no_show_all=True)
        self.playing = False
        self.events = self.query = self.capture = None
        self.timer = 0
        self.samples = b""
        self.launcher = Gio.SubprocessLauncher.new(Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
        self.launcher.setenv("LC_ALL", "C.UTF-8", True)
        self.settings = self.get_settings()
        self.animation_signal = self.settings.connect("notify::gtk-enable-animations", self._sync)
        self.connect("destroy", self._close)
        self.connect("draw", self._draw)

    def set_playing(self, playing):
        if self.playing != playing:
            self.playing = playing
            self._sync()

    def _sync(self, *_):
        if not self.playing or not self.settings.get_property("gtk-enable-animations"):
            self._stop()
        elif self.events is None:
            try:
                self.events = self.launcher.spawnv(["pactl", "--format=json", "subscribe"])
                stream = Gio.DataInputStream.new(self.events.get_stdout_pipe())
                stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self._event, self.events)
                self._refresh()
            except GLib.Error:
                self._stop()

    def _event(self, stream, result, events):
        if events != self.events:
            return
        try:
            line, _ = stream.read_line_finish_utf8(result)
            if not line:
                self._stop()
                return
            if json.loads(line)["on"] == "server":
                self._refresh()
            stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self._event, events)
        except (GLib.Error, ValueError, KeyError, TypeError):
            self._stop()

    def _refresh(self):
        if self.query is not None:
            self.query.force_exit()
        self.query = self.launcher.spawnv(["pactl", "get-default-sink"])
        self.query.communicate_utf8_async(None, None, self._route, None)

    def _route(self, process, result, sink):
        if process != self.query:
            return
        self.query = None
        try:
            _, text, _ = process.communicate_utf8_finish(result)
            if not process.get_successful():
                self._stop_capture()
                return
            if sink is None:
                self.query = self.launcher.spawnv(["pactl", "--format=json", "list", "sinks"])
                self.query.communicate_utf8_async(None, None, self._route, text.strip())
                return
            monitor = next((item["monitor_source"] for item in json.loads(text) if item["name"] == sink), None)
            if self.capture and monitor == self.monitor:
                return
            self._stop_capture()
            if isinstance(monitor, str) and monitor and not monitor.startswith("@"):
                # Only the sink's published monitor; forbid WirePlumber from moving or rescuing this stream.
                self.capture = self.launcher.spawnv([
                    "parec", f"--device={monitor}", "--property=stream.capture.sink=true",
                    "--property=node.dont-fallback=true", "--property=node.dont-move=true",
                    "--property=node.dont-reconnect=true", "--raw", "--channels=1", "--format=u8",
                    "--rate=8000", "--latency-msec=40", "--client-name=Now Playing waveform",
                ])
                self.monitor = monitor
                self.fd = GioUnix.FileDescriptorBased.get_fd(self.capture.get_stdout_pipe())
                os.set_blocking(self.fd, False)
                self.timer = GLib.timeout_add(40, self._frame)
        except (GLib.Error, OSError, ValueError, KeyError, TypeError):
            self._stop_capture()

    def _frame(self):
        try:
            data = os.read(self.fd, 65536)
        except BlockingIOError:
            data = None
        except OSError:
            data = b""
        if data == b"":
            self.timer = 0
            self._stop_capture()
            return GLib.SOURCE_REMOVE
        # Draw the most recent 12 ms, never replay a backlog after a stalled frame.
        samples = data[-96:] if data else b""
        if samples != self.samples:
            self.samples = samples
            self.show()
            self.queue_draw()
        return GLib.SOURCE_CONTINUE

    def _draw(self, _, cr):
        width = self.get_allocated_width()
        mid = self.get_allocated_height() / 2
        Gdk.cairo_set_source_rgba(cr, self.get_style_context().get_color(self.get_state_flags()))
        cr.set_line_width(1.25)
        if len(self.samples) < 2:
            cr.move_to(0, mid)
            cr.line_to(width, mid)
        else:
            step = width / (len(self.samples) - 1)
            for index, value in enumerate(self.samples):
                cr.line_to(index * step, mid - (value - 128) * (mid - 1) / 128)
        cr.stroke()
        return False

    def _stop_capture(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        if self.capture is not None:
            self.capture.force_exit()
            self.capture = None
        self.samples = b""
        self.hide()

    def _stop(self):
        self._stop_capture()
        if self.query is not None:
            self.query.force_exit()
            self.query = None
        if self.events is not None:
            self.events.force_exit()
            self.events = None

    def _close(self, *_):
        self.settings.disconnect(self.animation_signal)
        self._stop()
