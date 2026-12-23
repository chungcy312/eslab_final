/* Streaming keyword spotting adapted from estherhan1/ESlab_final_speechcontrol.
 * Runs from the main loop; DMA continues capturing while inference is running. */
#include "voice_control.h"
#include "tuner.h"
#include "kws_config.h"
#include "kws_features.h"
#include "kws_post.h"
#include "network.h"
#include "network_data.h"
#include <string.h>

AI_ALIGNED(32) static ai_u8 activations[AI_NETWORK_DATA_ACTIVATIONS_SIZE];
static ai_handle network = AI_HANDLE_NULL;
static ai_buffer *input, *output;
static float ring[KWS_N_FRAMES][KWS_N_MEL];
static unsigned head, frames, since_infer;
static uint32_t frame_number;
static uint32_t audio_cursor;
static kws_post_t post;

bool Voice_Start(void)
{
    if (network == AI_HANDLE_NULL) {
        ai_error e = ai_network_create_and_init(&network, (const ai_handle[]){activations}, NULL);
        if (e.type != AI_ERROR_NONE) { network = AI_HANDLE_NULL; return false; }
        input = ai_network_inputs_get(network, NULL);
        output = ai_network_outputs_get(network, NULL);
        if (!input || !output || !input[0].data || !output[0].data) return false;
    }
    kws_features_init();
    kws_post_init(&post);
    head = frames = since_infer = 0;
    frame_number = 0;
    audio_cursor = Tuner_AudioPosition();
    return true;
}

int Voice_Poll(void)
{
    if (network == AI_HANDLE_NULL) return 0;
    float samples[KWS_HOP_LEN], row[KWS_N_MEL];
    int read = Tuner_ReadAudio(&audio_cursor, samples);
    if (read < 0) { Voice_Start(); return 0; }
    if (read == 0 || !kws_features_push(samples, row)) return 0;
    ++frame_number;
    memcpy(ring[head], row, sizeof(row));
    head = (head + 1U) % KWS_N_FRAMES;
    if (frames < KWS_N_FRAMES) ++frames;
    if (frames < KWS_N_FRAMES || ++since_infer < KWS_INFER_EVERY) return 0;
    since_infer = 0;
    float *tensor = (float *)input[0].data;
    for (unsigned f = 0; f < KWS_N_FRAMES; ++f)
        memcpy(tensor + f * KWS_N_MEL, ring[(head + f) % KWS_N_FRAMES], sizeof(row));
    float mean = 0;
    for (unsigned i = 0; i < KWS_N_FRAMES * KWS_N_MEL; ++i) mean += tensor[i];
    mean /= (float)(KWS_N_FRAMES * KWS_N_MEL);
    for (unsigned i = 0; i < KWS_N_FRAMES * KWS_N_MEL; ++i) tensor[i] -= mean;
    if (ai_network_run(network, input, output) != 1) return 0;
    return kws_post_update(&post, (const float *)output[0].data, frame_number, NULL, NULL);
}
