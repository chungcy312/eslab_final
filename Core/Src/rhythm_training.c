#include "training.h"
#include <stdlib.h>

/* Score windows scale with beat duration and never overlap adjacent targets.
 * All calculations use 1/40 ms units to avoid BPM-dependent rounding. */
static uint32_t timing_window40(const volatile Session *s, unsigned level)
{
    static const unsigned beat_percent[] = {4U, 8U, 12U};
    static const unsigned gap_percent[] = {20U, 35U, 45U};
    uint32_t beat = 4U * s->quarter40;
    uint32_t gap = s->rhythm == TRIPLET ? beat / 3U :
                   (s->rhythm == HORSE14 || s->rhythm == HORSE12) ? s->quarter40 : beat;
    uint32_t by_beat = beat * beat_percent[level] / 100U;
    uint32_t by_gap = gap * gap_percent[level] / 100U;
    return by_beat < by_gap ? by_beat : by_gap;
}

unsigned grade_timing(const volatile Session *s, int error)
{
    if (error == NO_CLAP || error == EXTRA_CLAP) return 3U;
    uint32_t magnitude = (uint32_t)(error < 0 ? -(int64_t)error : error) * 40U;
    for (unsigned level = 0; level < 3; ++level)
        if (magnitude <= timing_window40(s, level)) return level;
    return 3U;
}

/* Every target and every extra clap contributes to the cumulative score. */
static void record(volatile Session *s, int error, unsigned matches_target)
{
    static const unsigned weights[4] = {100, 90, 80, 0};
    unsigned rating = grade_timing(s, error);
    s->points += weights[rating];
    s->combo = rating == 3 ? 0 : s->combo + 1U;
    if (s->combo > s->max_combo) s->max_combo = s->combo;
    ++s->count;
    s->tenths[s->next] = (unsigned)((10U * s->points + s->count / 2U) / s->count);
    s->streak[s->next] = s->combo;
    s->error[s->next] = error;
    s->next = (s->next + 1U) % BEATS;
    if (s->used < BEATS) ++s->used;
    if (matches_target) s->scored = 1;
}

static int detect(unsigned peak, unsigned threshold, uint32_t now, unsigned gap);

// TIM6 runs at 10 kHz. In 1/40 ms units, a quarter beat is exactly ARR+1.
// Use unsigned timestamp arithmetic so long sessions survive tick rollover.
static void advance_target(volatile Session *s)
{
    if (s->rhythm == TRIPLET) {
        // Complementary intervals sum to one exact TIM6 period.
        uint32_t beat = 4U * s->quarter40;
        uint32_t third = (beat + 1U)/3U;
        s->target40 += s->second ? beat - third : third;
        s->second ^= 1U;
        return;
    }
    unsigned steps;
    // Horse rhythms alternate one and three quarter-beat intervals.
    if (s->rhythm == HORSE14) steps = s->second ? 1U : 3U;
    else steps = s->second ? 3U : 1U;
    s->target40 += steps * s->quarter40;
    s->second ^= 1U;
}

