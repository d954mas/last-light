#pragma once
#include "world/world.h"
void voyage_load(void);
bool voyage_ready(void);
void voyage_models(const World *w, bool onboard);
void voyage_hud(const World *w);
void voyage_close(void);
