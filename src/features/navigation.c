#include "features/navigation.h"
#include <math.h>

static float clamp(float x, float lo, float hi) { return fmaxf(lo, fminf(hi,x)); }
static float damp(float x, float goal, float rate, float dt) {
    return x+(goal-x)*(1.0F-expf(-dt*rate));
}

void voyage_start(World *w) {
    *w=(World){.distance=370.0F, .pitch=-.215F};
}

float voyage_ui_scale(float width, float height, float dpr) {
    return fminf(fminf(width/360.0F,height/310.0F), fmaxf(dpr,height/820.0F));
}

enum { FREE, MOVE, LOOK, TAP };

static void throttle(World *w, int step) {
    w->gear=(int)clamp((float)(w->gear+step),-1,4);
}

static float ease(float x) {
    x=clamp(x,0,1);
    return x*x*(3-2*x);
}

static void walk(World *w, float forward, float right, float dt) {
    const float step=dt*3.35F/fmaxf(1,hypotf(forward,right));
    const float dx=step*(forward*sinf(w->look)+right*cosf(w->look));
    const float dz=step*(forward*cosf(w->look)-right*sinf(w->look));
    float before=w->path, side=w->side;
    if (before<=31) {
        w->path=clamp(before+dz,1.15F,31);
        w->side=clamp(side+dx,-.97F,.97F);
        if(w->path>30.43F && w->side>.08F) {
            float r=35-w->path;
            w->path=31+4*atan2f(w->side,r);
            w->side=clamp(4-hypotf(w->side,r),-.57F,.48F);
        }
    } else {
        // Keep the winding number while projecting a world-space step onto the stair annulus.
        float a=(before-31)*.25F;
        float radial=4-side+dx*sinf(a)-dz*cosf(a);
        float tangent=dx*cosf(a)+dz*sinf(a);
        w->path=fminf(122.9F,before+4*atan2f(tangent,radial));
        w->side=clamp(4-hypotf(radial,tangent),-.57F,.48F);
        if(w->path<=31) {
            w->path=31+fminf(0,w->side);
            w->side=0;
        }
    }
    float moved=hypotf(w->path-before,w->side-side);
    w->stride+=fminf(step,moved)*3.36F;
    w->sway=damp(w->sway,clamp(moved/fmaxf(step,.001F),0,1),10,dt);
    float riser=clamp(w->path-31,0,75.39822F)*1.9098593F;
    w->foot_lift=damp(w->foot_lift,(floorf(riser)-riser)*.135F,18,dt);
    w->arrived=w->path>=106.4F;
}

void voyage_camera(const World *w, float *x, float *y, float *z, float *yaw) {
    *x=w->east; *z=w->north; *y=2.06F; *yaw=w->heading+w->look;
    if (!w->ashore) { return; }
    float a=fmaxf(0,w->path-31.0F)*.25F;
    float radius=4.0F-w->side;
    *x=w->path<=31?w->side:radius*sinf(a);
    *z=w->path<=31?370.0F+w->path:405.0F-radius*cosf(a);
    *y=2.68F+5.0F*clamp((w->path-17.0F)/14.0F,0,1)
       +24.0F*clamp(a/18.84956F,0,1)+w->foot_lift+.032F*w->sway*sinf(2*w->stride);
    *yaw=w->look;
    if(w->finale>0) {
        float back=ease((w->finale-.35F)/5.6F);
        float orbit=a+.74F*ease(w->finale/12);
        float turn=atan2f(sinf(-a-w->look),cosf(-a-w->look));
        *yaw=w->look+turn*ease(w->finale/1.4F)-(orbit-a);
        radius+=back*77+19*ease(w->finale/13);
        *x=radius*sinf(orbit);
        *z=405-radius*cosf(orbit);
        *y+=back*1.7F-21*ease((w->finale-5)/9);
    }
}

