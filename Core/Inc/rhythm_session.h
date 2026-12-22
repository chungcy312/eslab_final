#ifndef RHYTHM_SESSION_H
#define RHYTHM_SESSION_H
#include <stdint.h>
#include "training.h"

typedef struct {
    uint8_t pattern, ready, active, has_result, rating;
    int16_t error_ms;
    uint16_t score_tenths, combo, max_combo, total, threshold, peak, estimated_bpm;
} RhythmStatus;

typedef struct {
    uint16_t counts[4], hits, mean_abs_tenths, sd_tenths;
    int16_t mean_tenths;
} RhythmSummary;

void Rhythm_GetSummary(RhythmSummary *out);
void Rhythm_Start(Rhythm pattern, unsigned bpm);
void Rhythm_Monitor(void);
void Rhythm_Stop(void);
void Rhythm_SetThreshold(unsigned threshold);
void Rhythm_OnBeat(uint32_t now);
void Rhythm_OnSamples(const int32_t *pcm, unsigned count, uint32_t now);
void Rhythm_GetStatus(RhythmStatus *out);
#endif
