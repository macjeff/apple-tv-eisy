"""Shared work for the Apple TV plugin. Plain functions only.

Everything that talks to an Apple TV runs on one asyncio loop in its own
thread, so the handlers called by the system return at once.
"""

import asyncio
import json
import os
import re
import threading
import time
import types

import udi_interface

LOGGER = udi_interface.LOGGER

# the system puts a backslash or a break at these, so look-alikes are shown
SAFE = str.maketrans({":": "∶", "!": "ǃ", "#": "♯", "=": "＝"})
MAX_NAMES = 100
LISTS = (("app", "atv_app"), ("title", "atv_title"), ("artist", "atv_artist"), ("album", "atv_album"), ("version", "atv_version"))
PLAY = {"Idle": 0, "Playing": 1, "Paused": 2, "Loading": 3, "Seeking": 4, "Stopped": 5}
KIND = {"Unknown": 1, "Video": 2, "Music": 3, "TV": 4}
VALUES = ("GV1", "GV2", "GV3", "GV4", "GV5", "GV6", "GV7", "GV10")
LIVE = 6 * 3600  # anything longer is a live stream, not a show
OFF, ON, NOT_PAIRED, WAITING, UNREACHABLE, WAITING_2, SENT = range(7)
IPV4 = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            value = json.load(f)
        return value if isinstance(value, type(default)) else default
    except (OSError, ValueError):
        return default


def save_json(path, value):
    """Write a file only this plugin's user can read."""
    tmp = path + ".tmp"
    try:
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(value, f)
        os.replace(tmp, path)
    except OSError as ex:
        LOGGER.error("Could not save %s: %s" % (os.path.basename(path), ex))


def clean(text):
    """A name safe to put in a list: one line, no characters the system alters, not too long."""
    return " ".join(str(text or "").split()).translate(SAFE)[:60]


def list_index(names, text, limit=MAX_NAMES):
    """(index, changed) for text in a list; the oldest slot is reused when full."""
    if not text:
        return 0, False
    for key, value in names["names"].items():
        if value == text:
            return int(key), False
    index = names["next"] if names["next"] <= limit else 1
    names["names"][str(index)] = text
    names["next"] = index + 1
    return index, True


def fill_profile(profile, lists):
    for editor in profile["editors"]:
        for key, editor_id in LISTS:
            if editor["id"] == editor_id:
                names = lists[key]["names"]
                top = max(int(k) for k in names)
                editor["ranges"][0]["names"] = names
                editor["ranges"][0]["subset"] = "0-%d" % top if top else "0"
    return profile


def records(item):
    """Every dictionary in a search answer that carries an address."""
    if isinstance(item, dict):
        if "addresses" in item or "address" in item:
            yield item
        for value in item.values():
            yield from records(value)
    elif isinstance(item, list):
        for value in item:
            yield from records(value)


def find_apple_tvs(results):
    """{id: {'name', 'address'}} for the Apple TVs in an mDNS answer."""
    found = {}
    for item in records(results):
        txt = item.get("txt") or item.get("txtRecord") or item.get("properties") or {}
        if not isinstance(txt, dict):
            continue
        model = str(txt.get("model") or txt.get("rpMd") or "")
        if not model.startswith("AppleTV"):
            continue
        addresses = item.get("addresses") or [item.get("address")]
        address = next((a for a in addresses if isinstance(a, str) and IPV4.match(a)), None)
        name = str(item.get("instance") or item.get("name") or item.get("fullname") or "").split("._")[0].strip()
        ident = str(txt.get("deviceid") or "").upper()
        if address and name and ident:
            found[ident] = {"name": name, "address": address}
    return found