void rhythm_sample(volatile Session *s, uint32_t now, unsigned peak, unsigned threshold)
{
    if (s->rhythm == OFFBEAT) {
        if (s->active && now - s->start >= 45U && onset(peak, threshold, now)) {
            int error = (int)(now - s->start) - (int)s->half;
            if (!s->scored && grade_timing(s, error) < 3U)
                record(s, error, 1U);
            else
                record(s, EXTRA_CLAP, 0U);
        }
        return;
    }
    // Horse rhythms require claps on the click. Learn the click's peak
    // during the four count-in beats, then reject comparable peaks only
    // during the 20 ms pulse and its decay. Keep the normal threshold
    // for the quiet-gap detector, including across downbeats.
    if ((s->rhythm == HORSE12 || s->rhythm == HORSE14) &&
        s->ready > 0 && now-s->start < 40U) {
        if (s->active == 0) {
            if (peak > s->click_peak) s->click_peak = peak;
            return;
        }
        if (peak <= s->click_peak + s->click_peak/4U) peak = 0;
    }
    if (s->ready < COUNT_IN) return;
    // Suppress the click before onset detection so it cannot block slot 2.
    if (s->rhythm == TRIPLET && (s->active == 0 || now-s->start < 40U)) return;
    // The last count-in anchors the first downbeat. Allow early hits across
    // beat boundaries, but never assign one clap to two targets.
    int32_t delta = (int32_t)(now*40U - s->target40);
    int32_t limit = (int32_t)timing_window40(s, 2U);
    unsigned missed = 0;
    while (delta > limit && missed < 8U) {
        record(s, NO_CLAP, 1U);
        advance_target(s);
        delta = (int32_t)(now*40U - s->target40);
        ++missed;
    }
    if (delta > limit) return; /* Catch up in bounded work on the next sample. */
    unsigned gap = s->rhythm == TRIPLET ? s->quarter40/45U : s->quarter40/60U;
    if (gap > 110) gap = 110;
    if (detect(peak, threshold, now, gap)) {
        if (delta >= -limit) {
            record(s, (delta + (delta < 0 ? -20 : 20))/40, 1U);
            advance_target(s);
        } else if (s->active) {
            record(s, EXTRA_CLAP, 0U);
        }
    }
}

void downbeat(volatile Session *s, uint32_t now)
{
    if (s->ready < COUNT_IN) {
        s->start = now;
        ++s->ready;
        if (s->ready == COUNT_IN) {
            s->target40 = now*40U + 4U*s->quarter40;
            if (s->rhythm == TRIPLET) s->target40 += (4U*s->quarter40 + 1U)/3U;
        }
        return;
    }
    if (s->rhythm != OFFBEAT) {
        s->start = now;
        s->active = 1;
        return;
    }
    if (s->active && !s->scored) record(s, NO_CLAP, 1U);
    s->start = now;
    s->active = 1;
    s->scored = 0;
}

void clap(volatile Session *s, uint32_t now)
{
    int error = (int)(now - s->start) - (int)s->half;
    if (s->active && !s->scored && grade_timing(s, error) < 3U)
        record(s, error, 1U);
    else if (s->active)
        record(s, EXTRA_CLAP, 0U);
}

static unsigned quiet, armed;
static uint32_t last;
void reset_detector(void)
{
    quiet = 0;
    armed = 1;
}

// One peak per millisecond. Require a quiet gap and a refractory period.
int onset(unsigned peak, unsigned threshold, uint32_t now)
{
    return detect(peak,threshold,now,110);
}

static int detect(unsigned peak, unsigned threshold, uint32_t now, unsigned gap)
{
    if (!armed) {
        if (peak < threshold/2) {
            if (quiet < 25) quiet++;
        } else quiet = 0;
        if (quiet >= 25 && now-last >= gap) armed = 1;
    }
    if (!armed || peak < threshold) return 0;
    armed = quiet = 0;
    last = now;
    return 1;
}

#define TAP_WINDOW 9U
static uint32_t taps[TAP_WINDOW];
static unsigned n;

void reset_taps(void) { n = 0; }

unsigned tap_bpm(uint32_t now)
{
    if (n && now - taps[n-1] > 2000U) n = 0;
    if (n == TAP_WINDOW) {
        for (unsigned i = 1; i < n; ++i) taps[i-1] = taps[i];
        --n;
    }
    taps[n++] = now;
    if (n < 2) return 0;

    // Median pairwise period (Theil-Sen). One late onset only affects
    // pairs containing it. Unsigned subtraction handles tick wrap.
    uint32_t periods[TAP_WINDOW * (TAP_WINDOW-1) / 2];
    unsigned count = 0;
    for (unsigned i = 0; i < n-1; ++i) {
        for (unsigned j = i+1; j < n; ++j) {
            uint32_t beats = j-i;
            uint32_t us = ((taps[j]-taps[i])*1000U + beats/2)/beats;
            unsigned k = count++;
            while (k && periods[k-1] > us) {
                periods[k] = periods[k-1];
                --k;
            }
            periods[k] = us;
        }
    }
    uint32_t period = (periods[(count-1)/2] + periods[count/2])/2;
    return period ? (60000000U + period/2)/period : 0;
}
