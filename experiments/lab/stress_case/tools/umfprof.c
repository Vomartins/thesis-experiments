// umfprof: LD_PRELOAD library that times every UMFPACK symbolic, numeric and solve call of a
// flow run and groups the calls by call site (the stack above the UMFPACK call), so that the
// well-block solves of the linear solver can be told apart from those of the well model and from
// the AMG coarsest-level solve. Used by well_solve_profile.sh; well_solve_profile.py names and
// classifies the call sites.
//
// Build:  gcc -O2 -Wall -shared -fPIC -o umfprof.so umfprof.c -ldl
// Run:    LD_PRELOAD=/path/umfprof.so UMFPROF_OUT=prof.txt flow ...
//
// Output (UMFPROF_OUT, default stderr): one line per call site and operation,
//   site <id> <op> calls <n> time <s> nmin <n> nmax <n>
// followed by the frames of each site, "frame <id> <object> <offset>".
// The time excludes the cost of taking the stack trace.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <execinfo.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define DEPTH 12
#define NSITE 4096

enum { SYM, NUM, SOL, NOP };
static const char *opname[NOP] = {"symbolic", "numeric", "solve"};

typedef struct { int used; int nf; void *f[DEPTH]; long cnt[NOP]; double t[NOP]; long nmin[NOP], nmax[NOP]; } Site;
static Site site[NSITE];

#define TAB 65536            /* Symbolic / Numeric handle -> matrix size */
static void *hkey[TAB];
static long hval[TAB];

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }
static unsigned slot(void *p) { return (unsigned)(((uintptr_t)p >> 4) * 2654435761u) % TAB; }
static void put(void *p, long n) {
    unsigned i = slot(p);
    for (int k = 0; k < TAB; ++k, i = (i + 1) % TAB)
        if (hkey[i] == p || hkey[i] == NULL) { hkey[i] = p; hval[i] = n; return; }
}
static long get(void *p) {
    unsigned i = slot(p);
    for (int k = 0; k < TAB; ++k, i = (i + 1) % TAB) {
        if (hkey[i] == p) return hval[i];
        if (hkey[i] == NULL) return 0;
    }
    return 0;
}

static Site *here(void) {
    void *f[DEPTH + 2];
    int n = backtrace(f, DEPTH + 2) - 2;          /* drop here() and the wrapper */
    if (n < 0) n = 0;
    uint64_t h = 1469598103934665603ull;
    for (int i = 0; i < n; ++i) { h ^= (uintptr_t)f[i + 2]; h *= 1099511628211ull; }
    unsigned s = (unsigned)(h % NSITE);
    for (int k = 0; k < NSITE; ++k, s = (s + 1) % NSITE) {
        Site *p = &site[s];
        if (!p->used) { p->used = 1; p->nf = n; memcpy(p->f, f + 2, n * sizeof(void *)); return p; }
        if (p->nf == n && !memcmp(p->f, f + 2, n * sizeof(void *))) return p;
    }
    return &site[0];
}
static void add(Site *s, int op, long n, double t) {
    if (!s->cnt[op] || n < s->nmin[op]) s->nmin[op] = n;
    if (n > s->nmax[op]) s->nmax[op] = n;
    s->cnt[op]++; s->t[op] += t;
}

#define REAL(name, type) static type real_##name; if (!real_##name) real_##name = (type)dlsym(RTLD_NEXT, #name)

typedef int (*sym_i)(int32_t, int32_t, const int32_t*, const int32_t*, const double*, void**, const double*, double*);
typedef int (*sym_l)(int64_t, int64_t, const int64_t*, const int64_t*, const double*, void**, const double*, double*);
typedef int (*num_i)(const int32_t*, const int32_t*, const double*, void*, void**, const double*, double*);
typedef int (*num_l)(const int64_t*, const int64_t*, const double*, void*, void**, const double*, double*);
typedef int (*sol_i)(int, const int32_t*, const int32_t*, const double*, double*, const double*, void*, const double*, double*);
typedef int (*sol_l)(int, const int64_t*, const int64_t*, const double*, double*, const double*, void*, const double*, double*);

