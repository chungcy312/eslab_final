#ifndef VOICE_CONTROL_H
#define VOICE_CONTROL_H
#include <stdbool.h>
/* Start a fresh audio window on entering metronome mode. */
bool Voice_Start(void);
/* Process available audio; returns a kws_cmd_t value, or KWS_CMD_NONE. */
int Voice_Poll(void);
#endif
