#ifndef BLE_MUSIC_H
#define BLE_MUSIC_H
#include <stdint.h>
void BLE_Music_Init(void);
void BLE_Music_Poll(void);
void BLE_Music_Beat(void);
void BLE_Music_State(unsigned mode,unsigned running,unsigned bpm,unsigned sound);
void BLE_Music_Tuner(unsigned status, uint32_t freq,uint32_t target,int16_t cents,const char *note);
void Music_Command(char *line);
#endif
