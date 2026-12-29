"""Which node values send a phone or Alexa alert."""
TITLE = 'Apple TV'
QUIET = ()
HOLD = {'not reachable': 600}   # label: seconds the value must last before it is sent
STATE = {0: 'Off', 1: 'On', 2: 'Not Paired', 3: 'Waiting For Code 1 of 2', 4: 'Not Reachable', 5: 'Waiting For Code 2 of 2', 6: 'Number Sent'}
# (nodedef, driver, label, bad values or 'count' or 'new', words, good values)
RULES = [
    ('appletv', 'ST', 'not reachable', {4}, {4: 'for 10 minutes', 0: 'Off', 1: 'On'}, {0, 1}),
    ('appletv', 'ST', 'not paired', {2}, {2: '(press Pair on its node)', 0: 'Off', 1: 'On'}, {0, 1}),
]
PHRASE = {'not reachable': {'any': 'not reachable'}, 'not paired': {'any': 'not paired'}}


def report(nodes, text, number):
    """The daily report: each Apple TV's status and tvOS version."""
    parts = []
    for n in nodes:
        if n.id != 'appletv':
            continue
        st = STATE.get(number(n, 'ST'), 'Unknown')
        ver = text(n, 'GV11')
        parts.append('%s: %s%s' % (n.name, st, (', tvOS %s' % ver) if ver and ver != 'None' else ''))
    return 'Apple TVs. ' + '. '.join(parts) if parts else ''
