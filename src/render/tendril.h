#pragma once
#include <math.h>

enum { LINKS=48 };

typedef struct {
    float object[4];
    float bones[LINKS+1][3][4];
} VoyageDraw;

typedef struct {float x,y,z;} SpinePoint;

static SpinePoint between(SpinePoint a,SpinePoint b,float f){
    return (SpinePoint){a.x+(b.x-a.x)*f,a.y+(b.y-a.y)*f,a.z+(b.z-a.z)*f};
}

static SpinePoint cross3(SpinePoint a,SpinePoint b){
    return (SpinePoint){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};
}

static float norm3(SpinePoint v){
    return sqrtf(v.x*v.x+v.y*v.y+v.z*v.z);
}

static SpinePoint unit3(SpinePoint v){
    float f=1/fmaxf(norm3(v),.00001F);
    return (SpinePoint){v.x*f,v.y*f,v.z*f};
}

static float envelope(float x){
    x=fminf(1,fmaxf(0,x));
    return x*x*(3-2*x);
}

static SpinePoint arm_path(float u,float time,float phase,float grip){
    float wave=phase+time*1.35F-5*u;
    float bend=fmaxf(0,u-.65F);
    float free_r=24+5*sinf(phase+u*6+time*.84F)+5*sinf(12*bend);
    float free_a=phase+.29F*sinf(wave)*u+.36F*u;
    float free_y=-6+(43+6*cosf(phase))*fminf(u,.65F)+5*sinf(11*bend);
    SpinePoint reach={free_r*sinf(free_a),free_y,free_r*cosf(free_a)};
    float contact=envelope((u-.035F)/.49F);
    float winding=fmaxf(0,u-.35F);
    float r=25-19.55F*contact+.64F*sinf(phase+7*u)*(1-contact);
    float arc=phase+(.28F+.34F*sinf(phase))*u+9.4F*winding*envelope(winding/.25F);
    float lift=6.6F*sinf(phase*2+.75F);
    float y=-5+u*32+lift*contact+1.4F*sinf(phase+u*8);
    SpinePoint hold={r*sinf(arc),y,r*cosf(arc)};
    return between(reach,hold,grip);
}

// Resample the guide at fixed link lengths. Transport the cross-section without rolling the suckers.
static void coil(VoyageDraw *draw,int arm,float time){
    const float phase=(float)arm*.8975979F;
    float delay=.77F*(1+sinf(phase*2.0F));
    float reveal=envelope((time-1.6F-delay)/3.9F);
    float grip=envelope((time-3.83F-delay)/3.15F);
    if(arm==1 || arm==4 || arm==6) {
        grip*=.19F+.81F*envelope((time-7.45F)/3.25F);
    }
    float link=(61+6*sinf(phase*3+.7F))/(float)LINKS;
    SpinePoint joints[LINKS+1];
    joints[0]=arm_path(0,time,phase,grip);
    float u=0;
    SpinePoint next=joints[0];
    for(int i=1;i<=LINKS;++i){
        SpinePoint base=joints[i-1];
        float length=0;
        while(length<link && u<3) {
            u+=.008F;
            next=arm_path(u,time,phase,grip);
            length=norm3((SpinePoint){next.x-base.x,next.y-base.y,next.z-base.z});
        }
        joints[i]=between(base,next,link/fmaxf(length,.001F));
    }
    SpinePoint x={cosf(phase),0,-sinf(phase)};
    for(int i=0;i<=LINKS;++i){
        SpinePoint a=joints[i>0?i-1:i],b=joints[i<LINKS?i+1:i];
        SpinePoint y=unit3((SpinePoint){b.x-a.x,b.y-a.y,b.z-a.z});
        SpinePoint z=unit3(cross3(x,y));
        x=cross3(y,z);
        float (*m)[4]=draw->bones[i];
        m[0][0]=x.x;m[0][1]=y.x;m[0][2]=z.x;m[0][3]=joints[i].x;
        m[1][0]=x.y;m[1][1]=y.y;m[1][2]=z.y;m[1][3]=joints[i].y-43*(1-reveal);
        m[2][0]=x.z;m[2][1]=y.z;m[2][2]=z.z;m[2][3]=joints[i].z;
    }
}
