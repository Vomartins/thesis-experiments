#!/usr/bin/env python3
"""Summarize the UMFPACK profiles of well_solve_profile.sh.

well_solve_profile.py OUTDIR...   (each OUTDIR holds umfprof.txt and run.log of one flow run)

Each UMFPACK call site (stack above the call, named with addr2line) goes into one group:
  linsolve-wells  well-block work of the linear solver: the per-well solves in the classic
                  Schur-reduced operator (WellModelAsLinearOperator), or the well-block
                  factorization and solves of the System preconditioner (SystemPreconditioner)
  well-model      well model work that both formulations do: the factorization of each well's
                  D block at every assembly, the local well iterations, the elimination of the
                  wells from the right-hand side and the recovery of the well solution
  amg-coarse      the direct solve on the coarsest AMG level
  unclassified    a call site with no OPM well frame in its stack (for instance unresolved
                  addresses); printed only if there is one
"""
import collections
import re
import subprocess
import sys

GROUPS = ('linsolve-wells', 'well-model', 'amg-coarse', 'unclassified')


def bare(name):
    """Function name without template arguments and parameter list (template arguments such as
    Dune::Amg::SequentialInformation would otherwise match every Krylov solver frame)."""
    prev = None
    while prev != name:
        prev, name = name, re.sub(r'<[^<>]*>', '', name)
    return re.sub(r'\(.*', '', name).split()[-1] if name.strip() else name


def group(names):
    """The innermost frame that names AMG or a linear-solver well component decides. (Classic
    CPRW applies the Schur-reduced operator, with its well solves, inside the two-level CPR
    method; the System preconditioner calls the AMG coarse solve inside its own apply.)"""
    for f in map(bare, names):
        if f.startswith('Dune::Amg::'):
            return 'amg-coarse'
        if f.startswith(('Opm::SystemPreconditioner::', 'Opm::WellModelAsLinearOperator::',
                         'Opm::WellModelMatrixAdapter::')):
            return 'linsolve-wells'
    if any(f.startswith('Opm::') and 'Well' in f for f in map(bare, names)):
        return 'well-model'
    return 'unclassified'


def symbolize(frames):
    by_obj = collections.defaultdict(set)
    for o, a in frames:
        by_obj[o].add(a)
    name = {}
    for o, addrs in by_obj.items():
        addrs = sorted(addrs)
        out = subprocess.run(['addr2line', '-f', '-C', '-e', o] + addrs, capture_output=True, text=True).stdout.split('\n')
        for i, a in enumerate(addrs):
            name[(o, a)] = out[2 * i] if 2 * i < len(out) else '??'
    return name


def flow_totals(log):
    txt = open(log).read()
    def num(pat):
        m = re.search(pat, txt)
        return float(m.group(1)) if m else float('nan')
    return {'steps': num(r'Number of timesteps:\s+(\d+)'),
            'newton': num(r'Overall Newton Iterations:\s+(\d+)'),
            'linear': num(r'Overall Linear Iterations:\s+(\d+)'),
            'sim': num(r'Simulation time:\s+([\d.]+)'),
            'lin': num(r'Linear solve time:\s+([\d.]+)')}


def profile(path):
    ops = collections.defaultdict(list)
    frames = collections.defaultdict(list)
    for line in open(path):
        w = line.split()
        if w[0] == 'site':
            ops[w[1]].append((w[2], int(w[4]), float(w[6])))
        elif w[0] == 'frame':
            frames[w[1]].append((w[2], w[3]))
    name = symbolize([f for fs in frames.values() for f in fs])
    res = {g: {'fact': [0, 0.0], 'solve': [0, 0.0]} for g in GROUPS}
    for site, lst in ops.items():
        g = group([name[f] for f in frames[site]])
        for op, calls, t in lst:
            k = 'solve' if op == 'solve' else 'fact'
            if op != 'symbolic':          # one factorization = symbolic + numeric; count it once
                res[g][k][0] += calls
            res[g][k][1] += t
    return res


def main(dirs):
    print('Time in UMFPACK calls, by group (factorizations: symbolic + numeric).')
    print('%-46s %5s %6s %6s %8s %8s | %-14s %7s %8s %7s %8s %8s' % (
        'run', 'steps', 'newton', 'linear', 'sim s', 'lin s', 'group', 'facts', 'fact s', 'solves', 'solve s', 'us/solve'))
    for d in dirs:
        tot = flow_totals(d + '/run.log')
        res = profile(d + '/umfprof.txt')
        first = True
        for g in GROUPS:
            if g == 'unclassified' and not (res[g]['fact'][0] or res[g]['solve'][0]):
                continue
            (nf, tf), (ns, ts) = res[g]['fact'], res[g]['solve']
            head = ('%-46s %5d %6d %6d %8.2f %8.2f' % (d, tot['steps'], tot['newton'], tot['linear'], tot['sim'], tot['lin'])
                    if first else ' ' * 85)
            print('%s | %-14s %7d %8.3f %7d %8.3f %8.2f' % (head, g, nf, tf, ns, ts, 1e6 * ts / ns if ns else 0))
            first = False
        lw = res['linsolve-wells']['fact'][1] + res['linsolve-wells']['solve'][1]
        print(' ' * 85 + ' | linear-solver well work %.3f s = %.2f%% of the linear solve time' % (lw, 100 * lw / tot['lin']))


if __name__ == '__main__':
    main(sys.argv[1:])
