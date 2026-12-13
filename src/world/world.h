#pragma once
#include "features/director.h"
#include "game_input.h"

typedef struct {
    float x, y;
    unsigned role;
} Contact;

typedef struct World {
    director_t director;
    float elapsed_seconds, east, north, heading, speed, look, pitch;
    float rudder, turn_rate, repeat, distance, path, stride, side, sway, course, finale, foot_lift;
    int gear;
    bool ashore, arrived, touch, moored;
    Contact contacts[GAME_INPUT_POINTER_CAPACITY];
} World;
