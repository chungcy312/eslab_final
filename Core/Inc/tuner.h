#ifndef TUNER_H
#define TUNER_H

#include "main.h"
#include <stdbool.h>

void Tuner_Start(DFSDM_Filter_HandleTypeDef *filter, UART_HandleTypeDef *uart);
void Tuner_Poll(void);
bool Tuner_AudioHealthy(void);

/* Shared 16 kHz PCM ring: cursor is a sample position; read 256 samples. */
uint32_t Tuner_AudioPosition(void);
int Tuner_ReadAudio(uint32_t *cursor, float samples[256]);

#endif
