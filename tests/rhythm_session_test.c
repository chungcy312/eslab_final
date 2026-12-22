#include <assert.h>
#include <stdio.h>
#include "rhythm_session.h"

int main(void) {
    Rhythm_Start(OFFBEAT, 80);
    RhythmStatus status;
    Rhythm_GetStatus(&status); assert(status.ready == 0 && status.threshold == 800);
    Rhythm_OnBeat(750); Rhythm_OnBeat(1500); Rhythm_OnBeat(2250); Rhythm_OnBeat(3000);
    Rhythm_OnBeat(3750);
    int32_t samples[16] = {20000000};
    Rhythm_OnSamples(samples, 16, 4120); /* 5 ms early at 80 BPM */
    Rhythm_GetStatus(&status);
    assert(status.ready == 4 && status.active && status.has_result);
    assert(status.error_ms == -5 && status.score_tenths == 1000 && status.total == 1);
    Rhythm_OnBeat(4500); Rhythm_OnBeat(5250); /* missed following target */
    Rhythm_Stop(); Rhythm_GetStatus(&status);
    assert(status.total == 2 && status.max_combo == 1 && status.combo == 0);
    RhythmSummary summary; Rhythm_GetSummary(&summary);
    assert(summary.counts[0] == 1 && summary.counts[3] == 1 && summary.hits == 1);
    assert(summary.mean_tenths == -50 && summary.mean_abs_tenths == 50 && summary.sd_tenths == 0);
    Rhythm_SetThreshold(3000); Rhythm_Monitor(); Rhythm_GetStatus(&status);
    assert(status.pattern == 4 && status.threshold == 3000 && !status.has_result);
    puts("Rhythm audio input, timing, summary and monitor: passed");
}
