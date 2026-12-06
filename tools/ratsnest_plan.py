"""Turn KiCad DRC unconnected items into an incroute 'pairs' plan. python3 ratsnest_plan.py DRC.json PLAN_IN PLAN_OUT [nets-to-skip]
Env RN_FIRST=sub1,sub2,...: pairs whose net name contains one of these route first (review 21: the USB-C port nets,
so the unrelated nets cut by the port rip don't take the direct paths first)."""
import json, sys, re, os
d = json.load(open(sys.argv[1]))
plan = json.load(open(sys.argv[2]))
skip = set(sys.argv[4].split(',')) if len(sys.argv) > 4 else set()
pairs = []
for u in d.get('unconnected_items', []):
    it = u['items']
    if len(it) != 2 or any(i['description'].startswith('Zone') for i in it):
        continue
    m = re.search(r'\[([^\]]+)\]', it[0]['description'])
    net = m.group(1) if m else None
    if not net or net in skip:
        continue
    pairs.append([net, it[0]['uuid'], it[1]['uuid']])
first = [s for s in os.environ.get('RN_FIRST', '').split(',') if s]
if first:
    pairs.sort(key=lambda p: 0 if any(s in p[0] for s in first) else 1)
plan = {'rip': [], 'route': [], 'connect': {}, 'pairs': pairs, 'width': plan.get('width', {}), 'nogo': plan.get('nogo', [])}
json.dump(plan, open(sys.argv[3], 'w'), indent=1)
print('ratsnest pairs:', len(pairs))
