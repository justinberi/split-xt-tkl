"""Solve the VCC_RGB network written by rgb_drop.py: worst LED supply drop and the busiest segments."""
import json, sys, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
d = json.load(open(sys.argv[1])); n = len(d['names'])
rows, cols, vals = [], [], []
diag = np.zeros(n)
for a, c, g in d['edges']:
    rows += [a, c]; cols += [c, a]; vals += [-g, -g]; diag[a] += g; diag[c] += g
A = sp.csr_matrix((vals, (rows, cols)), shape=(n, n)) + sp.diags(diag)
Ivec = np.zeros(n)
for k, v in d['loads'].items(): Ivec[int(k)] = -v
adj = [[] for _ in range(n)]
for a, c, g in d['edges']: adj[a].append(c); adj[c].append(a)
seen = set(d['src']); st = list(seen)
while st:
    x = st.pop()
    for y in adj[x]:
        if y not in seen: seen.add(y); st.append(y)
lost = [d['names'][int(k)] for k in d['loads'] if int(k) not in seen]
print('loads not reached by tracks:', lost)
keep = sorted(seen); m = {o: i for i, o in enumerate(keep)}
A = A.tocsr()[keep][:, keep]; Ivec = Ivec[keep]; d['src'] = [m[s] for s in d['src']]
d['loads'] = {str(m[int(k)]): v for k, v in d['loads'].items() if int(k) in seen}; d['names'] = [d['names'][o] for o in keep]; n = len(keep)
src = set(d["src"]); free = [i for i in range(n) if i not in src]
A = A[free][:, free]
V = sl.spsolve(A.tocsc(), Ivec[free])
full = np.zeros(n); full[free] = V
L = sorted((full[int(k)], d['names'][int(k)]) for k in d['loads'])
# unreachable nodes give singular matrix; check
print('loads %d  worst drop %.3f V at %s  median %.3f V' % (len(L), -L[0][0], L[0][1], -L[len(L)//2][0]))
cur = []
for a, c, g in d['edges']:
    if a in m and c in m:
        ia, ic = m[a], m[c]
        cur.append((abs(g * (full[ia] - full[ic])), g, d['names'][ia], d['names'][ic]))
cur.sort(reverse=True)
import os
TH=float(os.environ.get('TH','0'))
hot=[]
for x in (cur if TH else cur[:40]):
    if 'pad' in x[2][0] or 'via' in x[2][0] or 'pad' in x[3][0] or 'via' in x[3][0]: continue
    # width from conductance: g = w*T/(rho*L)
    import math
    L = math.hypot(float(x[2][0]) - float(x[3][0]), float(x[2][1]) - float(x[3][1]))
    w = x[1] * 1.72e-8 * L / 1000 / 35e-6 * 1000 if L > 0 else 0
    if TH:
        if x[0] >= TH and w < 0.45 and float(x[2][1]) > 41.0: hot.append((x[0], w, x[2], x[3]))
        continue
    print('  %.2f A  w=%.2f mm  %s -> %s' % (x[0], w, x[2], x[3]))
if TH:
    json.dump(hot, open(sys.argv[1] + '.hot', 'w')); print('hot thin key-side segments:', len(hot), 'length %.1f mm' % sum(math.hypot(float(a[0])-float(c[0]), float(a[1])-float(c[1])) for _,_,a,c in hot))
