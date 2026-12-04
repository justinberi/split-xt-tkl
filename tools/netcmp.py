"""KiCad netlist helpers: read a kicad-cli s-expression netlist (.net) and compare two netlists' connectivity.

usage: netcmp.py A.net B.net
Reports pins whose net partition differs (net names may differ for auto-named nets).
"""
import sys, re, collections


def sexp_parse(s):
    tok = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', s)
    stack = [[]]
    for t in tok:
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop(); stack[-1].append(x)
        else:
            if t.startswith('"'):
                t = t[1:-1].replace('\\"', '"').replace('\\\\', '\\')
            stack[-1].append(t)
    return stack[0][0]


def kicad_net(path):
    tree = sexp_parse(open(path, encoding='utf-8').read())
    nets = {}
    for node in tree:
        if isinstance(node, list) and node and node[0] == 'nets':
            for n in node[1:]:
                name = [x for x in n if isinstance(x, list) and x[0] == 'name'][0][1]
                pins = set()
                for x in n:
                    if isinstance(x, list) and x[0] == 'node':
                        ref = [y for y in x if isinstance(y, list) and y[0] == 'ref'][0][1]
                        pin = [y for y in x if isinstance(y, list) and y[0] == 'pin'][0][1]
                        pins.add((ref, pin))
                nets[name] = pins
    return nets


def compare(a, b, la='A', lb='B', ignore_refs=()):
    """a, b: dict net -> set(pins). Compare partitions restricted to pins present in both."""
    pa = {p: n for n, ps in a.items() for p in ps if p[0] not in ignore_refs}
    pb = {p: n for n, ps in b.items() for p in ps if p[0] not in ignore_refs}
    common = set(pa) & set(pb)
    only_a = sorted(set(pa) - set(pb))
    only_b = sorted(set(pb) - set(pa))
    # map nets a->b by majority
    mism = []
    groups_a = collections.defaultdict(set)
    for p in common:
        groups_a[pa[p]].add(p)
    for na, ps in groups_a.items():
        nbs = collections.Counter(pb[p] for p in ps)
        if len(nbs) > 1:
            mism.append((na, dict(nbs)))
    groups_b = collections.defaultdict(set)
    for p in common:
        groups_b[pb[p]].add(p)
    for nb, ps in groups_b.items():
        nas = collections.Counter(pa[p] for p in ps)
        if len(nas) > 1:
            mism.append(('(%s)%s' % (lb, nb), dict(nas)))
    return dict(common=len(common), only_a=only_a, only_b=only_b, mismatched=mism)


if __name__ == '__main__':
    a, b = kicad_net(sys.argv[1]), kicad_net(sys.argv[2])
    r = compare(a, b, 'A', 'B')
    print('pins compared:', r['common'])
    print('  only in A (%d):' % len(r['only_a']), r['only_a'][:20])
    print('  only in B (%d):' % len(r['only_b']), r['only_b'][:20])
    print('  partition mismatches (%d):' % len(r['mismatched']))
    for m in r['mismatched'][:30]:
        print('    ', m)
