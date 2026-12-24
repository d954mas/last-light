#include "nt_builder.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool add_music(NtBuilderContext *ctx, const char *path) {
    static const char directory[] = "assets/audio/music";
    static const char suffix[] = ".mp3";
    char id[512];
    const size_t path_length = strlen(path);
    if (path_length < sizeof directory + sizeof suffix || path_length - 11U >= sizeof id ||
        strncmp(path, directory, sizeof directory - 1U) != 0 || path[sizeof directory - 1U] != '/' ||
        strcmp(path + path_length - 4U, ".mp3") != 0) { return false; }
    FILE *file = fopen(path, "rb");
    if (file == NULL) { return false; }
    if (fseek(file, 0, SEEK_END) != 0) { (void)fclose(file); return false; }
    const long length = ftell(file);
    if (length <= 0 || (uint64_t)length > UINT32_MAX || fseek(file, 0, SEEK_SET) != 0) {
        (void)fclose(file);
        return false;
    }
    uint8_t *bytes = malloc((size_t)length);
    const bool read = bytes != NULL && fread(bytes, 1, (size_t)length, file) == (size_t)length;
    const bool closed = fclose(file) == 0;
    const int written = snprintf(id, sizeof id, "%.*s", (int)(path_length - 11U), path + 7U);
    if (read && closed && written > 0 && (size_t)written < sizeof id) {
        nt_builder_add_blob(ctx, bytes, (uint32_t)length, id);
    }
    free(bytes);
    return read && closed && written > 0 && (size_t)written < sizeof id;
}

static void add_model(NtBuilderContext *ctx, const char *path) {
    nt_glb_scene_t scene;
    const nt_build_result_t result = nt_builder_parse_glb_scene(&scene, path);
    NT_BUILD_ASSERT(result == NT_BUILD_OK);
    NtStreamLayout streams[] = {
        {"POSITION", NT_STREAM_FLOAT32, 3, false, 0, NT_LOC_POSITION},
        {"NORMAL", NT_STREAM_FLOAT32, 3, false, 0, NT_LOC_NORMAL},
        {"COLOR_0", NT_STREAM_FLOAT32, 3, false, 0, NT_LOC_COLOR},
        {"TEXCOORD_0", NT_STREAM_FLOAT32, 2, false, 0, NT_LOC_UV0},
    };
    const nt_mesh_opts_t opts = {.layout=streams, .stream_count=4U, .tangent_mode=NT_TANGENT_AUTO};
    for (uint32_t i=0;i<scene.meshes[0].primitive_count;++i) {
        char id[128];
        (void)snprintf(id,sizeof id,"%s.%u",path,i);
        nt_builder_add_scene_mesh(ctx,&scene,0U,i,id,&opts);
    }
    nt_builder_free_glb_scene(&scene);
}