void voyage_tick(World *w, const game_input_frame_t *keys, float dt, float width, float height, float dpr) {
    if (width<=0 || height<=0) { return; }
    dt=clamp(dt,0,.08F);
    const float scale=voyage_ui_scale(width,height,dpr);
    float turn=(float)keys->move_right-(float)keys->move_left;
    float forward=(float)keys->move_up-(float)keys->move_down;
    bool use=keys->interact;
    for (int i=0;i<GAME_INPUT_POINTER_CAPACITY;++i) {
        const game_pointer_input_t *p=&keys->pointers[i];
        Contact *c=&w->contacts[i];
        if (p->left_pressed || p->right_pressed) {
            w->touch=p->kind!=0;
            c->x=p->x; c->y=p->y;
            c->role=LOOK;
            float bottom=(height+p->y)/scale;
            if ((w->arrived || (w->moored && !w->ashore)) && bottom<135 && fabsf(p->x-width*.5F)<118*scale) {
                use=true; c->role=TAP;
            } else if (!w->ashore && p->x>width-95*scale && bottom<181) {
                if (bottom>117) { throttle(w,1); }
                else if (bottom<64) { throttle(w,-1); }
                else { w->gear=0; }
                c->role=TAP;
            } else if (w->touch && p->x<width*.45F) { c->role=MOVE; }
        }
        if (!p->active || (!p->left_down && !p->right_down)) { c->role=FREE; continue; }
        if (c->role==MOVE) {
            turn+=clamp((p->x-c->x)/(42*scale),-1,1);
            if (w->ashore) { forward+=clamp((p->y-c->y)/(45*scale),-1,1); }
        } else if (w->finale==0 && c->role==LOOK && !p->left_pressed && !p->right_pressed) {
            w->look+=p->dx*3.4F/fminf(width,height);
            w->pitch=clamp(w->pitch+p->dy*2.1F/fminf(width,height),w->ashore?-1.54F:-1.14F,1.18F);
        }
    }
    turn=clamp(turn,-1,1);
    if (w->ashore) {
        if (use && w->finale>=15) { voyage_start(w); return; }
        if (w->finale>0 || (use && w->arrived)) {
            w->finale+=dt;
        } else {
            w->look+=dt*1.28F*((float)keys->pan_right-(float)keys->pan_left);
            walk(w,clamp(forward,-1,1),turn,dt);
        }
    } else {
        if (keys->faster || keys->slower) {
            throttle(w,(int)keys->faster-(int)keys->slower);
            w->repeat=.21F;
        } else if (forward!=0 && (w->repeat-=dt)<=0) {
            throttle(w,(int)forward);
            w->repeat=.135F;
        }
        if (keys->neutral) { w->gear=0; }
        const float speeds[]={-3.1F,0,2.65F,4.9F,7.15F,9.6F};
        float target=speeds[w->gear+1];
        w->speed=damp(w->speed,target,target==0?.53F:(target*w->speed<0?2.35F:1.85F),dt);
        w->rudder=damp(w->rudder,turn,5.2F,dt);
        float yaw_rate=w->rudder*w->speed/(1.9F+1.15F*fabsf(w->speed));
        w->turn_rate=damp(w->turn_rate,yaw_rate,2.4F,dt);
        w->heading+=w->turn_rate*dt;
        w->course=damp(w->course,w->heading,2.7F,dt);
        w->east+=sinf(w->course)*w->speed*dt;
        w->north+=cosf(w->course)*w->speed*dt;
        // The approach channel opens on the south side of the breakwater.
        float range=hypotf(w->east,w->north-405);
        if(range<35) {
            w->east*=35/fmaxf(range,.01F);
            w->north=405+(w->north-405)*35/fmaxf(range,.01F);
            if(fabsf(w->east)<9 && w->north<380) { w->gear=0; w->speed=0; }
        }
        w->distance=hypotf(w->east,370-w->north);
        w->moored=w->distance<10 && fabsf(w->speed)<.85F;
        if (w->moored && use) {
            w->ashore=true; w->path=1.15F; w->gear=0; w->speed=0; w->look=0; w->pitch=-.10F;
        }
    }
    float x,y,z,yaw;
    voyage_camera(w,&x,&y,&z,&yaw);
    director_update(&w->director,dt,x,z,w->heading,yaw,w->speed,w->distance,true,w->ashore,w->arrived);
    if(w->finale>0) {
        director_t *d=&w->director;
        float t=w->finale;
        if(t<=dt || (t>=5.4F && t-dt<5.4F) || (t>=10 && t-dt<10)) {
            d->next_bolt=d->time;
            d->roar=t>1;
        }
    }
}