def apply_fixes(pairing_name):
    """Two tvOS 27 fixes proposed to pyatv (pull requests 2894 and 2953)."""
    from pyatv.protocols.airplay.auth import hap
    from pyatv.protocols.mrp import player_state

    # without a client name the Apple TV does not show the pairing code
    hap._AIRPLAY_HEADERS["X-Apple-Client-Name"] = pairing_name

    manager = player_state.PlayerStateManager
    if getattr(manager, "_eisy_fixed", False):
        return
    on_client = manager._handle_set_now_playing_client
    on_player = manager._handle_set_now_playing_player

    async def client_message(self, message):
        self._eisy_client_seen = True
        await on_client(self, message)

    async def player_message(self, message):
        # tvOS 27.2 stopped naming the active app, so take it from the player
        if not getattr(self, "_eisy_client_seen", False):
            path = player_state.pb.extract_inner(message).playerPath
            if path.client.bundleIdentifier:
                self._active_client = self.get_client(path.client)
        await on_player(self, message)

    manager._handle_set_now_playing_client = client_message
    manager._handle_set_now_playing_player = player_message
    manager._eisy_fixed = True


def begin(controller, persist_dir, params):
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()

    def path(name):
        return os.path.join(persist_dir, name)

    lists = load_json(path("lists.json"), {})
    for key, _editor in LISTS:
        lists.setdefault(key, {"names": {"0": "None"}, "next": 1})
        # names saved by an earlier version are cleaned too; their numbers stay the same
        names = lists[key]["names"]
        lists[key]["names"] = {i: clean(str(w).replace("\\", "")) for i, w in names.items()}
    return types.SimpleNamespace(
        ctl=controller, poly=controller.poly, loop=loop, path=path, lists=lists,
        params=dict(params or {}), tvs=load_json(path("tvs.json"), {}),
        keys=load_json(path("keys.json"), {}), nodes={}, lock=None, searched=0.0, hold=False)


def submit(mgr, coro):
    future = asyncio.run_coroutine_threadsafe(coro, mgr.loop)

    def report(done):
        if not done.cancelled() and done.exception():
            LOGGER.error("Apple TV task failed: %r" % done.exception())

    future.add_done_callback(report)


def pairing_name(mgr):
    return str(mgr.params.get("pairing_name") or "eisy").strip()[:30] or "eisy"


def notice(mgr, key, text):
    mgr.poly.Notices[key] = text


def clear(mgr, key):
    if key in mgr.poly.Notices:
        mgr.poly.Notices.delete(key)


def start(mgr):
    apply_fixes(pairing_name(mgr))
    submit(mgr, first_run(mgr))


def node_refresh(mgr):
    """Developer switch to reload the TV nodes: 0 removes them, the next start adds them."""
    path = mgr.path("dev_node_refresh.json")
    state = load_json(path, {}).get("node_refresh")
    if state == 1:
        return
    if state == 0:
        for node in (mgr.poly.getConfig() or {}).get("nodes", []):
            if node.get("address") != mgr.ctl.address:
                mgr.poly.delNode(node.get("address"))
        mgr.hold = True
    save_json(path, {"node_refresh": 2 if state == 0 else 1})
    try:
        os.chmod(path, 0o666)
    except OSError:
        pass


async def first_run(mgr):
    node_refresh(mgr)
    await push_profile(mgr)
    await sync(mgr)
    search(mgr)
    await asyncio.sleep(25)
    if not mgr.tvs:
        search(mgr, "airplay")


def search(mgr, service="_airplay._tcp"):
    mgr.searched = time.time()
    try:
        mgr.ctl.search_mdns(service, None, "tcp")
    except Exception as ex:
        LOGGER.error("Could not search for Apple TVs: %s" % ex)


def found(mgr, results):
    tvs = find_apple_tvs(results)
    if not tvs:
        LOGGER.info("No Apple TV in search answer")
        return
    submit(mgr, add_found(mgr, tvs))


async def add_found(mgr, tvs):
    mgr.tvs.update(tvs)
    save_json(mgr.path("tvs.json"), mgr.tvs)
    await sync(mgr)


def params(mgr, values):
    mgr.params = dict(values)
    apply_fixes(pairing_name(mgr))
    submit(mgr, sync(mgr))


def add_settings(mgr):
    """Give every Apple TV found its own Show setting, off to begin with."""
    missing = {"Show %s" % tv["name"]: "no" for tv in mgr.tvs.values()
               if "Show %s" % tv["name"] not in mgr.params}
    if not missing:
        return
    mgr.params.update(missing)
    store = udi_interface.Custom(mgr.poly, "customparams")
    store.load(dict(mgr.params), True)


