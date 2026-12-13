#pragma once
#include "world/world.h"
void voyage_start(World *w);
void voyage_tick(World *w, const game_input_frame_t *keys, float dt, float width, float height, float dpr);
float voyage_ui_scale(float width, float height, float dpr);
void voyage_camera(const World *w, float *x, float *y, float *z, float *yaw);
