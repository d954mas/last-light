#include "features/weather_audio.h"
#include "features/audio/audio.h"
#include "game_music_pack.h"
#include "nt_pack_format.h"
#include <math.h>

static bool started;
static int last_step;
static bool collapsing;
static audio_clip_t clips[11];
static audio_voice_t voices[2];
static nt_resource_t blobs[11];


void weather_audio_update(const World *w, bool gesture, bool paused) {
    if (!started) { started = audio_init(); }
    if (!started) { return; }
    if (gesture) { audio_on_user_gesture(); }
    if (audio_status().paused != paused) { audio_set_paused(paused); }
    audio_update();
    if (game_music_pack_state() != NT_PACK_STATE_READY || paused) { return; }
    static const char *const ids[] = {"audio/music/gale", "audio/music/idle", "audio/music/thunder", "audio/music/call",
        "audio/music/collapse","audio/music/step","audio/music/step1","audio/music/step2",
        "audio/music/step3","audio/music/step4","audio/music/step5"};
    int foot=(int)(w->stride/3.141593F+.5F);
    int sample=5+(w->path<17?0:3)+(foot+foot/4)%3;
    if(w->finale==0) {collapsing=false;}
    for (int i=0; i<11; ++i) {
        if (!clips[i].value) {
            const nt_hash64_t id = nt_hash64_str(ids[i]);
            if (!blobs[i].id) { blobs[i] = nt_resource_request(id, NT_ASSET_BLOB); }
            if (nt_resource_is_ready(blobs[i])) { clips[i] = i==0 ? audio_clip_stream(id) : audio_clip_load(id); }
        }
        if (!clips[i].value || audio_clip_state(clips[i]) != AUDIO_CLIP_STATE_READY || !audio_status().unlocked) { continue; }
        if (i<2 && !voices[i].value) { voices[i] = audio_play(clips[i], AUDIO_BUS_SFX, i==0 ? .75F : .19F, true); }
        if(i==sample && foot!=last_step) {
            last_step=foot;
            if(w->ashore && w->finale==0) {
                audio_voice_t v=audio_play(clips[i],AUDIO_BUS_SFX,.26F*w->sway,false);
                if(v.value) {audio_voice_set_pitch(v,1+.037F*sinf((float)foot*2.13F));}
            }
        }
        if(i==4 && w->finale>=7 && !collapsing) {
            collapsing=true;
            (void)audio_play(clips[i],AUDIO_BUS_SFX,.74F,false);
        }
        if ((i==2 && w->director.thunder) || (i==3 && w->director.roar)) {
            audio_voice_t voice=audio_play(clips[i], AUDIO_BUS_SFX, i==2?.93F:.83F, false);
            float pitch=i==2 ? .86F+.23F*fabsf(sinf(w->director.bolt_at)) :
                (w->finale>0?.53F:(w->director.encounters%3U==2?1.46F:.79F));
            if(voice.value) {audio_voice_set_pitch(voice,pitch);}
        }
    }
    if (voices[1].value) {
        const float rpm = .55F*fabsf(w->speed)/9.6F + .45F*fabsf((float)w->gear)/4.0F;
        audio_voice_set_pitch(voices[1], .87F+rpm*.92F);
        audio_voice_set_gain(voices[1], w->ashore ? 0.0F : .19F+rpm*.37F);
    }
}

void weather_audio_shutdown(void) {
    if (started) { audio_shutdown(); }
    started=false;
}
