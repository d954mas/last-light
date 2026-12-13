#include "render/storm.h"
#include "render/voyage.h"
#include "features/navigation.h"
#include "features/shader_programs/shader_programs.h"
#include "window/nt_window.h"
#include "nt_pack_format.h"
#include "postfx/nt_postfx_blur.h"
#include <math.h>
#include <stdlib.h>

enum { COLS = 256, ROWS = 192, COUNT = COLS * ROWS * 6 };
static nt_material_t layers[5];
static nt_pipeline_t pipelines[5];
static nt_resource_t maps[2];
static nt_vertex_input_t screen, grid;
static nt_buffer_t indices;

enum { SCENE, BRIGHT, TEMP, HALO, TARGET_COUNT };
static nt_texture_t colors[TARGET_COUNT], depth;
static nt_render_target_t targets[TARGET_COUNT];
static int width, height;

static void drop_targets(void) {
    for(int i=0;i<TARGET_COUNT;++i) {
        if(targets[i].id) {nt_gfx_destroy_render_target(targets[i]);}
        if(colors[i].id) {nt_gfx_destroy_texture(colors[i]);}
        targets[i]=NT_RENDER_TARGET_INVALID;
        colors[i]=(nt_texture_t){0};
    }
    if(depth.id) {nt_gfx_destroy_texture(depth);}
    depth=(nt_texture_t){0};
}

static bool prepare_targets(void) {
    int w=(int)g_nt_window.fb_width,h=(int)g_nt_window.fb_height;
    if(w<4 || h<4) {return false;}
    if(width==w && height==h && targets[HALO].id) {return true;}
    drop_targets();
    width=w; height=h;
    depth=nt_gfx_make_texture(&(nt_texture_desc_t){.width=(uint16_t)w,.height=(uint16_t)h,
        .format=NT_TEXTURE_FORMAT_DEPTH24,.label="Sea depth"});
    if(!depth.id) {return false;}
    for(int i=0;i<TARGET_COUNT;++i) {
        int divisor=i==SCENE?1:4;
        colors[i]=nt_gfx_make_texture(&(nt_texture_desc_t){.width=(uint16_t)(w/divisor),.height=(uint16_t)(h/divisor),
            .format=NT_TEXTURE_FORMAT_RGBA8,.min_filter=NT_FILTER_LINEAR,.mag_filter=NT_FILTER_LINEAR,.label="Storm optics"});
        if(!colors[i].id) {return false;}
        targets[i]=nt_gfx_make_render_target(&(nt_render_target_desc_t){.color=colors[i],
            .depth=i==SCENE?depth:(nt_texture_t){0},.label="Storm optics"});
        if(!targets[i].id) {return false;}
    }
    return true;
}

static nt_resource_t stage(const char *path) {
    return nt_resource_request(nt_hash64_str(path), NT_ASSET_SHADER_CODE);
}

static void load_scene(void) {
    const char *paths[] = {"assets/sea/sky.png", "assets/sea/spectrum.png"};
    for (int i = 0; i < 2; ++i) { maps[i] = nt_resource_request(nt_hash64_str(paths[i]), NT_ASSET_TEXTURE); }
    voyage_load();
    nt_resource_t triangle = stage("assets/shaders/screen.vert");
    layers[0] = shader_program_material(triangle, stage("assets/shaders/horizon.frag"), &(nt_material_create_desc_t){
        .label = "Squall", .texture_count = 1, .textures = {{.name="u_cloud", .resource=maps[0]}}});
    layers[1] = shader_program_material(stage("assets/shaders/swell.vert"), stage("assets/shaders/water.frag"), &(nt_material_create_desc_t){
        .label = "Swell", .texture_count = 2, .textures = {{.name="u_cloud", .resource=maps[0]}, {.name="u_sea", .resource=maps[1]}}});
    layers[2] = shader_program_material(stage("assets/shaders/swell.vert"), stage("assets/shaders/spray.frag"), &(nt_material_create_desc_t){
        .label = "Spindrift", .texture_count = 1, .textures = {{.name="u_sea", .resource=maps[1]}}});
    layers[3] = shader_program_material(triangle,stage("assets/shaders/deck.frag"),&(nt_material_create_desc_t){.label="Lens"});
    layers[4] = shader_program_material(triangle,stage("assets/shaders/bright.frag"),&(nt_material_create_desc_t){.label="Highlights"});
    nt_postfx_blur_init();
}

