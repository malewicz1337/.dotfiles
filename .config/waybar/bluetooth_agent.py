from itertools import count

from gi.repository import Gio, GLib


_AGENT = Gio.DBusNodeInfo.new_for_xml('''
<node><interface name="org.bluez.Agent1">
  <method name="Release"/>
  <method name="Cancel"/>
  <method name="RequestPinCode"><arg type="o"/><arg type="s" direction="out"/></method>
  <method name="RequestPasskey"><arg type="o"/><arg type="u" direction="out"/></method>
  <method name="DisplayPinCode"><arg type="o"/><arg type="s"/></method>
  <method name="DisplayPasskey"><arg type="o"/><arg type="u"/><arg type="q"/></method>
  <method name="RequestConfirmation"><arg type="o"/><arg type="u"/></method>
  <method name="RequestAuthorization"><arg type="o"/></method>
  <method name="AuthorizeService"><arg type="o"/><arg type="s"/></method>
</interface></node>''')
_PATH_IDS = count(1)
_MANAGER = 'org.bluez.AgentManager1'


class PairingAgent:
    def __init__(self, view, bus, owner, device, send, abort):
        self.view = view
        self.bus = bus
        self.owner = owner
        self.device = device
        self.send = send
        self.abort = abort
        self.path = f'/waybar/bluetooth/agent{next(_PATH_IDS)}'
        self.pending = None
        self.registration = bus.register_object(self.path, _AGENT.interfaces[0], self._request)

    def register(self, completed):
        self.send('/org/bluez', _MANAGER, 'RegisterAgent',
                  GLib.Variant('(os)', (self.path, 'KeyboardDisplay')), completed)

    def _clear(self, reason='Canceled'):
        if self.pending is not None:
            self.pending.return_dbus_error(f'org.bluez.Error.{reason}', 'Pairing prompt closed')
            self.pending = None
        self.view.clear_prompt()

    def close(self, released=False):
        if not self.registration:
            return
        self._clear()
        self.bus.unregister_object(self.registration)
        self.registration = 0
        if not released:
            # Queued after RegisterAgent on the same connection even if its reply is late.
            self.send('/org/bluez', _MANAGER, 'UnregisterAgent', GLib.Variant('(o)', (self.path,)))

    def _request(self, bus, sender, path, interface, method, parameters, reply):
        args = parameters.unpack()
        if not self.registration or sender != self.owner or (args and args[0] != self.device):
            reply.return_dbus_error('org.bluez.Error.Rejected', 'Not the active pairing request')
            return
        if method == 'Release':
            reply.return_value(None)
            self.close(released=True)
            self.abort()
            return
        self._clear()
        if method == 'Cancel':
            reply.return_value(None)
            return
        if method in ('DisplayPasskey', 'DisplayPinCode'):
            if method == 'DisplayPasskey':
                message = f'Type {args[1]:06d} on the device. {args[2]} of 6 digits entered.'
            else:
                message = f'Type PIN {args[1]} on the device.'
            self.view.prompt(self.device, message, cancel=self.abort)
            reply.return_value(None)
            return

        entry = None
        accept = 'Allow'
        if method == 'RequestConfirmation':
            message = f'Does {args[1]:06d} match the code on the device?'
            accept = 'Matches'
        elif method == 'RequestPinCode':
            message, accept, entry = 'Enter the device PIN (1–16 bytes).', 'Pair', 'password'
        elif method == 'RequestPasskey':
            message, accept, entry = 'Enter the device passkey (1–6 digits).', 'Pair', 'digits'
        elif method == 'AuthorizeService':
            message = f'Allow this device to use service {args[1]}?'
        else:
            message = 'Allow pairing with this device?'
        self.pending = reply

        def submit(value):
            if self.pending is not reply:
                return
            result = None
            if method == 'RequestPinCode':
                if not 1 <= len(value.encode('utf-8')) <= 16 or '\0' in value:
                    self.view.status('Enter a PIN of 1–16 bytes.')
                    return
                result = GLib.Variant('(s)', (value,))
            elif method == 'RequestPasskey':
                if not value.isascii() or not value.isdigit() or len(value) > 6:
                    self.view.status('Enter 1–6 digits for the passkey.')
                    return
                result = GLib.Variant('(u)', (int(value),))
            self.pending = None
            reply.return_value(result)
            self.view.clear_prompt()
            self.view.status('')

        def reject():
            if self.pending is reply:
                self._clear('Rejected')
                self.abort()

        self.view.prompt(self.device, message, accept=accept, entry=entry, submit=submit, cancel=reject)
