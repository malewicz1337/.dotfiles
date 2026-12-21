from math import isfinite

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, Gtk


SERVICE = "org.freedesktop.UPower"
ROOT = "/org/freedesktop/UPower"
BATTERY_TYPE = 2
STATES = {1: "Charging", 2: "Discharging", 3: "Empty", 4: "Fully charged",
          5: "Waiting to charge", 6: "Waiting to discharge"}


def proxy(path, interface):
    return Gio.DBusProxy.new_for_bus_sync(
        Gio.BusType.SYSTEM, Gio.DBusProxyFlags.GET_INVALIDATED_PROPERTIES,
        None, SERVICE, path, interface, None)


def value(device, name):
    prop = device.get_cached_property(name)
    return prop.unpack() if prop is not None else None


def duration(seconds):
    if seconds < 60:
        return "<1 min"
    hours, minutes = divmod(seconds // 60, 60)
    if not hours:
        return f"{minutes} min"
    return f"{hours} h {minutes} min" if minutes else f"{hours} h"


class BatteryCard(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.get_style_context().add_class("status-card")
        self.title = Gtk.Label(label="Battery", xalign=0)
        self.title.get_style_context().add_class("card-title")
        self.add(self.title)
        self.state = Gtk.Label(xalign=0)
        self.add(self.state)
        self.details = Gtk.Label(xalign=0)
        self.details.get_style_context().add_class("secondary")
        self.details.set_no_show_all(True)
        self.add(self.details)

        self.manager = self.batteries = None
        self.manager_handlers = []
        self.connect("destroy", self._close)
        try:
            self.manager = proxy(ROOT, SERVICE)
        except GLib.Error:
            self._render()
            return
        self.manager_handlers = [self.manager.connect("g-signal", self._device_changed),
                                 self.manager.connect("g-properties-changed", self._render),
                                 self.manager.connect("notify::g-name-owner", self._load_batteries)]
        self._load_batteries()

    def _device_changed(self, manager, sender, signal, args):
        if signal in ("DeviceAdded", "DeviceRemoved"):
            self._load_batteries()

    def _load_batteries(self, *_):
        self._drop_batteries()
        if self.manager.get_name_owner():
            try:
                paths, = self.manager.call_sync(
                    "EnumerateDevices", None, Gio.DBusCallFlags.NONE, -1, None).unpack()
                # Only physical system batteries expose health; exclude peripherals.
                devices = (proxy(path, SERVICE + ".Device") for path in sorted(paths))
                self.batteries = [device for device in devices
                                  if value(device, "Type") == BATTERY_TYPE and value(device, "PowerSupply")]
            except GLib.Error:
                self._render()
                return
            for device in self.batteries:
                device.connect("g-properties-changed", self._render)
        self._render()

    def _render(self, *_):
        battery = next((device for device in self.batteries or () if value(device, "IsPresent")), None)
        title = "Battery"
        lines = []
        if not self.manager or not self.manager.get_name_owner():
            state = "Power information unavailable"
        elif self.batteries is None:
            state = "Battery information unavailable"
        elif battery is None:
            state = "No battery detected"
        else:
            charge = value(battery, "Percentage")
            if charge is not None and 0 <= charge <= 100:
                title = f"Battery · {charge:.0f}%"
            mode = value(battery, "State")
            state = STATES.get(mode, "State unknown")
            if value(self.manager, "OnBattery") is False:
                state += " · External power"
            if mode in (1, 2):
                watts = value(battery, "EnergyRate")
                if watts and isfinite(watts):
                    lines.append(f"{'Charge' if mode == 1 else 'Discharge'} rate: {abs(watts):.1f} W")
                seconds = value(battery, "TimeToFull" if mode == 1 else "TimeToEmpty")
                if seconds and seconds > 0:
                    lines.append(f"Time to {'full' if mode == 1 else 'empty'}: {duration(seconds)}")
            health = value(battery, "Capacity")
            if not (health and 0 < health <= 100):
                full, design = value(battery, "EnergyFull"), value(battery, "EnergyFullDesign")
                health = 100 * full / design if full and full > 0 and design and design > 0 else None
            if health and isfinite(health):
                lines.append(f"Battery health: {health:.0f}%")
        self.title.set_text(title)
        self.state.set_text(state)
        self.details.set_text("\n".join(lines))
        self.details.set_visible(bool(lines))

    def _drop_batteries(self):
        for device in self.batteries or ():
            device.disconnect_by_func(self._render)
        self.batteries = None

    def _close(self, *_):
        self._drop_batteries()
        for handler in self.manager_handlers:
            self.manager.disconnect(handler)
        self.manager_handlers.clear()
        self.manager = None
