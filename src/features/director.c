#include "features/director.h"

#include <math.h>
#include <stddef.h>

static float smooth(float low, float high, float value) {
    float p = fminf(1.0F, fmaxf(0.0F, (value-low)/(high-low)));
    return p*p*(3.0F-2.0F*p);
}

static float roll(director_t *d) {
    d->seed ^= d->seed << 13;
    d->seed ^= d->seed >> 17;
    d->seed ^= d->seed << 5;
    return (float)(d->seed >> 8) * (1.0F/16777216.0F);
}

static void lightning(director_t *d, float yaw, float distance) {
    if (d->time >= d->next_bolt) {
        d->bolt_at = d->time;
        d->bolt_yaw = yaw + (roll(d) < .5F ? -1.0F : 1.0F)*(.12F+.24F*roll(d));
        d->thunder_at = d->time + .42F + 1.27F*roll(d);
        d->next_bolt = d->time + 3.6F + 3.4F*roll(d);
    }
    float elapsed = d->time-d->bolt_at;
    d->flash = (.96F*expf(-10.0F*elapsed) + .61F*expf(-20.0F*fabsf(elapsed-.19F)) + .28F*expf(-16.0F*fabsf(elapsed-.41F)))
             * (.36F+.64F*smooth(15.0F,65.0F,distance));
    d->thunder = d->thunder_at > 0.0F && d->time >= d->thunder_at;
    if (d->thunder) { d->thunder_at = 0.0F; }
}

static void start_crossing(director_t *d, float east, float north, float heading,
                           float yaw, float speed) {
    d->crossing = true;
    d->crossing_at = d->time;
    d->side = d->encounters % 2U == 0U ? 1.0F : -1.0F;
    d->duration = 6.3F + .8F*roll(d);
    d->beast_yaw = yaw + d->side*(.24F*roll(d)-.12F);
    // Anchor the encounter in world space once, even if the player looks away.
    float advance = fmaxf(0.0F, speed*cosf(heading-d->beast_yaw)) * d->duration*.56F;
    float reach = 15.0F + 10.0F*roll(d) + advance;
    d->center_x = east + reach*sinf(d->beast_yaw);
    d->center_z = north + reach*cosf(d->beast_yaw);
    d->clearance = reach;
    d->exposure = d->encounters == 0U ? 1.13F : .94F+.19F*roll(d);
    ++d->encounters;
    // Occasionally silhouette the crest against the sky. Keep the last thunder intact.
    if (d->encounters % 2U == 0U && d->time-d->bolt_at > 4.0F) {
        d->next_bolt = d->time + d->duration*.46F;
    }
}

static void crossing(director_t *d, float dt, float east, float north, float heading,
                     float yaw, float speed, float distance, bool on_land) {
    d->roar = false;
    d->beast_y = -6.0F;
    d->beast_strength = 0.0F;
    d->impact = 0.0F;
    if (on_land) { d->crossing = false; return; }
    if (!d->crossing && d->time >= d->next_crossing && distance > 78.0F) {
        start_crossing(d,east,north,heading,yaw,speed);
    }
    if (!d->crossing) { return; }
    float age = d->time - d->crossing_at;
    float p = age / d->duration;
    float along = d->encounters%3U==0 ? 0 : d->side * (p-.5F)*58.0F;
    float c = cosf(d->beast_yaw), s = sinf(d->beast_yaw);
    d->beast_x = d->center_x + along*c;
    d->beast_z = d->center_z - along*s;
    // Clearance is measured to the whole spine, not just its midpoint.
    float dx = d->beast_x-east, dz = d->beast_z-north;
    float axial = fmaxf(0.0F,fabsf(dx*c-dz*s)-14.0F);
    d->clearance = hypotf(axial,dx*s+dz*c);
    float safe = smooth(7.0F,14.0F,d->clearance)*smooth(24.0F,47.0F,distance);
    float wake = smooth(0.0F,.23F,p)*(1.0F-smooth(.72F,1.0F,p));
    d->beast_strength = safe*wake;
    float lift = smooth(.12F,.41F,p)*(1.0F-smooth(.54F,.86F,p));
    d->beast_y += 6.0F*safe*lift*d->exposure;
    if(d->encounters%3U==2) {
        float arc=fmaxf(0,1-10*(p-.48F)*(p-.48F));
        d->beast_y=-7+safe*arc*13;
    } else if(d->encounters%3U==0) {
        d->beast_y=-13+13.8F*safe*lift;
    }
    float call = d->duration*.22F;
    d->roar = age >= call && age-dt < call && safe > .4F;
    d->impact = safe*expf(-5.5F*fabsf(age-.78F*d->duration))*(1.0F-smooth(.85F,1.0F,p));
    if (p >= 1.0F) {
        d->crossing = false;
        d->next_crossing = d->time + 3.4F + 1.6F*roll(d) + (fabsf(speed)<.4F ? 8.0F : 0.0F);
    }
}

static void guide(director_t *d, float dt, float east, float north, float heading, float speed,
                  float distance, bool helm, bool ashore, bool arrived) {
    float bearing = atan2f(-east,370.0F-north)-heading;
    if (helm != d->was_helm || ashore != d->was_ashore) {
        d->idle=0.0F;
        d->off_course=0.0F;
        d->hint=NULL;
        d->next_hint=d->time+2.5F;
        d->was_helm=helm;
        d->was_ashore=ashore;
    }
    d->idle = fabsf(speed)<.35F ? d->idle+dt : 0.0F;
    d->off_course = helm && fabsf(speed)>.35F && cosf(bearing)<.80F ? d->off_course+dt : 0.0F;
    if (arrived || ashore || d->time >= d->hint_end) { d->hint=NULL; }
    if (arrived || ashore || d->time < d->next_hint) { return; }
    const char *hint=NULL;
    if (helm && distance<24.0F && fabsf(speed)>1.1F) { hint="Slow down near the pier"; }
    else if (d->off_course>2.2F && distance>10.0F) {
        hint = sinf(bearing)>0.0F ? "Lighthouse to your right" : "Lighthouse to your left";
    } else if (d->idle>3.0F && distance>10.0F) {
        hint = helm ? "Throttle up" : "Take the helm";
    } else if (d->roar && fabsf(speed)>.35F) {
        hint = d->encounters%3U==0 ? "The water churns ahead" : (d->side>0.0F ? "Movement on your left" : "Movement on your right");
    }
    if (hint) {
        d->hint=hint;
        d->hint_end=d->time+2.6F;
        d->next_hint=d->time+10.0F;
    }
}

void director_update(director_t *d, float dt, float east, float north, float heading,
                     float yaw, float speed, float distance, bool helm, bool ashore, bool arrived) {
    if (!d->seed) {
        d->seed=0xade1736bU;
        d->bolt_at=-10.0F;
        d->next_bolt=1.7F;
        d->next_crossing=3.1F;
        d->next_hint=3.0F;
    }
    float step=fminf(.25F,fmaxf(0.0F,dt));
    d->time+=step;
    lightning(d,yaw,ashore ? 100 : distance);
    crossing(d,step,east,north,heading,yaw,speed,distance,ashore || arrived);
    guide(d,step,east,north,heading,speed,distance,helm,ashore,arrived);
}
