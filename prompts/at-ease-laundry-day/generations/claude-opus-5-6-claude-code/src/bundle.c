/* bundle.so: bundles the tiny copies that Cycles makes for moving objects.
   Before every picture with motion blur, Cycles (OptiXDevice::build_bvh) sends one motion transform of 224 bytes per moving object to the card, each as a copy of its own that waits until it is done.
   On a card that other programs use too, each copy waits for its turn: 1 to 6 ms, and with 5,000 to 20,000 moving petals and beads that is up to a minute a picture in which nothing is drawn.
   This library stands between Blender and the CUDA driver (LD_PRELOAD): it collects copies of exactly that size to neighbouring addresses and sends them as one, before the next call that could need them.
   The bytes that arrive on the card are the same. BUNDLE=0 switches it off, BUNDLE_SAY=1 tells what it did.
     gcc -O2 -shared -fPIC -o bundle.so bundle.c -ldl -lpthread */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef int R; typedef unsigned long long P; typedef void *C;
enum { LEAST = 160, STEP = 64, MOST = 160 + 64 * 14 };          /* sizeof(OptixSRTMotionTransform) = 160 with two keys, 64 more for each further key */

static void *(*real_dlsym)(void *, const char *);
static R (*h2d)(P, const void *, size_t), (*alloc)(P *, size_t), (*getctx)(C *), (*push)(C), (*pop)(C *), (*launch)(void *, unsigned, unsigned, unsigned, unsigned, unsigned, unsigned, unsigned, void *, void **, void **),
         (*sync_)(void), (*streamsync)(void *), (*d2h)(void *, P, size_t), (*memset8)(P, unsigned char, size_t), (*h2da)(P, const void *, size_t, void *), (*freemem)(P);
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static char *buf; static size_t room, used; static P start; static C owner; static long count, total, sends; static int on = -1, say;

static R flush_locked(void) {
    if (!used) return 0;
    C now = 0, x; getctx(&now); if (now != owner) push(owner);
    R r = h2d(start, buf, used); if (now != owner) pop(&x);
    total += count; sends++; if (say) fprintf(stderr, "bundle: %ld copies in one of %zu bytes, result %d\n", count, used, r);
    used = 0; count = 0; return r;
}
static R flush(void) { pthread_mutex_lock(&lock); R r = flush_locked(); pthread_mutex_unlock(&lock); return r; }

static R my_h2d(P d, const void *s, size_t n) {
    pthread_mutex_lock(&lock); C now = 0; R r = 0;
    int small = n >= LEAST && n <= MOST && (n - LEAST) % STEP == 0 && d % STEP == 0;
    if (small) {
        getctx(&now);
        if (used && (now != owner || d < start + used || d > start + used + STEP)) r = flush_locked();          /* only copies that follow each other directly (at most the gap that rounding up to 64 leaves) */
        size_t at = used ? (size_t)(d - start) : 0;
        if (at + n > room) { size_t m = (at + n) * 2 + 1048576; char *b = realloc(buf, m); if (!b) { flush_locked(); r = h2d(d, s, n); pthread_mutex_unlock(&lock); return r; } buf = b; room = m; }
        if (!used) { start = d; owner = now; } else if (at > used) memset(buf + used, 0, at - used);
        memcpy(buf + at, s, n); used = at + n; count++;
        pthread_mutex_unlock(&lock); return r;
    }
    r = flush_locked(); pthread_mutex_unlock(&lock); return r ? r : h2d(d, s, n);
}
/* whatever could read or replace what waits here sends it first */
static R my_alloc(P *p, size_t n) { R r = flush(); return r ? r : alloc(p, n); }
static R my_free(P p) { R r = flush(); return r ? r : freemem(p); }
static R my_d2h(void *d, P s, size_t n) { R r = flush(); return r ? r : d2h(d, s, n); }
static R my_memset8(P d, unsigned char v, size_t n) { R r = flush(); return r ? r : memset8(d, v, n); }
static R my_h2da(P d, const void *s, size_t n, void *q) { R r = flush(); return r ? r : h2da(d, s, n, q); }
static R my_sync(void) { R r = flush(); return r ? r : sync_(); }
static R my_streamsync(void *q) { R r = flush(); return r ? r : streamsync(q); }
static R my_launch(void *f, unsigned a, unsigned b, unsigned c, unsigned d, unsigned e, unsigned g, unsigned s, void *q, void **p, void **x) { R r = flush(); return r ? r : launch(f, a, b, c, d, e, g, s, q, p, x); }

static void done(void) { if (say) fprintf(stderr, "bundle: %ld small copies went in %ld\n", total, sends); }
static void init(void) {
    if (!real_dlsym) real_dlsym = (void *(*)(void *, const char *))dlvsym(RTLD_NEXT, "dlsym", "GLIBC_2.2.5");
    if (on < 0) { const char *a = getenv("BUNDLE"), *b = getenv("BUNDLE_SAY"); on = !(a && *a == '0'); say = b && *b == '1'; if (say) atexit(done); }
}
#define TAKE(N, V, M) if (!strcmp(name, N)) { *(void **)&V = p; return (void *)M; }
static __attribute__((noinline)) void *cuda(void *lib, const char *name) {
    void *p = real_dlsym(lib, name); if (!p) return p;
    if (!getctx) {          /* the driver is just being opened: take what sending needs from the same library */
        void *q = real_dlsym(lib, "cuMemcpyHtoD_v2"), *g = real_dlsym(lib, "cuCtxGetCurrent"), *u = real_dlsym(lib, "cuCtxPushCurrent_v2"), *o = real_dlsym(lib, "cuCtxPopCurrent_v2");
        if (!q || !g || !u || !o) return p;
        *(void **)&h2d = q; *(void **)&push = u; *(void **)&pop = o; *(void **)&getctx = g;
    }
    TAKE("cuMemcpyHtoD_v2", h2d, my_h2d) TAKE("cuMemAlloc_v2", alloc, my_alloc) TAKE("cuMemFree_v2", freemem, my_free) TAKE("cuMemcpyDtoH_v2", d2h, my_d2h) TAKE("cuMemsetD8_v2", memset8, my_memset8)
    TAKE("cuMemcpyHtoDAsync_v2", h2da, my_h2da) TAKE("cuCtxSynchronize", sync_, my_sync) TAKE("cuStreamSynchronize", streamsync, my_streamsync) TAKE("cuLaunchKernel", launch, my_launch)
    return p;
}
void *dlsym(void *lib, const char *name) {          /* everything that is not the driver's goes on with a jump, so that RTLD_NEXT still means the caller's own place */
    init(); if (on && name && name[0] == 'c' && name[1] == 'u') return cuda(lib, name);
    return real_dlsym(lib, name);
}
