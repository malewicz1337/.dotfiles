import os
import stat
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from threading import Event
from urllib.parse import unquote_to_bytes, urlsplit

import gi
from PIL import Image, ImageOps

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, GLib

ART_SIZE = 88
_MAX_BYTES = 16 * 1024 * 1024
_MAX_PIXELS = 16_000_000
_LIGHTEST_SURFACE = (59, 66, 82)  # Nord button hover background, #3b4252


def _local_image(uri):
    url = urlsplit(uri)
    if url.scheme != "file" or url.netloc.lower() not in ("", "localhost") or url.query or url.fragment:
        return None
    path = unquote_to_bytes(url.path)
    if not path.startswith(b"/") or path.startswith(b"//"):
        return None

    # Pin the inode without opening a pipe/device, even if a symlink changes underneath us.
    fd = os.open(path, os.O_PATH)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= _MAX_BYTES:
            return None
        with open(f"/proc/self/fd/{fd}", "rb") as source:
            return BytesIO(source.read(info.st_size))
    finally:
        os.close(fd)


def _luminance(rgb):
    channels = (c / 255 for c in rgb)
    linear = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels)
    return sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), linear))


def _accent(cover):
    small = cover.resize((32, 32), Image.Resampling.BOX)
    sample = Image.new("RGB", small.size, _LIGHTEST_SURFACE)
    sample.paste(small, mask=small.getchannel("A"))
    colors = sample.quantize(8).convert("RGB").getcolors()
    _, rgb = max(colors, key=lambda item: item[0] * (24 + max(item[1]) - min(item[1])))
    minimum = 4.5 * (_luminance(_LIGHTEST_SURFACE) + 0.05) - 0.05
    while _luminance(rgb) < minimum:
        rgb = tuple(c + (255 - c + 3) // 4 for c in rgb)
    return "#" + bytes(rgb).hex()


class Artwork:
    def __init__(self, on_ready):
        self._on_ready = on_ready
        self._worker = ThreadPoolExecutor(max_workers=1)
        self._key = None
        self._cancel = None

    def set(self, uri, scale):
        size = ART_SIZE * min(8, max(1, scale))
        key = (uri, size)
        if self._on_ready is None or self._key == key:
            return
        self._key = key
        if self._cancel is not None:
            self._cancel.set()
        cancel = self._cancel = Event()
        self._on_ready(None, None)
        if uri and not cancel.is_set():
            self._worker.submit(self._load, uri, size, cancel)

    def _load(self, uri, size, cancel):
        if cancel.is_set():
            return
        try:
            data = _local_image(uri)
            if data is None or cancel.is_set():
                return
            with data, Image.open(data, formats=("JPEG", "PNG", "WEBP", "GIF")) as source:
                if source.width * source.height > _MAX_PIXELS:
                    return
                source.draft("RGB", (size, size))
                cover = ImageOps.fit(source, (size, size), Image.Resampling.LANCZOS).convert("RGBA")
            if cancel.is_set():
                return
            accent = _accent(cover)
            pixels = GLib.Bytes.new(cover.tobytes())
            pixbuf = GdkPixbuf.Pixbuf.new_from_bytes(pixels, GdkPixbuf.Colorspace.RGB, True,
                                                     8, size, size, size * 4)
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            return
        if not cancel.is_set():
            GLib.idle_add(self._deliver, cancel, pixbuf, accent)

    def _deliver(self, cancel, pixbuf, accent):
        if not cancel.is_set():
            self._on_ready(pixbuf, accent)
        return GLib.SOURCE_REMOVE

    def close(self):
        if self._cancel is not None:
            self._cancel.set()
        self._on_ready = None
        self._worker.shutdown(wait=False, cancel_futures=True)
