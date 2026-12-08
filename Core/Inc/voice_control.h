#ifndef VOICE_CONTROL_H
#define VOICE_CONTROL_H
#include <stdbool.h>
/* Start a fresh audio window on entering metronome mode. */
bool Voice_Start(void);
/* Process available audio; returns +1 (up), -1 (down), or 0. */
int Voice_Poll(void);
#endif