def shown(mgr, tv):
    return str(mgr.params.get("Show %s" % tv["name"], "no")).strip().lower() == "yes"


async def push_profile(mgr):
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.json")
    with open(base, "r", encoding="utf-8") as f:
        profile = json.load(f)
    fill_profile(profile, mgr.lists)
    await mgr.loop.run_in_executor(None, mgr.poly.updateJsonProfile, profile, {"waitResponse": True})


def address_of(mgr, ident):
    return mgr.poly.getValidAddress("tv" + ident.replace(":", "").lower()[-10:])


async def sync(mgr):
    """Make the nodes match the Show settings."""
    from tv_node import TvNode
    if mgr.hold:
        return
    if mgr.lock is None:
        mgr.lock = asyncio.Lock()
    added = []
    async with mgr.lock:
        add_settings(mgr)
        existing = [n.get("address") for n in (mgr.poly.getConfig() or {}).get("nodes", [])]
        for ident, tv in list(mgr.tvs.items()):
            address = address_of(mgr, ident)
            if shown(mgr, tv):
                if ident not in mgr.nodes:
                    name = mgr.poly.getValidName(tv["name"])
                    node = TvNode(mgr.poly, mgr.ctl.address, address, name, mgr, ident)
                    mgr.poly.addNode(node)
                    mgr.nodes[ident] = node
                    added.append(node)
            elif ident in mgr.nodes or address in existing:
                node = mgr.nodes.pop(ident, None)
                if node:
                    await disconnect(node)
                    clear(mgr, "pair_" + address)
                mgr.poly.delNode(address)
        if mgr.tvs and not any(shown(mgr, tv) for tv in mgr.tvs.values()):
            notice(mgr, "atv_setup", "Apple TVs were found. Open Configuration and set <b>Show</b> "
                   "to <b>yes</b> for each one you want, then save. Pairing each one takes "
                   "<b>TWO codes</b>.")
        else:
            clear(mgr, "atv_setup")
    if added:
        await asyncio.sleep(5)
        for node in added:
            node.reportDrivers()
            await connect(mgr, node)


async def find(mgr, ident):
    import pyatv
    tv = mgr.tvs.get(ident)
    if not tv:
        return None
    for conf in await pyatv.scan(mgr.loop, hosts=[tv["address"]], timeout=5):
        if ident in [str(i).upper() for i in conf.all_identifiers]:
            return conf
    return None


def put(node, driver, value):
    node.setDriver(driver, value, report=True, force=True)


def set_idle(node):
    for driver in VALUES:
        put(node, driver, 0)


async def disconnect(node):
    atv, node.atv = node.atv, None
    if atv:
        try:
            pending = atv.close()
            if pending:
                await asyncio.wait(pending, timeout=5)
        except Exception as ex:
            LOGGER.debug("close: %s" % ex)
    pairing, node.pairing = node.pairing, None
    if pairing:
        try:
            await pairing.close()
        except Exception as ex:
            LOGGER.debug("close pairing: %s" % ex)


async def connect(mgr, node):
    import pyatv
    from pyatv.const import Protocol
    if node.busy or node.atv or node.pairing or node.step:
        return
    saved = mgr.keys.get(node.ident)
    if not saved:
        put(node, "ST", NOT_PAIRED)
        set_idle(node)
        return
    node.busy = True
    try:
        conf = await find(mgr, node.ident)
        if conf is None:
            put(node, "ST", UNREACHABLE)
            set_idle(node)
            return
        conf.set_credentials(Protocol.AirPlay, saved["airplay"])
        conf.set_credentials(Protocol.Companion, saved["companion"])
        atv = await pyatv.connect(conf, mgr.loop)
        atv.listener = node
        atv.push_updater.listener = node
        atv.push_updater.start()
        atv.power.listener = node
        node.atv = atv
        await refresh(mgr, node)
    except Exception as ex:
        LOGGER.warning("%s: could not connect: %s" % (node.name, ex))
        await disconnect(node)
        put(node, "ST", UNREACHABLE)
        set_idle(node)
    finally:
        node.busy = False


