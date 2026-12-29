"""Alert when an Apple TV gets a new tvOS version (UD Mobile and Alexa, same settings as the other alerts)."""
import json
import logging
import os

import phone_alerts
import say_alerts

LOGGER = logging.getLogger('udi_interface')
TITLE = 'Apple TV'


def updated(ctl, ident, name, version):
    """Remember each TV's tvOS version; send an alert when it changes. The first sight is never an alert."""
    path = os.path.join(ctl.persist_dir, 'tvos_versions.json')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            known = json.load(f)
    except Exception:
        known = {}
    old = known.get(ident)
    if old == version:
        return
    known[ident] = version
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(known, f)
    if not old:
        return
    p = getattr(ctl, 'params', None) or {}
    skip = {x.strip().lower() for x in str(p.get('alert_skip', '')).split(',') if x.strip()}
    if 'tvos updated' in skip:
        return
    words = phone_alerts._wording(p, '%s updated to tvOS %s' % (name, version), '%s: updated to tvOS %s (was %s)' % (name, version, old))
    if phone_alerts.enabled(p):
        phone_alerts.send(ctl, TITLE, words, p)
    if say_alerts.enabled(p):
        say_alerts.say(ctl, p, TITLE, words)
    LOGGER.warning('%s: tvOS %s -> %s', name, old, version)
