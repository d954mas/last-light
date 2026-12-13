#include "render/voyage.h"
#include "render/tendril.h"
#include "features/navigation.h"
#include "features/shader_programs/shader_programs.h"
#include "renderers/nt_mesh_renderer.h"
#include "renderers/nt_text_renderer.h"
#include "window/nt_window.h"
#include "time/nt_time.h"
#include "nt_pack_format.h"
#include <math.h>
#include <stdio.h>

static nt_resource_t meshes[13][6];
static const int parts[]={3,1,1,1,1,3,6,1,1,1,1,1,1};
static nt_material_t solid, ink;
static nt_resource_t surfaces, relief;
static nt_font_t font;
static nt_instance_layout_t layout;

static nt_resource_t shader(const char *id) {
    return nt_resource_request(nt_hash64_str(id), NT_ASSET_SHADER_CODE);
}

void voyage_load(void) {
    const char *ids[]={"hull","wheel","lever","needle","sailor","leviathan","island","island_far","kraken","manta","legs","walker","tendril"};
    for(int i=0;i<13;++i) {
        char path[80];
        for(int j=0;j<parts[i];++j) {
            (void)snprintf(path,sizeof path,"assets/models/%s.glb.%d",ids[i],j);
            meshes[i][j]=nt_resource_request(nt_hash64_str(path),NT_ASSET_MESH);
        }
    }
    layout=nt_gfx_make_instance_layout(&nt_mesh_instance_layout);
    surfaces=nt_resource_request(nt_hash64_str("assets/sea/surfaces.png"),NT_ASSET_TEXTURE);
    relief=nt_resource_request(nt_hash64_str("assets/sea/relief.png"),NT_ASSET_TEXTURE);
    solid=shader_program_material(shader("assets/shaders/voyage.vert"),shader("assets/shaders/voyage.frag"),
        &(nt_material_create_desc_t){.depth_test=true,.depth_write=true,.label="Ship",
        .texture_count=4,.textures={{.name="u_maps",.resource=surfaces},
        {.name="u_bump",.resource=relief},
        {.name="u_sky",.resource=nt_resource_request(nt_hash64_str("assets/sea/sky.png"),NT_ASSET_TEXTURE)},
        {.name="u_noise",.resource=nt_resource_request(nt_hash64_str("assets/sea/spectrum.png"),NT_ASSET_TEXTURE)}}});
    ink=shader_program_material(shader("helm.vert"),shader("helm.frag"),
        &(nt_material_create_desc_t){.blend=nt_blend_alpha_premultiplied(),.label="Navigation"});
    font=nt_font_create(&(nt_font_create_desc_t){.max_glyphs=256,.measure_cache_size=128});
    uint32_t size=0;
    const uint8_t *bytes=nt_resource_entry_bytes(nt_hash32_str("game"),nt_hash64_str("game/font"),&size);
    nt_font_fill(font,bytes,size);
}

bool voyage_ready(void) {
    nt_font_step();
    if(!nt_resource_get(surfaces) || !nt_resource_get(relief)) {return false;}
    for(int i=0;i<13;++i){ for(int j=0;j<parts[i];++j) {if(!nt_resource_get(meshes[i][j])) {return false;}} }
    return shader_program_ready(solid) && shader_program_ready(ink);
}

void voyage_models(const World *w, bool onboard) {

    uint32_t offset=0;
    nt_mesh_instance_t *instance=nt_gfx_frame_alloc(NT_GFX_FRAME_VERTEX,sizeof *instance,4,&offset);
    *instance=(nt_mesh_instance_t){.world_rows={{1,0,0,0},{0,1,0,0},{0,0,1,0}},.color=0xffffffffU};
    const float lever=w->gear<0?.52F:-.2175F*(float)w->gear;
    VoyageDraw pose={0};
    static const int foreground[]={4,1,2,3,0};
    for(int slot=onboard || (w->ashore && w->finale<10)?0:5; slot<(onboard?5:7); ++slot){
        int i=onboard?foreground[slot]:slot;
        if(onboard && w->ashore && i<3) {continue;}
        if(i==5 && w->director.beast_strength<=0 && (w->finale<2 || w->finale>14)) {continue;}
        int model=i;
        if(!onboard && i==4) {continue;}
        float *draw=pose.object;
        draw[0]=(float)i;draw[1]=lever;draw[2]=w->stride;draw[3]=w->sway;
        if(onboard && w->ashore && i==4) {model=11;draw[1]=11;}
        if(i==6 && !w->ashore && hypotf(w->east,405.0F-w->north)>125.0F) {model=7;}
        if(i==5) {
            unsigned species=w->director.encounters%3U;
            model=w->finale>0 ? 12 : (species==0 ? 8 : (species==2 ? 9 : 5));
            draw[1]=(float)model;
            draw[3]=w->director.side;
        }
        if(onboard && w->ashore && i==3) {
            if(w->pitch>-.42F) {continue;}
            model=10;
            draw[0]=4;
            draw[1]=10;
        }
        int copies=i==5 && w->finale>0 ? 7 : 1;
        for(int k=0;k<copies;++k) {
            if(copies>1) {coil(&pose,k,w->finale);}
            nt_gfx_bind_uniform_block(NT_GFX_SLOT_DRAW,&pose,sizeof pose);
            for(int j=0;j<parts[model];++j){
                nt_mesh_renderer_draw((nt_mesh_t){.id=nt_resource_get(meshes[model][j])},solid,layout,nt_gfx_frame_buffer(NT_GFX_FRAME_VERTEX),offset,1);
            }
        }
    }
}