static const unsigned char s_foundation_marker[] = {0U};
int main(int argc, char *argv[]) {
    if (argc < 3) {
        (void)fprintf(stderr, "Usage: build_game_packs <pack_dir> <header_dir> [music.mp3 ...]\n");
        return 1;
    }
    char path[512];
    if (snprintf(path, sizeof path, "%s/game.ntpack", argv[1]) >= (int)sizeof path) {
        return 1;
    }
    NtBuilderContext *ctx = nt_builder_start_pack(path);
    if (ctx == NULL) {
        (void)fprintf(stderr, "failed to start empty game pack\n");
        return 1;
    }
    nt_builder_set_header_dir(ctx, argv[2]);
    nt_builder_set_cache_dir(ctx, "build/sea-cache");
    nt_builder_set_threads_auto(ctx);
    nt_builder_add_shader(ctx, "assets/shaders/screen.vert", NT_BUILD_SHADER_VERTEX);
    nt_builder_add_shader(ctx, "assets/shaders/swell.vert", NT_BUILD_SHADER_VERTEX);
    nt_builder_add_shader(ctx, "assets/shaders/horizon.frag", NT_BUILD_SHADER_FRAGMENT);
    nt_builder_add_shader(ctx, "assets/shaders/water.frag", NT_BUILD_SHADER_FRAGMENT);
    nt_builder_add_shader(ctx, "assets/shaders/spray.frag", NT_BUILD_SHADER_FRAGMENT);
    nt_builder_add_shader(ctx, "assets/shaders/deck.frag", NT_BUILD_SHADER_FRAGMENT);
    nt_builder_add_shader(ctx, "assets/shaders/bright.frag", NT_BUILD_SHADER_FRAGMENT);
    nt_builder_add_shader(ctx, "assets/shaders/voyage.vert", NT_BUILD_SHADER_VERTEX);
    nt_builder_add_shader(ctx, "assets/shaders/voyage.frag", NT_BUILD_SHADER_FRAGMENT);
    add_model(ctx,"assets/models/kraken.glb");
    add_model(ctx,"assets/models/manta.glb");
    add_model(ctx,"assets/models/legs.glb");
    add_model(ctx,"assets/models/walker.glb");
    add_model(ctx,"assets/models/tendril.glb");
    add_model(ctx,"assets/models/hull.glb");

    add_model(ctx,"assets/models/sailor.glb");
    add_model(ctx,"assets/models/wheel.glb");
    add_model(ctx,"assets/models/lever.glb");
    add_model(ctx,"assets/models/needle.glb");
    add_model(ctx,"assets/models/leviathan.glb");
    add_model(ctx,"assets/models/island.glb");
    add_model(ctx,"assets/models/island_far.glb");
    (void)nt_builder_add_asset_root(ctx, GAME_ENGINE_ASSETS_DIR "/shaders");
    nt_builder_add_shader(ctx, GAME_ENGINE_ASSETS_DIR "/shaders/slug_text.vert", NT_BUILD_SHADER_VERTEX);
    nt_builder_rename(ctx, GAME_ENGINE_ASSETS_DIR "/shaders/slug_text.vert", "helm.vert");
    nt_builder_add_shader(ctx, GAME_ENGINE_ASSETS_DIR "/shaders/slug_text.frag", NT_BUILD_SHADER_FRAGMENT);
    nt_builder_rename(ctx, GAME_ENGINE_ASSETS_DIR "/shaders/slug_text.frag", "helm.frag");
    nt_builder_add_font(ctx,GAME_ENGINE_ASSETS_DIR "/fonts/DejaVuSansMono.ttf",&(nt_font_opts_t){
        .charset=NT_CHARSET_ASCII,
        .resource_name="game/font"});
    nt_tex_opts_t color = nt_tex_opts_defaults();
    color.process = nt_tex_process_data();
    color.format = NT_TEXTURE_FORMAT_R8;
    nt_builder_add_texture(ctx, "assets/sea/sky.png", &color);
    color.format = NT_TEXTURE_FORMAT_RGBA8;
    color.mips = NT_TEX_MIPS_RUNTIME;
    nt_builder_add_texture(ctx, "assets/sea/spectrum.png", &color);
#if GAME_SEA_COMPRESSION
    color.compress=nt_tex_compress_uastc_lowest();
    color.mips=NT_TEX_MIPS_BAKED;
#endif
    nt_builder_add_texture(ctx, "assets/sea/surfaces.png", &color);
    nt_builder_add_texture(ctx, "assets/sea/relief.png", &color);
    nt_builder_add_blob(ctx, s_foundation_marker, (uint32_t)sizeof s_foundation_marker,
        "foundation/marker");
    nt_build_result_t result = nt_builder_finish_pack(ctx);
    nt_builder_free_pack(ctx);
    if (result != NT_BUILD_OK) { return 1; }
    if (argc == 3) {
        nt_builder_write_record(argv[1]);
        return 0;
    }
    if (snprintf(path, sizeof path, "%s/music.ntpack", argv[1]) >= (int)sizeof path) { return 1; }
    ctx = nt_builder_start_pack(path);
    if (ctx == NULL) { return 1; }
    nt_builder_set_header_dir(ctx, argv[2]);
    for (int i = 3; i < argc; ++i) {
        if (!add_music(ctx, argv[i])) {
            (void)fprintf(stderr, "Failed to pack music: %s\n", argv[i]);
            nt_builder_free_pack(ctx);
            return 1;
        }
    }
    result = nt_builder_finish_pack(ctx);
    nt_builder_free_pack(ctx);
    if (result != NT_BUILD_OK) { return 1; }
    nt_builder_write_record(argv[1]);
    return 0;
}
