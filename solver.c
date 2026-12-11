/*
 * solver.c - Starter for Cache Lab Bonus.
 * solve() is called once per mystery cache. See solver.h and README.md.
 */
#include "solver.h"

static uint32_t block_bytes;

/* All n distinct sequential blocks can stay resident simultaneously. */
static int all_hit_sequential(int n)
{
    cache_flush();
    for (int i = 0; i < n; i++)
        cache_load((uint32_t)i * block_bytes);
    for (int i = 0; i < n; i++) {
        if (!cache_load((uint32_t)i * block_bytes))
            return 0;
    }
    return 1;
}

/* All n blocks in one set can stay resident simultaneously. */
static int all_hit_same_set(int n, int capacity_blocks)
{
    cache_flush();
    for (int i = 0; i < n; i++)
        cache_load((uint32_t)i * (uint32_t)capacity_blocks * block_bytes);
    for (int i = 0; i < n; i++) {
        if (!cache_load((uint32_t)i * (uint32_t)capacity_blocks * block_bytes))
            return 0;
    }
    return 1;
}

static int log2_int(int x)
{
    int p = 0;
    while ((1 << p) < x)
        p++;
    return p;
}

void solve(void)
{
    int b = 0;

    /* Block size: first offset that falls outside block 0. */
    cache_flush();
    cache_load(0);
    while (b < 31 && cache_load(1u << b))
        b++;
    block_bytes = 1u << b;

    /* Capacity in blocks C = 2^s * E. */
    int lo = 1, hi = 8193;
    while (lo < hi) {
        int mid = (lo + hi) / 2;
        if (all_hit_sequential(mid))
            lo = mid + 1;
        else
            hi = mid;
    }
    int capacity = lo - 1;

    /* Associativity: same-set addresses are spaced by C blocks. */
    lo = 1;
    hi = 17;
    while (lo < hi) {
        int mid = (lo + hi) / 2;
        if (all_hit_same_set(mid, capacity))
            lo = mid + 1;
        else
            hi = mid;
    }
    int E = lo - 1;
    int S = capacity / E;
    int s = log2_int(S);

    /* Write-allocate: does a store miss bring the block in? */
    cache_flush();
    cache_store(0);
    int write_allocate = cache_load(0) ? 1 : 0;

    /* Replacement policy (not graded when E == 1). */
    int policy = POLICY_LRU;
    if (E > 1) {
        /* With E+1 lines cycling in one set, LRU/FIFO never hit after
           the first pass; a random policy produces plenty of hits. */
        cache_flush();
        for (int i = 0; i <= E; i++)
            cache_load((uint32_t)i * (uint32_t)capacity * block_bytes);
        int hits = 0;
        for (int rep = 0; rep < 20; rep++) {
            for (int i = 0; i <= E; i++) {
                hits += cache_load((uint32_t)i * (uint32_t)capacity *
                                   block_bytes);
            }
        }
        if (hits > 0) {
            policy = POLICY_RANDOM;
        } else {
            /* Make A0 most recently used; LRU then evicts A1 while
               FIFO still evicts A0. */
            cache_flush();
            for (int i = 0; i < E; i++)
                cache_load((uint32_t)i * (uint32_t)capacity * block_bytes);
            cache_load(0);
            cache_load((uint32_t)E * (uint32_t)capacity * block_bytes);
            policy = cache_load(0) ? POLICY_LRU : POLICY_FIFO;
        }
    }

    report(b, s, E, policy, write_allocate);
}