static void label(float x,float y,float size,const char *str,uint32_t color) {
    nt_font_metrics_t m=nt_font_get_metrics(font);
    float model[16]={[0]=1,[5]=1,[10]=1,[15]=1,[12]=x-.5F*nt_font_measure(font,str,size,0).width,
        [13]=y-.5F*(float)(m.ascent+m.descent)*size/(float)m.units_per_em};
    nt_text_renderer_draw(&(nt_text_style_t){.font=font,.size=size,.color=color,
        .shadow_dx=.06F,.shadow_dy=-.09F,.shadow_color=0xf0100904U},model,str);
}

static void show_fps(float height, float scale) {
    static double start, previous;
    static unsigned frames;
    static char text[16];
    double now = nt_time_now();
    // Exclude initial loading and gaps from suspended browser tabs.
    if (previous == 0 || now - previous > 1.0) {
        start = now;
        frames = 0;
        text[0] = '\0';
    } else {
        ++frames;
        if (now - start >= 0.5) {
            (void)snprintf(text, sizeof text, "%.0f FPS", (double)frames / (now - start));
            start = now;
            frames = 0;
        }
    }
    previous = now;
    if (text[0]) { label(42*scale, height-19*scale, 13*scale, text, 0xe8f1f6f8U); }
}

void voyage_hud(const World *w) {
    float width=(float)g_nt_window.fb_width, height=(float)g_nt_window.fb_height;
    float s=voyage_ui_scale(width,height,g_nt_window.dpr);
    nt_frame_uniforms_t u={0};
    u.view_proj[0]=2/width; u.view_proj[5]=2/height;
    u.view_proj[10]=u.view_proj[15]=1;
    u.view_proj[12]=u.view_proj[13]=-1;
    nt_gfx_bind_uniform_block(NT_GFX_SLOT_GLOBALS,&u,sizeof u);
    nt_text_renderer_set_material(ink);
    show_fps(height,s);
    const uint32_t warm=0xff91d6ffU, white=0xfff1f6f8U;
    char str[128];
    if(w->finale>0) {
        if(w->finale>=15) {
            label(width*.5F,height*.54F,26*s,"THE LAST SIGNAL",warm);
            label(width*.5F,68*s,17*s,w->touch?"[ RESTART ]":"[ E ]  RESTART",white);
        }
        return;
    }
    if(w->ashore) {
        if(w->arrived) {
            label(width*.5F,68*s,18*s,w->touch?"[ SEND SIGNAL ]":"[ E ]  SEND SIGNAL",warm);
        } else {
            label(width*.5F,height-36*s,17*s,w->path<29?"Walk to the tower":w->path<=31?"Turn right":"Climb to the light",warm);
            label(width*.5F,39*s,14*s,w->touch?"Left: move    Right: look":"WASD  Move    Mouse or arrows  Look",white);
        }
        return;
    }
    (void)snprintf(str,sizeof str,"Pier  %.0f m", (double)w->distance);
    label(width*.5F,height-30*s,16*s,w->moored?"Moored at the pier":"Reach the lighthouse",white);
    label(width*.5F,height-55*s,17*s,str,warm);
    if(w->moored) {label(width*.5F,86*s,18*s,w->touch?"[ GO ASHORE ]":"[ E ]  GO ASHORE",warm);}
    else if(w->director.hint) {label(width*.5F,height-86*s,14*s,w->director.hint,white);}
    const char *gear[]={"REVERSE","NEUTRAL","AHEAD  1/4","AHEAD  2/4","AHEAD  3/4","FULL"};
    (void)snprintf(str,sizeof str,"%.1f kn", (double)fabsf(w->speed)*1.94384);
    label(72*s,56*s,20*s,str,white);
    label(72*s,31*s,14*s,gear[w->gear+1],warm);
    label(width-51*s,146*s,19*s,"[ + ]",warm);
    label(width-51*s,93*s,14*s,"STOP",white);
    label(width-51*s,39*s,19*s,"[ - ]",warm);
    if(!w->moored && w->elapsed_seconds<9 && width>680*s) {
        label(width*.5F,25*s,13*s,"W / S  Throttle    A / D  Steer    Space  Neutral",white);
    } else if(w->touch && !w->moored) {label(72*s,92*s,14*s,"< STEER >",white);}
}

void voyage_close(void){
    nt_text_renderer_shutdown();
    if(font.id) {nt_font_destroy(font);}
    if(solid.id) {nt_material_destroy(solid);}
    if(ink.id) {nt_material_destroy(ink);}
}
