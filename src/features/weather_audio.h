#pragma once
#include <stdbool.h>
#include "world/world.h"
void weather_audio_update(const World *world, bool gesture, bool paused);
void weather_audio_shutdown(void);
