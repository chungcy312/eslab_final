#include "kws_post.h"
#include <assert.h>
#include <stdio.h>

static void check_class(kws_cmd_t expected) {
    kws_post_t p; kws_post_init(&p);
    float scores[KWS_N_CLASSES] = {0};
    scores[expected] = 1.0f;
    unsigned fired = 0;
    for (unsigned frame = 8; frame <= 160; frame += 8) {
        kws_cmd_t result = kws_post_update(&p, scores, frame, 0, 0);
        if (result != KWS_CMD_NONE) { assert(result == expected); ++fired; }
    }
    assert(fired == 1); /* smoothed threshold, hold time and cooldown */
}
int main(void) {
    for (int command = KWS_CMD_MODE_TUNER; command < KWS_N_CLASSES; ++command)
        check_class((kws_cmd_t)command);
    kws_post_t p; kws_post_init(&p);
    float silence[KWS_N_CLASSES] = {1};
    for (unsigned i = 0; i < 100; ++i)
        assert(kws_post_update(&p, silence, i * 8, 0, 0) == KWS_CMD_NONE);
    puts("Chinese keyword decision tests passed");
}
