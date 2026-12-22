/* Adapted from ystsai5433/embedded-systems-final_metronome, feature/rhythm-training.
 * Callbacks execute in DMA/TIM interrupts; all microphone consumers share one DMA. */
#include "rhythm_session.h"
#include "main.h"
#include <string.h>
#include <math.h>

enum { STATE_OFF, STATE_TRAIN, STATE_MONITOR };
static volatile unsigned state, threshold = 800U, peak_level, estimated_bpm, current_pattern;
static volatile Session session;
static int32_t dc;

void Rhythm_Start(Rhythm pattern, unsigned bpm)
{
    uint32_t mask = __get_PRIMASK(); __disable_irq();
    state = STATE_OFF;
    session = (Session){0};
    session.rhythm = pattern; current_pattern = pattern;
    session.quarter40 = (600000U + bpm / 2U) / bpm;
    session.half = (30000U + bpm / 2U) / bpm;
    reset_detector(); reset_taps(); dc = 0; peak_level = estimated_bpm = 0;
    state = STATE_TRAIN;
    __set_PRIMASK(mask);
}
void Rhythm_Monitor(void)
{
    uint32_t mask = __get_PRIMASK(); __disable_irq();
    state = STATE_OFF; session = (Session){0}; current_pattern = 4U;
    reset_detector(); reset_taps(); dc = 0; peak_level = estimated_bpm = 0;
    state = STATE_MONITOR;
    __set_PRIMASK(mask);
}
void Rhythm_Stop(void) { state = STATE_OFF; }
void Rhythm_SetThreshold(unsigned value) { threshold = value; }
void Rhythm_OnBeat(uint32_t now)
{
    /* DMA has higher priority; protect shared Session during downbeat. */
    uint32_t mask = __get_PRIMASK(); __disable_irq();
    if (state == STATE_TRAIN) downbeat(&session, now);
    __set_PRIMASK(mask);
}
void Rhythm_OnSamples(const int32_t *pcm, unsigned count, uint32_t now)
{
    if (state == STATE_OFF) return;
    unsigned peak = 0;
    for (unsigned i = 0; i < count; ++i) {
        int32_t x = pcm[i] >> 8;
        dc += (x - dc) / 32;
        int32_t delta = x - dc;
        unsigned level = (unsigned)(delta < 0 ? -delta : delta) / 64U;
        if (level > peak) peak = level;
    }
    if (peak > peak_level) peak_level = peak;
    if (state == STATE_TRAIN) rhythm_sample(&session, now, peak, threshold);
    else if (onset(peak, threshold, now)) estimated_bpm = tap_bpm(now);
}
void Rhythm_GetStatus(RhythmStatus *out)
{
    uint32_t mask = __get_PRIMASK(); __disable_irq();
    memset(out, 0, sizeof(*out));
    out->pattern = (uint8_t)current_pattern;
    out->ready = session.ready; out->active = session.active;
    out->threshold = threshold; out->peak = peak_level > 65535U ? 65535U : peak_level;
    peak_level = 0;
    out->estimated_bpm = estimated_bpm > 65535U ? 65535U : estimated_bpm;
    out->total = session.count > 65535U ? 65535U : session.count;
    out->combo = session.combo > 65535U ? 65535U : session.combo;
    out->max_combo = session.max_combo > 65535U ? 65535U : session.max_combo;
    if (session.used) {
        unsigned last = (session.next + BEATS - 1U) % BEATS;
        out->has_result = 1; out->error_ms = session.error[last];
        out->rating = grade_timing(&session, session.error[last]); out->score_tenths = session.tenths[last];
    }
    __set_PRIMASK(mask);
}

/* Summary of the latest 16 results; the displayed score covers the full session. */
void Rhythm_GetSummary(RhythmSummary *out)
{
    Session snapshot;
    uint32_t mask = __get_PRIMASK(); __disable_irq();
    snapshot = session;
    __set_PRIMASK(mask);
    memset(out, 0, sizeof(*out));
    int32_t sum = 0, absolute = 0, squares = 0;
    for (unsigned i = 0; i < snapshot.used; ++i) {
        int error = snapshot.error[i];
        ++out->counts[grade_timing(&snapshot, error)];
        if (error != NO_CLAP && error != EXTRA_CLAP) {
            sum += error; absolute += error < 0 ? -error : error;
            squares += error * error; ++out->hits;
        }
    }
    if (out->hits) {
        unsigned n = out->hits;
        int32_t magnitude = (sum < 0 ? -sum : sum);
        int32_t mean_magnitude = (int32_t)((magnitude * 10U + n/2U) / n);
        out->mean_tenths = (int16_t)(sum < 0 ? -mean_magnitude : mean_magnitude);
        out->mean_abs_tenths = (uint16_t)((absolute * 10 + n/2) / n);
        float variance = ((float)squares / n) - ((float)sum / n) * ((float)sum / n);
        out->sd_tenths = (uint16_t)(10.0f * sqrtf(variance > 0 ? variance : 0) + 0.5f);
    }
}
