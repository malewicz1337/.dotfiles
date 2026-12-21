import sys

from gi.repository import Gdk, GLib
from PIL import Image


def texture(image):
    layout = Gdk.MemoryFormat.R8G8B8A8 if image.mode == "RGBA" else Gdk.MemoryFormat.R8G8B8
    pixels = GLib.Bytes.new(image.tobytes())
    return Gdk.MemoryTexture.new(*image.size, layout, pixels, image.width * len(image.mode))


def frames(path):
    try:
        with Image.open(path) as clip:
            while True:
                for index in range(clip.n_frames):
                    clip.seek(index)
                    yield texture(clip)
    except (OSError, EOFError, ValueError, Image.DecompressionBombError) as error:
        print(f"{path}: {error}", file=sys.stderr)


class LivePreviews:
    def __init__(self, deck, workers):
        self.deck = deck
        self.workers = workers
        self.frames = {}
        self.timer = None
        self.pending = {}
        self.clips = {}

    def start(self, paths, selected):
        self.clips = {path: frames(path) for path in paths}
        self.animate = self.deck.get_settings().get_property("gtk-enable-animations")
        self.select(selected)

    def select(self, path):
        self.selected = path
        self._fill()
        if self.animate and self.timer is None and path in self.clips:
            self.timer = GLib.timeout_add(50, self._advance)

    def _fill(self):
        # Keep initial decoding bounded so changes of focus can jump the queue.
        if len(self.pending) >= 2:
            return
        if self.selected in self.clips and self.selected not in self.frames:
            if self.selected not in self.pending:
                self._decode(self.selected)
            return
        for path in self.clips:
            if path not in self.frames and path not in self.pending:
                self._decode(path)
                break

    def _decode(self, path):
        work = self.workers.submit(next, self.clips[path], None)
        self.pending[path] = work
        work.add_done_callback(lambda result: GLib.idle_add(self._present, path, result))

    def _present(self, path, work):
        if self.pending.get(path) is not work:
            return GLib.SOURCE_REMOVE
        del self.pending[path]
        frame = work.result()
        if frame is None or not self.animate:
            del self.clips[path]
        first = path not in self.frames
        if frame is not None and (path == self.selected or first):
            self.frames[path] = frame
            self.deck.queue_draw()
        if first:
            self._fill()
        return GLib.SOURCE_REMOVE

    def _advance(self):
        if self.selected not in self.clips:
            self.timer = None
            return GLib.SOURCE_REMOVE
        if self.selected not in self.pending and len(self.pending) < 2:
            self._decode(self.selected)
        return GLib.SOURCE_CONTINUE

    def stop(self):
        if self.timer is not None:
            GLib.source_remove(self.timer)
            self.timer = None
        for work in self.pending.values():
            work.cancel()
        self.pending.clear()
        self.clips.clear()
        self.frames.clear()
