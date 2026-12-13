#ifndef LAST_LIGHT_DIRECTOR_H
#define LAST_LIGHT_DIRECTOR_H

#include <stdbool.h>
#include <stdint.h>

typedef struct director_t {
    float flash, bolt_yaw;
    float beast_x, beast_z, beast_y, beast_yaw, beast_strength;
    float impact;
    const char *hint;
    bool thunder, roar;

    uint32_t seed, encounters;
    float time, next_bolt, bolt_at, thunder_at;
    float next_crossing, crossing_at, duration, side;
    float center_x, center_z, clearance, exposure;
    float next_hint, hint_end, idle, off_course;
    bool crossing, was_helm, was_ashore;
} director_t;

// Angles turn clockwise from north. Speed is signed m/s. Pulses last one update.
void director_update(director_t *d, float dt, float east, float north, float heading,
                     float yaw, float speed, float distance, bool helm, bool ashore, bool arrived);

#endif
