#include "features/game_features.h"
#include "core/nt_platform.h"
#include <math.h>
#ifdef NT_PLATFORM_WEB
#include "render/storm.h"
#include "window/nt_window.h"
#endif

#include "features/navigation.h"
void game_features_init(World *world) {
    voyage_start(world);
}

void game_features_update(World *world, float dt) {
    world->elapsed_seconds += fminf(dt,.08F);
}

void game_features_update_root(World *world, float dt, const game_input_frame_t *input) {
#ifdef NT_PLATFORM_WEB
    voyage_tick(world, input, dt, (float)g_nt_window.fb_width, (float)g_nt_window.fb_height, g_nt_window.dpr);
#else
    voyage_tick(world, input, dt, 1280, 720, 1);
#endif
}

void game_features_react(World *world) {
    (void)world;
}

void game_features_record(World *world) {
    (void)world;
}

void game_features_draw_world(World *world) {
    (void)world;
#ifdef NT_PLATFORM_WEB
    storm_draw(world);
#endif
}

void game_features_draw_ui(World *world, const game_input_frame_t *input) {
    (void)world;
    (void)input;
}

void game_features_shutdown(World *world) {
    (void)world;
#ifdef NT_PLATFORM_WEB
    storm_shutdown();
#endif
}
