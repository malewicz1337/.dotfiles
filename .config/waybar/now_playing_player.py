from collections.abc import Callable
from dataclasses import dataclass
import sys

from gi.repository import Gio, GLib


MPRIS = "org.mpris.MediaPlayer2"
_PLAYERCTLD = "com.github.altdesktop.playerctld"
_ACTIONS = {"Previous": "can_previous", "PlayPause": "can_toggle", "Next": "can_next"}


def proxy(interface, flags=Gio.DBusProxyFlags.NONE):
    return Gio.DBusProxy.new_for_bus_sync(
        Gio.BusType.SESSION, flags, None, f"{MPRIS}.playerctld",
        "/org/mpris/MediaPlayer2", interface, None,
    )


def cached(proxy, name, default):
    value = proxy.get_cached_property(name)
    return default if value is None else value.unpack()


@dataclass(frozen=True, slots=True)
class Track:
    source: str
    title: str
    artist: str
    art_url: str
    playing: bool
    can_previous: bool
    can_toggle: bool
    can_next: bool


class Playback:
    def __init__(self, on_change: Callable[[Track | None], None]):
        self._on_change = on_change
        self._track = None
        self._switching_owner = None
        self._connections = []
        self._cancel = Gio.Cancellable()
        try:
            flags = Gio.DBusProxyFlags.DO_NOT_AUTO_START
            self._root = proxy(MPRIS, flags)
            self._player = proxy(f"{MPRIS}.Player", flags)
            self._manager = proxy(_PLAYERCTLD, flags)
        except GLib.Error as error:
            print(f"Now Playing: cannot connect to playerctld: {error.message}", file=sys.stderr)
        else:
            for endpoint in (self._root, self._player, self._manager):
                for signal in ("g-properties-changed", "notify::g-name-owner"):
                    self._connections.append((endpoint, endpoint.connect(signal, self._changed)))
            self._connections.append((self._manager, self._manager.connect("g-signal", self._signal)))
            self._track = self._snapshot()
        on_change(self._track)

    def _signal(self, _, owner, signal, parameters):
        if signal == "ActivePlayerChangeBegin":
            self._switching_owner = owner
            # The switch publishes full property sets, but doesn't invalidate omitted keys.
            for endpoint in (self._root, self._player):
                for name in endpoint.get_cached_property_names() or ():
                    endpoint.set_cached_property(name, None)
        elif signal == "ActivePlayerChangeEnd":
            self._switching_owner = None
            self._changed()

    def _snapshot(self):
        owner = self._manager.get_name_owner()
        names = cached(self._manager, "PlayerNames", ())
        status = cached(self._player, "PlaybackStatus", None)
        if (not owner or owner != self._player.get_name_owner() or owner != self._root.get_name_owner()
                or not names or status not in ("Playing", "Paused", "Stopped")):
            return None
        playing = status == "Playing"
        control = cached(self._player, "CanControl", False)
        metadata = cached(self._player, "Metadata", {})
        title = metadata.get("xesam:title", "")
        art_url = metadata.get("mpris:artUrl", "")
        artists = metadata.get("xesam:artist", [])
        if isinstance(artists, list):
            artists = ", ".join(name for name in artists if isinstance(name, str))
        return Track(
            source=cached(self._root, "Identity", "") or names[0].removeprefix(f"{MPRIS}."),
            title=title if isinstance(title, str) else "",
            artist=artists if isinstance(artists, str) else "",
            art_url=art_url if isinstance(art_url, str) else "",
            playing=playing,
            can_previous=control and cached(self._player, "CanGoPrevious", False),
            can_toggle=control and cached(self._player, "CanPause" if playing else "CanPlay", False),
            can_next=control and cached(self._player, "CanGoNext", False),
        )

    def _changed(self, *_):
        if self._switching_owner and self._switching_owner == self._manager.get_name_owner():
            return
        track = self._snapshot()
        if track != self._track:
            self._track = track
            self._on_change(track)

    def command(self, method: str) -> None:
        capability = _ACTIONS.get(method)
        if (not capability or not self._track or not getattr(self._track, capability)
                or self._switching_owner == self._player.get_name_owner()):
            return
        if method == "PlayPause":
            method = "Pause" if self._track.playing else "Play"
        self._player.call(method, None, Gio.DBusCallFlags.NO_AUTO_START, -1, self._cancel,
                          self._command_finished, method)

    def _command_finished(self, player, result, method):
        try:
            player.call_finish(result)
        except GLib.Error as error:
            if not self._cancel.is_cancelled():
                print(f"Now Playing: {method} failed: {error.message}", file=sys.stderr)

    def close(self) -> None:
        self._cancel.cancel()
        for endpoint, connection in self._connections:
            endpoint.disconnect(connection)
        self._connections.clear()
        self._track = None
        self._on_change = None
        self._root = self._player = self._manager = None
