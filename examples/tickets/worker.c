typedef unsigned word;

static word next;
static word ready;
static word votes;
static word buckets[4];

static word claim(void) {
    word ticket = __atomic_load_n(&next, __ATOMIC_RELAXED);
    while (!__atomic_compare_exchange_n(&next, &ticket, ticket + 1, 0,
                                         __ATOMIC_RELAXED, __ATOMIC_RELAXED)) {}
    return ticket;
}

int worker(word hart) {
    if (hart >= 4) return 1;
    word slot = claim();
    if (slot >= 4) return 2;
    buckets[slot] = 1u << hart;
    __atomic_fetch_or(&votes, 1u << hart, __ATOMIC_RELAXED);
    __atomic_fetch_add(&ready, 1, __ATOMIC_RELEASE);
    if (hart != 0) return 0;
    while (__atomic_load_n(&ready, __ATOMIC_ACQUIRE) != 4) {}
    word seen = 0;
    for (word i = 0; i < 4; ++i) seen |= buckets[i];
    int ok = seen == 15 && __atomic_load_n(&votes, __ATOMIC_RELAXED) == 15;
    volatile unsigned char *uart = (volatile unsigned char *)0x10000000;
    *uart = ok ? '4' : '!';
    *uart = '\n';
    return !ok;
}