def power(node):
    from pyatv.const import PowerState
    try:
        state = node.atv.power.power_state
    except Exception:
        state = None
    put(node, "ST", OFF if state == PowerState.Off else ON)
    return state != PowerState.Off


async def set_version(mgr, node):
    """The tvOS version the TV reports; a changed one sends the tvOS updated alert."""
    try:
        info = node.atv.device_info
        text = clean(info.version or ("build %s" % info.build_number if info.build_number else ""))
    except Exception:
        text = ""
    if not text:
        return
    index, new = list_index(mgr.lists["version"], text)
    if new:
        save_json(mgr.path("lists.json"), mgr.lists)
        await push_profile(mgr)
    node.setDriver("GV11", index, report=True, force=new)
    try:
        import tv_alerts
        tv_alerts.updated(mgr.ctl, node.ident, node.name, text)
    except Exception as ex:
        LOGGER.warning("%s: version alert failed: %s" % (node.name, ex))


async def refresh(mgr, node):
    if not node.atv:
        return
    await set_version(mgr, node)
    if power(node):
        await show(mgr, node, await node.atv.metadata.playing())
    else:
        set_idle(node)


def kind_of(playing, active):
    """The Type value: 0 when nothing is playing, 1 when the app does not say."""
    if not active:
        return 0
    return KIND.get(getattr(getattr(playing, "media_type", None), "name", None), 1)


def times(playing, active):
    """(minutes in, length in minutes); 0 when not reported or a live stream."""
    def seconds(name):
        try:
            return max(int(getattr(playing, name, None)), 0)
        except (TypeError, ValueError, OverflowError):
            return 0

    total = seconds("total_time")
    if not active or total > LIVE:
        return 0, 0
    return seconds("position") // 60, total // 60


async def show(mgr, node, playing):
    if not node.atv:
        return
    state = PLAY.get(playing.device_state.name, 0)
    active = state not in (0, 5)
    try:
        app = node.atv.metadata.app
        app_name = clean(app.name or app.identifier) if app else ""
    except Exception:
        app_name = ""
    texts = {
        "app": app_name,
        "title": clean(playing.title) if active else "",
        "artist": clean(playing.artist or playing.series_name) if active else "",
        "album": clean(getattr(playing, "album", None)) if active else "",
    }
    values, changed = {}, False
    for key, text in texts.items():
        values[key], new = list_index(mgr.lists[key], text)
        changed = changed or new
    if changed:
        save_json(mgr.path("lists.json"), mgr.lists)
        await push_profile(mgr)
    node.setDriver("GV1", state, report=True)
    node.setDriver("GV2", values["app"], report=True, force=changed)
    node.setDriver("GV3", values["title"], report=True, force=changed)
    node.setDriver("GV4", values["artist"], report=True, force=changed)
    node.setDriver("GV5", kind_of(playing, active), report=True)
    minutes_in, length = times(playing, active)
    node.setDriver("GV6", minutes_in, report=True)
    node.setDriver("GV7", length, report=True)
    node.setDriver("GV10", values["album"], report=True, force=changed)


async def lost(mgr, node):
    await disconnect(node)
    put(node, "ST", UNREACHABLE)
    set_idle(node)


async def next_code(mgr, node):
    import pyatv
    from pyatv.const import Protocol
    conf = await find(mgr, node.ident)
    if conf is None:
        node.step = None
        put(node, "ST", UNREACHABLE)
        notice(mgr, "pair_" + node.address, "%s did not answer. Wake it and press Pair again." % node.name)
        return
    first = node.step == "airplay"
    protocol = Protocol.AirPlay if first else Protocol.Companion
    node.pairing = await pyatv.pair(conf, protocol, mgr.loop, name=pairing_name(mgr))
    await node.pairing.begin()
    put(node, "ST", WAITING if first else WAITING_2)
    if first:
        text = ("<b>Pairing takes TWO codes.</b> Code <b>1 of 2</b> is on the screen of <b>%s</b>. "
                "On its node, type it in and press <b>Send Code</b> once.")
    else:
        text = ("<b>Code 1 was sent. You are NOT done yet.</b> A new code, <b>2 of 2</b>, is on the "
                "screen of <b>%s</b>. Type it in and press <b>Send Code</b> once.")
    notice(mgr, "pair_" + node.address, text % node.name)


