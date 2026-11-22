from dataclasses import dataclass

import gi

gi.require_version("NM", "1.0")
from gi.repository import GLib, NM


_AP = getattr(NM, "80211ApFlags")
_SECURITY = getattr(NM, "80211ApSecurityFlags")
_MODE = getattr(NM, "80211Mode")
_PERSONAL = {"wpa-psk", "sae"}
_LABELS = {"open": "Open", "wpa-psk": "WPA2 Personal", "sae": "WPA3 Personal",
           "enterprise": "Enterprise", "other": "Advanced security"}


def security_type(ap):
    rsn = ap.get_rsn_flags()
    flags = rsn | ap.get_wpa_flags()
    if ap.get_mode() != _MODE.INFRA:
        return "other"
    if flags & (_SECURITY.KEY_MGMT_802_1X | _SECURITY.KEY_MGMT_EAP_SUITE_B_192):
        return "enterprise"
    if rsn & _SECURITY.KEY_MGMT_SAE:
        return "sae"
    if rsn & _SECURITY.KEY_MGMT_PSK:
        return "wpa-psk"
    if flags or ap.get_flags() & _AP.PRIVACY:
        return "other"
    return "open"


@dataclass(slots=True)
class Network:
    key: tuple
    name: str
    security: str
    device: NM.DeviceWifi
    ap: NM.AccessPoint
    profile: NM.RemoteConnection | None
    connected: bool
    connecting: bool

    @property
    def personal(self):
        return self.security in _PERSONAL

    @property
    def needs_editor(self):
        return not self.profile and self.security in {"enterprise", "other"}

    def sort_key(self):
        return (not self.connected, not self.connecting, not self.profile,
                -self.ap.get_strength(), self.name.casefold(), self.key)

    def detail(self):
        state = ""
        if self.connected:
            state = "Connected"
        elif self.connecting:
            state = "Connecting…"
        elif self.profile:
            state = "Saved"
        if self.needs_editor:
            return f"{_LABELS[self.security]} · Set up in editor"
        return " · ".join(filter(None, (state, _LABELS[self.security], f"{self.ap.get_strength()}%")))

    def password_valid(self, password):
        security = self.profile.get_setting_wireless_security() if self.profile else None
        key_mgmt = security.get_key_mgmt() if security else self.security
        return bool(password) if key_mgmt == "sae" else NM.utils_wpa_psk_valid(password)

    def new_profile(self, password):
        profile = NM.SimpleConnection.new()
        connection = NM.SettingConnection.new()
        connection.props.id = self.name
        connection.props.uuid = NM.utils_uuid_generate()
        connection.props.type = NM.SETTING_WIRELESS_SETTING_NAME
        connection.add_permission("user", GLib.get_user_name(), None)
        profile.add_setting(connection)
        wireless = NM.SettingWireless.new()
        wireless.props.ssid = self.ap.get_ssid()
        profile.add_setting(wireless)
        if self.personal:
            security = NM.SettingWirelessSecurity.new()
            security.props.key_mgmt = self.security
            security.props.psk = password
            profile.add_setting(security)
        return profile


def visible_networks(devices, profiles):
    by_ssid = {}
    for profile in profiles:
        wireless = profile.get_setting_wireless()
        if wireless and wireless.get_ssid():
            by_ssid.setdefault(wireless.get_ssid().get_data(), []).append(profile)
    for matches in by_ssid.values():
        matches.sort(key=lambda p: (p.get_setting_connection().get_autoconnect_priority(),
                                    p.get_setting_connection().get_timestamp()), reverse=True)

    networks = {}
    for device in devices:
        active_ap = device.get_active_access_point()
        active = device.get_active_connection()
        state = device.get_state()
        for ap in device.get_access_points():
            ssid = ap.get_ssid()
            if not ssid or not (raw := ssid.get_data()) or not any(raw):
                continue
            security = security_type(ap)
            key = (raw, "personal" if security in _PERSONAL else security)
            profile = next((p for p in by_ssid.get(raw, ())
                            if ap.connection_valid(p) and device.connection_valid(p)), None)
            name = NM.utils_ssid_to_utf8(raw) or "Unnamed network"
            name = "".join(c if c.isprintable() else "�" for c in name)
            connected = ap == active_ap and state == NM.DeviceState.ACTIVATED
            connecting = bool(active and active.get_specific_object_path() == ap.get_path()
                              and active.get_state() == NM.ActiveConnectionState.ACTIVATING)
            network = Network(key, name, security, device, ap, profile, connected, connecting)
            if key not in networks or network.sort_key() < networks[key].sort_key():
                networks[key] = network
    return networks
