from gi.repository import Gio, GLib, GObject

try:
    from wifi_networks import NM, visible_networks
except (ImportError, ValueError):
    NM = None


_CLIENT_PROPS = {"nm-running", "devices", "connections", "wireless-enabled",
                 "wireless-hardware-enabled", "networking-enabled"}
_DEVICE_PROPS = {"state", "managed", "access-points", "active-access-point", "active-connection"}
_AP_PROPS = {"ssid", "strength", "flags", "wpa-flags", "rsn-flags", "mode"}


class Wifi:
    def __init__(self, view):
        self.view = view
        self.cancel = Gio.Cancellable()
        self.client = None
        self.devices = []
        self.networks = {}
        self.watches = {}
        self.idle = 0
        self.prompt_key = None
        self.pending = None
        self.tracked = None
        self.failure = None
        self.scanning = set()
        self.setting_power = False
        self.view.header("Wi-Fi", "Starting…" if NM else "libnm unavailable", None, self._power)
        self.view.action("Scan", self._scan, False)
        if NM:
            NM.Client.new_async(self.cancel, self._ready)

    def _ready(self, _, result):
        try:
            client = NM.Client.new_finish(result)
        except GLib.Error:
            if not self.cancel.is_cancelled():
                self.view.header("Wi-Fi", "NetworkManager unavailable", None, self._power)
            return
        if not self.cancel.is_cancelled():
            self.client = client
            self._refresh()

    def _queue(self, *_):
        if not self.idle and not self.cancel.is_cancelled():
            self.idle = GLib.idle_add(self._refresh)

    def _notified(self, _, prop, names):
        if prop.name in names:
            self._queue()

    def _watch(self, objects):
        for obj in self.watches.keys() - objects.keys():
            GObject.signal_handler_disconnect(obj, self.watches.pop(obj))
        for obj in objects.keys() - self.watches.keys():
            names = objects[obj]
            if names is None:
                handler = obj.connect("changed", self._queue)
            else:
                handler = obj.connect("notify", self._notified, names)
            self.watches[obj] = handler

    def _refresh(self):
        self.idle = 0
        client = self.client
        running = client.get_nm_running()
        self.devices = [d for d in client.get_devices() if isinstance(d, NM.DeviceWifi)] if running else []
        usable = [d for d in self.devices if d.get_managed()]
        powered = client.wireless_get_enabled()
        if not running:
            detail = "NetworkManager unavailable"
        elif not self.devices:
            detail = "No Wi-Fi adapter"
        elif not usable:
            detail = "Wi-Fi adapter unmanaged"
        elif not client.networking_get_enabled():
            detail = "Networking disabled"
        elif not client.wireless_hardware_get_enabled():
            detail = "Hardware switch off"
        else:
            detail = "" if powered else "Wi-Fi off"
        can_toggle = bool(usable and client.networking_get_enabled() and client.wireless_hardware_get_enabled())
        enabled = usable if can_toggle and powered else []
        profiles = [p for p in client.get_connections() if p.get_setting_wireless()] if enabled else []
        watches = {client: _CLIENT_PROPS, **dict.fromkeys(self.devices, _DEVICE_PROPS)}
        for device in enabled:
            watches.update(dict.fromkeys(device.get_access_points(), _AP_PROPS))
        watches.update(dict.fromkeys(profiles))
        self._watch(watches)
        self.networks = visible_networks(enabled, profiles)
        if self.pending and self.pending.device not in enabled:
            self._end_attempt()
        if self.prompt_key is not None:
            prompted = self.networks.get(self.prompt_key)
            if not prompted or prompted.connected:
                self._clear_prompt()
        if self.failure:
            failed_network = self.networks.get(self.failure[0])
            if not failed_network or failed_network.connected:
                self.failure = None
        ordered = sorted(self.networks.values(), key=lambda n: n.sort_key())
        if not detail:
            if ordered and ordered[0].connected:
                current = ordered[0]
                detail = f"{current.name} · {current.ap.get_strength()}%"
            elif ordered:
                count = len(ordered)
                detail = f"{count} network{'s' if count != 1 else ''}"
            else:
                detail = "No networks in range"
        self.view.header("Wi-Fi", detail, powered if can_toggle and not self.setting_power else None, self._power)
        self.view.action("Scanning…" if self.scanning else "Scan", self._scan, bool(enabled and not self.scanning))
        rows = []
        for net in ordered:
            busy = self.pending and self.pending.key == net.key
            detail = net.detail()
            if self.failure and self.failure[0] == net.key and not net.connected:
                detail = self.failure[1]
            if busy:
                detail = "Connecting…"
            click = None
            if not self.pending and not net.connected and not net.connecting:
                click = lambda key=net.key: self._click(key)
            rows.append((net.key, net.name, detail, "network-wireless-symbolic", net.connected, click))
        self.view.rows(rows)
        return GLib.SOURCE_REMOVE

    def _power(self, enabled):
        if self.setting_power:
            return
        self.setting_power = True
        self.view.status("")
        self.client.dbus_set_property(NM.DBUS_PATH, NM.DBUS_INTERFACE, "WirelessEnabled",
                                      GLib.Variant("b", enabled), -1, self.cancel, self._powered)
        self._queue()

    def _powered(self, client, result):
        self.setting_power = False
        try:
            client.dbus_set_property_finish(result)
        except GLib.Error:
            if not self.cancel.is_cancelled():
                self.view.status("Could not change Wi-Fi power. Check permissions.")
        self._queue()

    def _scan(self):
        self.view.status("")
        for device in self.devices:
            if device.get_managed() and device not in self.scanning:
                self.scanning.add(device)
                device.request_scan_async(self.cancel, self._scanned)
        self._queue()

    def _scanned(self, device, result):
        self.scanning.discard(device)
        try:
            device.request_scan_finish(result)
        except GLib.Error:
            if not self.cancel.is_cancelled():
                self.view.status("Scan unavailable. Try again shortly.")
        self._queue()

    def _click(self, key):
        net = self.networks.get(key)
        if not net or self.pending or net.connected:
            return
        self.view.status("")
        retry = self.failure and self.failure[0] == key
        if net.needs_editor or (retry and not net.personal and net.security != "open"):
            args = [f"--edit={net.profile.get_uuid()}"] if net.profile else ["--create", "--type=802-11-wireless"]
            try:
                Gio.Subprocess.new(["nm-connection-editor", *args], Gio.SubprocessFlags.NONE)
            except GLib.Error:
                self.view.status("Could not open the connection editor.")
            else:
                self.view.dismiss()
        elif net.personal and (not net.profile or retry):
            if self.prompt_key != key:
                self._password(key)
        else:
            self._start(net)

    def _password(self, key):
        self.prompt_key = key
        self.view.prompt(key, "Enter network password", accept="Connect", entry="password",
                         submit=lambda value: self._submit(key, value), cancel=self._clear_prompt)

    def _clear_prompt(self):
        if self.prompt_key is not None:
            self.prompt_key = None
            self.view.clear_prompt()
            self.view.status("")

    def _submit(self, key, value):
        net = self.networks.get(key)
        if self.prompt_key != key or not net or net.connected or self.pending:
            return
        if not net.password_valid(value):
            self.view.status("Enter a valid Wi-Fi password.")
            return
        self._start(net, value)

    def _start(self, net, password=None):
        self._clear_prompt()
        self.view.status("")
        self.pending = net
        self.failure = None
        self._queue()
        if net.profile and password is not None:
            clone = NM.SimpleConnection.new_clone(net.profile)
            clone.get_setting_wireless_security().props.psk = password
            args = GLib.Variant("a{sv}", {"version-id": GLib.Variant("t", net.profile.get_version_id())})
            net.profile.update2(clone.to_dbus(NM.ConnectionSerializationFlags.ALL),
                                NM.SettingsUpdate2Flags.NO_REAPPLY, args, self.cancel, self._updated, net)
        elif net.profile:
            self._activate(net)
        else:
            self.client.add_and_activate_connection_async(net.new_profile(password), net.device, net.ap.get_path(),
                                                         self.cancel, self._activated, net)

    def _updated(self, profile, result, net):
        try:
            profile.update2_finish(result)
        except GLib.Error as error:
            self._request_failed(net, error, "Could not update saved password · Retry")
            return
        if self.pending is net:
            self._activate(net)

    def _activate(self, net):
        self.client.activate_connection_async(net.profile, net.device, net.ap.get_path(),
                                              self.cancel, self._activated, net)

    def _activated(self, client, result, net):
        try:
            if net.profile:
                active = client.activate_connection_finish(result)
            else:
                active = client.add_and_activate_connection_finish(result)
        except GLib.Error as error:
            self._request_failed(net, error, "Could not start connection · Retry")
            return
        if self.pending is net:
            self.tracked = (active, active.connect("state-changed", self._state, net))
            self._state(active, active.get_state(), active.get_state_reason(), net)

    def _request_failed(self, net, error, default):
        if self.pending is not net:
            return
        name = Gio.DBusError.get_remote_error(error) or Gio.DBusError.encode_gerror(error)
        code = name.rsplit(".", 1)[-1]
        if code in {"NoSecrets", "InvalidSecrets", "InvalidPassword", "LoginFailed", "AuthenticationFailed"}:
            self._failed(net, "Authentication failed · Retry", password=True)
        elif code in {"PermissionDenied", "AccessDenied", "NotAuthorized", "AuthFailed", "ReadOnlyConnection"}:
            self._failed(net, "Permission denied · Check network permissions")
        else:
            self._failed(net, default)

    def _state(self, _, state, reason, net):
        if state == NM.ActiveConnectionState.ACTIVATED:
            self._end_attempt()
            self._queue()
        elif state == NM.ActiveConnectionState.DEACTIVATED:
            reasons = NM.ActiveConnectionStateReason
            if reason in (reasons.NO_SECRETS, reasons.LOGIN_FAILED):
                self._failed(net, "Authentication failed · Retry", password=True)
            elif reason == reasons.IP_CONFIG_INVALID:
                self._failed(net, "Could not obtain an IP address · Retry")
            else:
                self._failed(net, "Connection failed · Retry")

    def _failed(self, net, message, password=False):
        self._end_attempt()
        self.failure = (net.key, message)
        self._queue()
        if password and net.personal and net.key in self.networks:
            self._password(net.key)

    def _end_attempt(self):
        if self.tracked:
            active, handler = self.tracked
            GObject.signal_handler_disconnect(active, handler)
            self.tracked = None
        self.pending = None

    def close(self):
        self.cancel.cancel()
        self._end_attempt()
        self._watch({})
        if self.idle:
            GLib.source_remove(self.idle)
            self.idle = 0
        self._clear_prompt()
        self.networks.clear()
        self.devices.clear()
        self.scanning.clear()
        self.client = None
