#pragma once
#include "world/world.h"
#include <stdbool.h>
bool storm_prepare(void);
void storm_draw(const World *world);
void storm_shutdown(void);