async def give_up(mgr, node, why):
    node.step = None
    await disconnect(node)
    put(node, "ST", NOT_PAIRED)
    notice(mgr, "pair_" + node.address,
           "Pairing %s did not work: %s. Press <b>Pair</b> to start again with code 1." % (node.name, why))


async def enter_code(mgr, node, value):
    key = "pair_" + node.address
    code = str(int(float(value))).zfill(4)
    if node.step == "companion" and code == getattr(node, "used", None):
        notice(mgr, key, "%s was <b>code 1</b> and was already sent. Now send <b>code 2</b>, the new one "
               "on the screen of <b>%s</b>." % (code, node.name))
        return
    pairing = node.pairing
    if pairing is None or getattr(node, "working", False):
        if not node.step and not node.atv and node.ident not in mgr.keys:
            notice(mgr, key, "Press <b>Pair</b> on %s first." % node.name)
        return
    node.working = True
    try:
        put(node, "ST", SENT)
        notice(mgr, key, "<b>Number sent</b> to %s. Please wait." % node.name)
        pairing.pin(code)
        await pairing.finish()
        done, secret = pairing.has_paired, pairing.service.credentials
        node.pairing = None
        await pairing.close()
        if not done or not secret:
            raise OSError("the code was not accepted")
        node.got[node.step] = secret
        if node.step == "airplay":
            node.used = code
            node.step = "companion"
            # give the Apple TV time to take the first code off the screen
            await asyncio.sleep(3)
            await next_code(mgr, node)
            return
        mgr.keys[node.ident] = dict(node.got)
        save_json(mgr.path("keys.json"), mgr.keys)
        node.step = None
        await connect(mgr, node)
        notice(mgr, key, "<b>%s is paired.</b> Both codes were accepted." % node.name)
    finally:
        node.working = False


async def command(mgr, node, name, value=None):
    try:
        if name == "pair":
            await disconnect(node)
            node.got = {}
            node.used = None
            node.working = False
            node.step = "airplay"
            await next_code(mgr, node)
        elif name == "code":
            await enter_code(mgr, node, value)
        elif not node.atv:
            LOGGER.warning("%s: not connected" % node.name)
        elif name == "on":
            await node.atv.power.turn_on()
        elif name == "off":
            await node.atv.power.turn_off()
        elif name == "play":
            await node.atv.remote_control.play_pause()
    except Exception as ex:
        LOGGER.warning("%s: %s failed: %s" % (node.name, name, ex))
        if name in ("pair", "code"):
            why = "the code was not accepted" if "Authentication" in str(ex) else str(ex)
            await give_up(mgr, node, why)


def poll(mgr):
    submit(mgr, check(mgr))


async def check(mgr):
    """Reconnect what dropped, and catch anything a push update missed."""
    lost_one = False
    for node in list(mgr.nodes.values()):
        try:
            if node.pairing or node.step:
                continue
            if node.atv:
                await refresh(mgr, node)
            else:
                await connect(mgr, node)
                lost_one = lost_one or (node.atv is None and node.ident in mgr.keys)
        except Exception as ex:
            LOGGER.warning("%s: check failed: %s" % (node.name, ex))
            await lost(mgr, node)
    # an Apple TV may have a new address
    if (lost_one or not mgr.tvs) and time.time() - mgr.searched > 300:
        search(mgr)


def stop(mgr):
    async def close_all():
        for node in list(mgr.nodes.values()):
            await disconnect(node)

    future = asyncio.run_coroutine_threadsafe(close_all(), mgr.loop)
    try:
        future.result(timeout=8)
    except Exception as ex:
        LOGGER.debug("stop: %s" % ex)
