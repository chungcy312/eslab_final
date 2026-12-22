#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "tuner.h"
#include "tuner_pitch.h"

static int32_t *dma;
static unsigned sample_count, callbacks;
int HAL_DFSDM_FilterRegularStart_DMA(DFSDM_Filter_HandleTypeDef *f, int32_t *buffer, unsigned size)
{ (void)f; assert(size == 32); dma = buffer; return HAL_OK; }
int HAL_UART_Transmit(UART_HandleTypeDef *u, uint8_t *data, uint16_t n, unsigned timeout)
{ (void)u; (void)data; (void)n; (void)timeout; return HAL_OK; }
uint32_t HAL_GetTick(void) { return callbacks; }
void Rhythm_OnSamples(const int32_t *p, unsigned count, uint32_t now)
{ (void)p; (void)now; assert(count == 16); ++callbacks; }
void BLE_Music_Tuner(unsigned a, uint32_t b, uint32_t c, int16_t d, const char *e)
{ (void)a; (void)b; (void)c; (void)d; (void)e; }
float TunerPitch_Estimate(const float *frame) { (void)frame; return 0; }
bool TunerPitch_NearestNote(float hz, TunerNote *note) { (void)hz; (void)note; return false; }
static void block(DFSDM_Filter_HandleTypeDef *filter, unsigned number)
{
    unsigned offset = (number & 1U) ? 16U : 0U;
    for (unsigned j = 0; j < 16; ++j) dma[offset+j] = (int32_t)((sample_count++) << 8);
    if (offset) HAL_DFSDM_FilterRegConvCpltCallback(filter);
    else HAL_DFSDM_FilterRegConvHalfCpltCallback(filter);
}
int main(void)
{
    DFSDM_Filter_HandleTypeDef filter = {0}; UART_HandleTypeDef uart = {0};
    Tuner_Start(&filter, &uart);
    uint32_t cursor = Tuner_AudioPosition(); float samples[256];
    for (unsigned i = 0; i < 15; ++i) block(&filter, i);
    assert(Tuner_ReadAudio(&cursor, samples) == 0);
    block(&filter, 15);
    assert(Tuner_ReadAudio(&cursor, samples) == 1 && cursor == 256);
    for (unsigned i = 0; i < 256; ++i)
        assert(fabsf(samples[i] - (float)i / 1953125.0f) < 1e-8f);
    uint32_t stale = cursor;
    for (unsigned i = 16; i < 16 + 256; ++i) block(&filter, i);
    assert(Tuner_ReadAudio(&stale, samples) == -1);
    puts("Shared DMA blocks and 256-sample voice input: passed");
}