static void create_grid(void) {
    uint16_t *data = malloc(COUNT * sizeof(*data));
    if (!data) { return; }
    int n = 0;
    for (int j = 0; j < ROWS; ++j) {
        for (int i = 0; i < COLS; ++i) {
            int a = j * (COLS+1) + i;
            int b = a + COLS+1;
            data[n++] = (uint16_t)a; data[n++] = (uint16_t)b; data[n++] = (uint16_t)(a+1);
            data[n++] = (uint16_t)b; data[n++] = (uint16_t)(b+1); data[n++] = (uint16_t)(a+1);
        }
    }
    indices = nt_gfx_make_buffer(&(nt_buffer_desc_t){.type=NT_BUFFER_INDEX, .usage=NT_USAGE_IMMUTABLE,
        .index_type=NT_INDEX_UINT16, .data=data, .size=COUNT*sizeof(*data), .label="Swell lattice"});
    free(data);
    grid = nt_gfx_make_vertex_input(&(nt_vertex_input_desc_t){.index_buffer=indices, .label="Sea"});
    screen = nt_gfx_make_vertex_input(&(nt_vertex_input_desc_t){.label="Horizon"});
}

static void drop_grid(void) {
    if (grid.id) { nt_gfx_destroy_vertex_input(grid); }
    if (screen.id) { nt_gfx_destroy_vertex_input(screen); }
    if (indices.id) { nt_gfx_destroy_buffer(indices); }
    grid = screen = NT_VERTEX_INPUT_INVALID;
    indices = (nt_buffer_t){0};
    for (int i=0; i<5; ++i) { pipelines[i]=(nt_pipeline_t){0}; }
}

bool storm_prepare(void) {
    if (g_nt_gfx.context_restored) {
        drop_grid();
        drop_targets();
        if(layers[0].id) {nt_postfx_blur_restore_gpu();}
        nt_resource_invalidate(NT_ASSET_MESH);
        nt_resource_invalidate(NT_ASSET_TEXTURE);
        nt_resource_invalidate(NT_ASSET_SHADER_CODE);
        shader_programs_restore_gpu();
        return false;
    }
    if (!layers[0].id) { load_scene(); }
    shader_programs_update();
    if (!voyage_ready()) {return false;}
    for (int i=0; i<2; ++i) { if (!nt_resource_get(maps[i])) { return false; } }
    for (int i=0; i<5; ++i) {
        if (!shader_program_ready(layers[i])) { return false; }
        if (!pipelines[i].id) {
            pipelines[i] = nt_gfx_make_pipeline(&(nt_pipeline_desc_t){
                .program=nt_material_get_info(layers[i])->program, .depth_test=i==1 || i==2, .depth_write=i==1,
                .depth_func=NT_DEPTH_LESS, .blend={.enabled=i==2, .src_rgb=NT_BLEND_ONE,
                .dst_rgb=NT_BLEND_ONE_MINUS_SRC_ALPHA, .src_alpha=NT_BLEND_ONE, .dst_alpha=NT_BLEND_ONE_MINUS_SRC_ALPHA}});
        }
    }
    if (!grid.id) { create_grid(); }
    if (!grid.id || !prepare_targets()) { return false; }
    return true;
}

