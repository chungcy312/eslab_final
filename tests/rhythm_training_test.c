#include <assert.h>
#include <stdio.h>
#include "training.h"

static Session setup(Rhythm rhythm, unsigned bpm)
{
    Session s = {0};
    s.rhythm = rhythm;
    s.quarter40 = (600000U + bpm/2U) / bpm;
    s.half = (30000U + bpm/2U) / bpm;
    unsigned period = (60000U + bpm/2U) / bpm;
    reset_detector();
    for (unsigned i = 1; i <= 4; ++i) downbeat(&s, i * period);
    assert(s.ready == 4);
    return s;
}

static Session simulate(unsigned bpm, int echo, int extra)
{
    Session s = setup(OFFBEAT, bpm);
    unsigned period = 60000U / bpm;
    for (unsigned beat = 5; beat < 28; ++beat) {
        unsigned start = beat * period;
        downbeat(&s, start);
        for (unsigned t = 1; t < period; ++t) {
            unsigned peak = (echo ? t == 80 : t == period/2 || (extra && t == period-10)) ? 1000 : 0;
            rhythm_sample(&s, start+t, peak, 800);
        }
    }
    return s;
}

static Session simulate_pattern(Rhythm rhythm, unsigned bpm)
{
    Session s = setup(rhythm, bpm);
    unsigned period = 60000U / bpm;
    for (unsigned beat = 5; beat < 28; ++beat) {
        unsigned start = beat * period;
        downbeat(&s, start);
        for (unsigned t = 0; t < period; ++t) {
            unsigned first = rhythm == OFFBEAT ? period / 2 :
                             rhythm == TRIPLET ? (period + 1U) / 3U : 0U;
            unsigned second = rhythm == TRIPLET ? (2U * period + 1U) / 3U :
                              rhythm == HORSE14 ? (3U * period + 2U) / 4U :
                              rhythm == HORSE12 ? (period + 2U) / 4U : period;
            rhythm_sample(&s, start + t, (t == first || t == second) ? 1000U : 0U, 800U);
        }
    }
    return s;
}

int main(void)
{
    const unsigned bpms[] = {60, 120, 240};
    for (unsigned r = 0; r < 4; ++r) {
        for (unsigned i = 0; i < 3; ++i) {
            unsigned period = 60000U / bpms[i];
            Session s = setup((Rhythm)r, bpms[i]);
            assert(grade_timing(&s, (int)(period * 2 / 100)) == 0); /* 2% beat */
            assert(grade_timing(&s, (int)(period * 6 / 100)) == 1); /* 6% beat */
            assert(grade_timing(&s, (int)(period * 10 / 100)) == 2); /* 10% beat */
            assert(grade_timing(&s, (int)(period * 15 / 100)) == 3); /* 15% beat */
            assert(grade_timing(&s, NO_CLAP) == 3 && grade_timing(&s, EXTRA_CLAP) == 3);
        }
    }
    for (unsigned r = 0; r < 4; ++r) {
        for (unsigned i = 0; i < 3; ++i) {
            Session correct = simulate_pattern((Rhythm)r, bpms[i]);
            assert(correct.count >= 20);
            assert(correct.tenths[(correct.next + BEATS - 1) % BEATS] == 1000);
        }
    }
    Session noise60 = simulate(60, 1, 0), noise240 = simulate(240, 1, 0);
    assert(noise60.points == 0 && noise240.points == 0);
    Session perfect60 = simulate(60, 0, 0), perfect240 = simulate(240, 0, 0);
    assert(perfect60.tenths[(perfect60.next + BEATS - 1) % BEATS] == 1000);
    assert(perfect240.tenths[(perfect240.next + BEATS - 1) % BEATS] == 1000);
    Session extra60 = simulate(60, 0, 1), extra240 = simulate(240, 0, 1);
    assert(extra60.tenths[(extra60.next + BEATS - 1) % BEATS] == 500);
    assert(extra240.tenths[(extra240.next + BEATS - 1) % BEATS] == 500);
    assert(extra60.combo == 0 && extra240.combo == 0);
    /* Older misses cannot disappear after 16 later perfect hits. */
    Session cumulative = setup(OFFBEAT, 60);
    for (unsigned beat = 5; beat < 30; ++beat) {
        unsigned start = beat * 1000U;
        downbeat(&cumulative, start);
        for (unsigned t = 1; t < 1000; ++t)
            rhythm_sample(&cumulative, start + t, (beat >= 13 && t == 500) ? 1000 : 0, 800);
    }
    assert(cumulative.count > BEATS);
    assert(cumulative.tenths[(cumulative.next + BEATS - 1) % BEATS] < 1000);
    puts("Tempo-normalized ratings, false triggers, extras and cumulative score: passed");
}
