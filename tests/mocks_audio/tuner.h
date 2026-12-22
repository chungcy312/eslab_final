#ifndef TUNER_H
#define TUNER_H
#include <stdint.h>
#include <stdbool.h>
typedef struct { int unused; } DFSDM_Filter_HandleTypeDef;
typedef struct { int unused; } UART_HandleTypeDef;
#define HAL_OK 0
int HAL_DFSDM_FilterRegularStart_DMA(DFSDM_Filter_HandleTypeDef*, int32_t*, unsigned);
int HAL_UART_Transmit(UART_HandleTypeDef*, uint8_t*, uint16_t, unsigned);
uint32_t HAL_GetTick(void);
void Tuner_Start(DFSDM_Filter_HandleTypeDef*, UART_HandleTypeDef*);
void Tuner_Poll(void);
bool Tuner_AudioHealthy(void);
uint32_t Tuner_AudioPosition(void);
int Tuner_ReadAudio(uint32_t*, float[256]);
void HAL_DFSDM_FilterRegConvHalfCpltCallback(DFSDM_Filter_HandleTypeDef*);
void HAL_DFSDM_FilterRegConvCpltCallback(DFSDM_Filter_HandleTypeDef*);
#endif