int umfpack_di_symbolic(int32_t nr, int32_t nc, const int32_t *Ap, const int32_t *Ai, const double *Ax, void **S, const double *C, double *I) {
    REAL(umfpack_di_symbolic, sym_i); Site *s = here(); double t = now();
    int r = real_umfpack_di_symbolic(nr, nc, Ap, Ai, Ax, S, C, I);
    add(s, SYM, nr, now() - t); if (S && *S) put(*S, nr); return r;
}
int umfpack_dl_symbolic(int64_t nr, int64_t nc, const int64_t *Ap, const int64_t *Ai, const double *Ax, void **S, const double *C, double *I) {
    REAL(umfpack_dl_symbolic, sym_l); Site *s = here(); double t = now();
    int r = real_umfpack_dl_symbolic(nr, nc, Ap, Ai, Ax, S, C, I);
    add(s, SYM, nr, now() - t); if (S && *S) put(*S, nr); return r;
}
int umfpack_di_numeric(const int32_t *Ap, const int32_t *Ai, const double *Ax, void *S, void **N, const double *C, double *I) {
    REAL(umfpack_di_numeric, num_i); Site *s = here(); long n = get(S); double t = now();
    int r = real_umfpack_di_numeric(Ap, Ai, Ax, S, N, C, I);
    add(s, NUM, n, now() - t); if (N && *N) put(*N, n); return r;
}
int umfpack_dl_numeric(const int64_t *Ap, const int64_t *Ai, const double *Ax, void *S, void **N, const double *C, double *I) {
    REAL(umfpack_dl_numeric, num_l); Site *s = here(); long n = get(S); double t = now();
    int r = real_umfpack_dl_numeric(Ap, Ai, Ax, S, N, C, I);
    add(s, NUM, n, now() - t); if (N && *N) put(*N, n); return r;
}
int umfpack_di_solve(int sys, const int32_t *Ap, const int32_t *Ai, const double *Ax, double *X, const double *B, void *N, const double *C, double *I) {
    REAL(umfpack_di_solve, sol_i); Site *s = here(); double t = now();
    int r = real_umfpack_di_solve(sys, Ap, Ai, Ax, X, B, N, C, I);
    add(s, SOL, get(N), now() - t); return r;
}
int umfpack_dl_solve(int sys, const int64_t *Ap, const int64_t *Ai, const double *Ax, double *X, const double *B, void *N, const double *C, double *I) {
    REAL(umfpack_dl_solve, sol_l); Site *s = here(); double t = now();
    int r = real_umfpack_dl_solve(sys, Ap, Ai, Ax, X, B, N, C, I);
    add(s, SOL, get(N), now() - t); return r;
}

__attribute__((destructor)) static void report(void) {
    const char *path = getenv("UMFPROF_OUT");
    FILE *f = path ? fopen(path, "w") : NULL;
    if (!f) f = stderr;
    for (int i = 0; i < NSITE; ++i) {
        Site *s = &site[i];
        if (!s->used) continue;
        for (int op = 0; op < NOP; ++op)
            if (s->cnt[op])
                fprintf(f, "site %d %s calls %ld time %.6f nmin %ld nmax %ld\n", i, opname[op], s->cnt[op], s->t[op], s->nmin[op], s->nmax[op]);
        for (int k = 0; k < s->nf; ++k) {
            Dl_info d;
            if (dladdr(s->f[k], &d) && d.dli_fname)
                fprintf(f, "frame %d %s 0x%lx\n", i, d.dli_fname, (unsigned long)((uintptr_t)s->f[k] - (uintptr_t)d.dli_fbase - 1));
        }
    }
    if (f != stderr) fclose(f);
}