void storm_draw(const World *w) {
    float t=w->elapsed_seconds;
    float east, north, altitude, yaw;
    voyage_camera(w,&east,&altitude,&north,&yaw);
    float x=-east,z=405-north;
    float dist=hypotf(x,z);
    float angle=atan2f(x,z)-yaw;
    float a=.131F*east+.236F*north+1.63F*t;
    float b=-.356F*east+.224F*north+2.03F*t+1.2F;
    float c=.59F*east+.36F*north+2.61F*t+4.1F;
    const director_t *d=&w->director;
    float sea=fminf(1.0F,fmaxf(.04F,(dist-39)/59));
    float motion=w->ashore?0:sea;
    altitude+=motion*(1.04F*sinf(a)+.54F*sinf(b)+.26F*sinf(c)+.42F*d->impact);
    float pitch=w->pitch+motion*(.028F*cosf(a)+.017F*cosf(b)+.055F*d->impact);
    float end=w->finale;
    float pull=fminf(1,end/1.5F);
    float sink=fminf(1,fmaxf(0,(end-7.4F)/6.0F));
    float drop=sink*sink*(3-2*sink)*48;
    float target=atan2f(fmaxf(0,17-drop*.65F)-altitude,dist);
    pitch+=(target-pitch)*pull*pull*(3-2*pull);
    float spin=t*.89F-.84F;
    float signal=end>0 ? expf(-end*1.7F) : 0;
    float roll=motion*(.043F*sinf(b)+.025F*cosf(c)+.135F*w->turn_rate+.12F*d->impact);
    float block[36]={t,(float)g_nt_window.fb_width/(float)g_nt_window.fb_height,pitch,roll,
        east,north,yaw,altitude,sinf(angle),cosf(angle),dist,cosf(spin),
        w->look,w->pitch,motion*(.045F*cosf(a)+.018F*sinf(c)),motion*.06F*cosf(b),
        d->flash,a,b,c,d->beast_x,d->beast_y,d->beast_z,d->beast_yaw,
        w->heading,w->speed,d->beast_strength,w->rudder,d->bolt_yaw,sea,w->ashore?1.0F:0.0F,sinf(spin),
        end,drop,signal,sinf(t*1.7F)*.5F+.5F};
    nt_gfx_end_pass();
    nt_gfx_begin_pass(&(nt_pass_desc_t){.target=targets[SCENE],.clear_depth=1});
    nt_gfx_set_viewport(0,0,width,height);
    nt_gfx_bind_uniform_block(NT_GFX_SLOT_GLOBALS, block, sizeof(block));
    static const char *const names[] = {"Atmosphere", "Ocean", "Spindrift"};
    for (int i=0; i<4; ++i) {
        if(i==1) { voyage_models(w,false); }
        if(i==3 && end==0) {
            nt_gfx_end_pass();
            nt_gfx_begin_pass(&(nt_pass_desc_t){.target=targets[SCENE],.load_color=true,.clear_depth=1.0F});
            nt_gfx_bind_uniform_block(NT_GFX_SLOT_GLOBALS,block,sizeof block);
            voyage_models(w,true);
        }
        if(i==3) {
            nt_gfx_end_pass();
            nt_gfx_begin_pass(&(nt_pass_desc_t){.target=targets[BRIGHT]});
            nt_gfx_set_viewport(0,0,width/4,height/4);
            nt_gfx_bind_pipeline(pipelines[4]);
            nt_gfx_bind_vertex_input(screen);
            nt_gfx_apply_texture_bindings(&(nt_gfx_texture_binding_t){.name=nt_hash32_str("u_frame"),.texture=colors[SCENE]},1);
            nt_gfx_draw(0,3);
            nt_gfx_end_pass();
            bool blurred=nt_postfx_blur_gaussian(&(nt_postfx_blur_pass_t){.source=colors[BRIGHT],.temp=targets[TEMP],.dest=targets[HALO],.radius=8});
            nt_gfx_begin_pass(&(nt_pass_desc_t){.clear_depth=1});
            nt_gfx_set_viewport(0,0,width,height);
            nt_gfx_bind_uniform_block(NT_GFX_SLOT_GLOBALS,block,sizeof block);
            nt_gfx_bind_pipeline(pipelines[3]);
            nt_gfx_bind_vertex_input(screen);
            nt_gfx_apply_texture_bindings((nt_gfx_texture_binding_t[]){
                {.name=nt_hash32_str("u_frame"),.texture=colors[SCENE]},
                {.name=nt_hash32_str("u_halo"),.texture=colors[blurred?HALO:BRIGHT]},
                {.name=nt_hash32_str("u_sea"),.texture={.id=nt_resource_get(maps[1])}}},3);
            nt_gfx_draw(0,3);
            break;
        }
        nt_gfx_begin_segment(names[i]);
        nt_gfx_bind_pipeline(pipelines[i]);
        nt_gfx_bind_vertex_input(i==1 ? grid : screen);
        if (i==1 || i==2) {
            const float mode[4] = {i==2 ? 1.0F : 0.0F, 0, 0, 0};
            nt_gfx_bind_uniform_block(NT_GFX_SLOT_DRAW, mode, sizeof mode);
        }
        nt_material_apply(layers[i], NULL, 0);
        if (i==1) { nt_gfx_draw_indexed(0, COUNT, (COLS+1)*(ROWS+1)); }
        else { nt_gfx_draw(0, i==2 ? 96*96*6 : 3); }
        nt_gfx_end_segment();
    }
    voyage_hud(w);
}

void storm_shutdown(void) {
    drop_grid();
    drop_targets();
    if(layers[0].id) {nt_postfx_blur_shutdown();}
    for (int i=0; i<5; ++i) { if (layers[i].id) { nt_material_destroy(layers[i]); } }
    voyage_close();
    shader_programs_shutdown();
}
