"""One Apple TV."""

import time

import udi_interface

import atv_core

LOGGER = udi_interface.LOGGER

# values whose words are added while the plugin runs: which saved name list holds them
WORDS = {'GV2': 'app', 'GV3': 'title', 'GV4': 'artist', 'GV10': 'album', 'GV11': 'version'}
SETTLE = 2  # seconds for the system to store the old values before new ones are sent


class TvNode(udi_interface.Node):
    id = 'appletv'
    drivers = [
        {'driver': 'ST', 'value': 2, 'uom': 25, 'name': 'Status'},
        {'driver': 'GV1', 'value': 0, 'uom': 25},
        {'driver': 'GV2', 'value': 0, 'uom': 25},
        {'driver': 'GV3', 'value': 0, 'uom': 25},
        {'driver': 'GV4', 'value': 0, 'uom': 25},
        {'driver': 'GV5', 'value': 0, 'uom': 25},
        {'driver': 'GV6', 'value': 0, 'uom': 45},
        {'driver': 'GV7', 'value': 0, 'uom': 45},
        {'driver': 'GV10', 'value': 0, 'uom': 25},
        {'driver': 'GV11', 'value': 0, 'uom': 25},
    ]

    def __init__(self, polyglot, primary, address, name, mgr, ident):
        super().__init__(polyglot, primary, address, name)
        self.mgr = mgr
        self.ident = ident
        self.atv = None
        self.pairing = None
        self.step = None
        self.got = {}
        self.busy = False

    def setDriver(self, driver, value, report=True, force=False, **kwargs):
        if driver in WORDS:
            # send the word along: the screen does not read words added after start
            names = self.mgr.lists[WORDS[driver]]['names']
            kwargs = {'uom': 25, 'text': names.get(str(value), 'None')}
        return super().setDriver(driver, value, report=report, force=force, **kwargs)

    def reportDrivers(self):
        # one at a time with their words; one big batch can land on top of newer values
        for item in list(self.drivers):
            if any(item['driver'] == known['driver'] for known in TvNode.drivers):
                self.setDriver(item['driver'], item['value'], force=True)
        time.sleep(SETTLE)

    def _do(self, name, value=None):
        atv_core.submit(self.mgr, atv_core.command(self.mgr, self, name, value))

    def turn_on(self, command=None):
        self._do('on')

    def turn_off(self, command=None):
        self._do('off')

    def play_pause(self, command=None):
        self._do('play')

    async def _volume(self, up):
        if not self.atv:
            LOGGER.warning('%s: not connected' % self.name)
            return
        try:
            remote = self.atv.remote_control
            await (remote.volume_up() if up else remote.volume_down())
        except Exception as ex:
            LOGGER.warning('%s: volume failed: %s' % (self.name, ex))

    def volume_up(self, command=None):
        atv_core.submit(self.mgr, self._volume(True))

    def volume_down(self, command=None):
        atv_core.submit(self.mgr, self._volume(False))

    def pair(self, command=None):
        self._do('pair')

    def enter_code(self, command=None):
        value = (command or {}).get('value')
        if value is None:
            value = next(iter(((command or {}).get('query') or {}).values()), None)
        if value is None:
            LOGGER.warning('%s: Send Code came without a number' % self.name)
            return
        self._do('code', value)

    # called by the Apple TV library
    def playstatus_update(self, updater, playing):
        atv_core.submit(self.mgr, atv_core.show(self.mgr, self, playing))

    def playstatus_error(self, updater, exception):
        LOGGER.debug('%s: update error: %s' % (self.name, exception))

    def powerstate_update(self, old_state, new_state):
        atv_core.submit(self.mgr, atv_core.refresh(self.mgr, self))

    def connection_lost(self, exception):
        atv_core.submit(self.mgr, atv_core.lost(self.mgr, self))

    def connection_closed(self):
        pass

    commands = {'DON': turn_on, 'DOF': turn_off, 'PLAY': play_pause, 'VOLUP': volume_up,
                'VOLDN': volume_down, 'PAIR': pair, 'CODE': enter_code}
