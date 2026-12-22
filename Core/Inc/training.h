#pragma once
#include <stdint.h>
#define BEATS 16
#define COUNT_IN 4U
#define NO_CLAP 10000
#define EXTRA_CLAP 10001
typedef enum { OFFBEAT, TRIPLET, HORSE14, HORSE12 } Rhythm;
typedef struct {
    Rhythm rhythm;
    unsigned second, click_peak;
    uint32_t target40, quarter40;
    unsigned ready, active, scored;
    unsigned count, used, next;
    uint32_t start, half;
    int error[BEATS];
    uint64_t points;
    unsigned combo, max_combo;
    // Store the score at each beat, even if UART output falls behind.
    unsigned tenths[BEATS], streak[BEATS];
} Session;

void rhythm_sample(volatile Session *s, uint32_t now, unsigned peak, unsigned threshold);
void downbeat(volatile Session *s, uint32_t now);
void clap(volatile Session *s, uint32_t now);
unsigned grade_timing(const volatile Session *s, int error);
int onset(unsigned peak, unsigned threshold, uint32_t now);
void reset_detector(void);
unsigned tap_bpm(uint32_t now);
void reset_taps(void);
