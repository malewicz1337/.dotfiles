from functools import partial
import re

from gi.repository import Gio, GLib

from bluetooth_agent import PairingAgent


_ADAPTER = 'org.bluez.Adapter1'
_DEVICE = 'org.bluez.Device1'
_ADDRESS = re.compile(r'(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}', re.I)


def _property(proxy, name, default=None):
    value = proxy.get_cached_property(name)
    return default if value is None else value.unpack()


def _send(bus, owner, path, interface, method, parameters=None, completed=None):
    def finish(connection, result):
        try:
            connection.call_finish(result)
        except GLib.Error as error:
            completed(Gio.DBusError.get_remote_error(error) or 'Unavailable')
        else:
            completed(None)

    bus.call(owner, path, interface, method, parameters, None, Gio.DBusCallFlags.NO_AUTO_START,
             120000 if method in ('Pair', 'Connect') else -1, None, finish if completed else None)


class Bluetooth:
    def __init__(self, view):
        self.view = view
        self.manager = self.adapter = self.power_request = None
        self.scan = None
        self.scan_state = ''
        self.device = self.agent = self.request = None
        self.operation = ''
        self.closed = False
        self.signals = []
        self.view.header('Bluetooth', 'Loading devices…', None, self._power)
        self.view.action('Discover devices', self._discover, False)
        Gio.DBusObjectManagerClient.new_for_bus(
            Gio.BusType.SYSTEM, Gio.DBusObjectManagerClientFlags.DO_NOT_AUTO_START,
            'org.bluez', '/', None, None, None, self._ready)

    def _ready(self, source, result):
        try:
            manager = Gio.DBusObjectManagerClient.new_for_bus_finish(result)
        except GLib.Error:
            if not self.closed:
                self._refresh()
            return
        if self.closed:
            return
        self.manager = manager
        for signal in ('object-added', 'object-removed', 'interface-added', 'interface-removed',
                       'notify::name-owner'):
            self.signals.append(manager.connect(signal, self._refresh))
        self.signals.append(manager.connect('interface-proxy-properties-changed', self._changed))
        self._refresh()

    def _changed(self, manager, obj, interface, changed, invalidated):
        if interface == self.scan and self.scan_state == 'owned':
            discovering = changed.lookup_value('Discovering', None)
            if discovering is not None and not discovering.get_boolean():
                self.scan = None
                self.scan_state = ''
        relevant = {'Powered', 'Discovering', 'Paired', 'Connected', 'Alias', 'Name', 'Icon', 'Adapter'}
        if relevant.intersection(invalidated) or any(changed.lookup_value(k, None) is not None for k in relevant):
            self._refresh()

    def _sender(self):
        return partial(_send, self.manager.get_connection(), self.manager.get_name_owner())

    def _refresh(self, *_):
        if self.closed:
            return
        owner = self.manager and self.manager.get_name_owner()
        objects = self.manager.get_objects() if owner else []
        adapters = [p for obj in objects if (p := obj.get_interface(_ADAPTER))]
        adapter = self.adapter if self.adapter in adapters else min(adapters, key=lambda p: p.get_object_path(), default=None)
        if adapter != self.adapter:
            self.adapter = adapter
            self.power_request = self.scan = None
            self.scan_state = ''
            self.view.status('')
        powered = _property(adapter, 'Powered') if adapter else None
        devices = {}
        if powered:
            for obj in objects:
                proxy = obj.get_interface(_DEVICE)
                if proxy and _property(proxy, 'Adapter') == adapter.get_object_path():
                    devices[obj.get_object_path()] = proxy
        if self.device and self.device not in devices.values():
            self._end_device()
            self.view.status('Device is no longer available.')
        if self.scan_state == 'owned' and not powered:
            self.scan = None
            self.scan_state = ''

        rows = []
        connected = 0
        for path, proxy in devices.items():
            active = _property(proxy, 'Connected', False)
            paired = _property(proxy, 'Paired', False)
            connected += int(active)
            name = _property(proxy, 'Alias') or _property(proxy, 'Name') or 'Unnamed device'
            if _ADDRESS.fullmatch(name):
                name = 'Unnamed device'
            if active:
                detail = 'Connected · Disconnect'
            elif paired:
                detail = 'Paired · Connect'
            else:
                detail = 'Nearby · Pair and connect'
            if self.device == proxy:
                detail = self.operation
            icon = _property(proxy, 'Icon') or 'bluetooth'
            row = (path, name, detail, f'{icon}-symbolic', active,
                   None if self.device else partial(self._activate, proxy))
            rows.append(((not active, not paired, name.casefold(), path), row))
        if not owner:
            subtitle = 'Bluetooth service unavailable'
        elif not adapter:
            subtitle = 'No Bluetooth adapter'
        elif not powered:
            subtitle = 'Bluetooth is off'
        elif connected:
            subtitle = f'{connected} connected'
        else:
            subtitle = 'No connected devices'
        self.view.header('Bluetooth', subtitle, powered, self._power)
        labels = {'starting': 'Starting discovery…', 'owned': 'Stop discovery', 'stopping': 'Stopping discovery…'}
        self.view.action(labels.get(self.scan_state, 'Discover devices'), self._discover,
                         bool(powered) and self.scan_state not in ('starting', 'stopping'))
        self.view.rows([row for _, row in sorted(rows)])

    def _error(self, action, error):
        self.view.status(f'{action} failed: {error.rsplit(".", 1)[-1]}.')

    def _power(self, enabled):
        adapter = self.adapter
        if self.closed or not adapter or self.power_request:
            return
        self.power_request = adapter
        self.view.status('')

        def done(error):
            if self.closed or self.power_request != adapter:
                return
            self.power_request = None
            if error:
                self._error('Power change', error)
            self._refresh()

        self._sender()(adapter.get_object_path(), 'org.freedesktop.DBus.Properties', 'Set',
                       GLib.Variant('(ssv)', (_ADAPTER, 'Powered', GLib.Variant('b', enabled))), done)

    def _discover(self):
        adapter = self.adapter
        if self.closed or not adapter or not _property(adapter, 'Powered'):
            return
        if self.scan_state in ('starting', 'stopping'):
            return
        send = self._sender()
        path = adapter.get_object_path()
        starting = self.scan is None
        self.scan = adapter
        self.scan_state = 'starting' if starting else 'stopping'
        self.view.status('')
        self._refresh()

        def done(error):
            if self.closed or self.scan != adapter:
                # A removed adapter loses its sessions; don't stop a replacement at its path.
                if (self.closed and starting and not error and self.scan == adapter
                        and self.manager.get_interface(path, _ADAPTER) == adapter):
                    send(path, _ADAPTER, 'StopDiscovery')
                return
            if error:
                self._error('Discovery', error)
            if (starting and not error) or (not starting and error):
                self.scan_state = 'owned'
            else:
                self.scan = None
                self.scan_state = ''
            self._refresh()

        send(path, _ADAPTER, 'StartDiscovery' if starting else 'StopDiscovery', None, done)

    def _activate(self, device):
        path = device.get_object_path()
        if (self.closed or self.device or not self.adapter or not _property(self.adapter, 'Powered')
                or self.manager.get_interface(path, _DEVICE) != device):
            return
        self.device = device
        request = self.request = object()
        self.view.status('')
        send = self._sender()

        def finished(error):
            if self.request is not request or self.closed:
                return
            action = self.operation.rstrip('…')
            self._end_device()
            if error:
                self._error(action, error)
            self._refresh()

        def connect():
            self.operation = 'Connecting…'
            self._refresh()
            send(path, _DEVICE, 'Connect', None, finished)

        if _property(device, 'Connected'):
            self.operation = 'Disconnecting…'
            self._refresh()
            send(path, _DEVICE, 'Disconnect', None, finished)
        elif _property(device, 'Paired'):
            connect()
        else:
            self.operation = 'Preparing pairing…'
            self._refresh()
            try:
                agent = PairingAgent(self.view, self.manager.get_connection(), self.manager.get_name_owner(),
                                     path, send, self._abort)
            except GLib.Error:
                finished('AgentUnavailable')
                return
            self.agent = agent

            def paired(error):
                if self.agent is not agent:
                    return
                if error:
                    finished(error)
                else:
                    connect()

            def registered(error):
                if self.agent is not agent:
                    return
                if error:
                    finished(error)
                    return
                self.operation = 'Pairing…'
                self._refresh()
                send(path, _DEVICE, 'Pair', None, paired)

            agent.register(registered)

    def _end_device(self):
        if self.agent:
            self.agent.close()
        self.agent = self.device = self.request = None
        self.operation = ''

    def _abort(self):
        agent = self.agent
        if agent and self.operation == 'Pairing…':
            agent.send(agent.device, _DEVICE, 'CancelPairing')
        self._end_device()
        if not self.closed:
            self.view.status('Pairing canceled.')
            self._refresh()

    def close(self):
        self.closed = True
        if self.manager:
            for handler in self.signals:
                self.manager.disconnect(handler)
        if self.agent:
            self._abort()
        if self.scan_state == 'owned':
            self._sender()(self.scan.get_object_path(), _ADAPTER, 'StopDiscovery')
            self.scan = None
