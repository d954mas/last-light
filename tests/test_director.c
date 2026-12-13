#include "features/director.h"
#include "unity.h"

#include <math.h>
#include <stddef.h>
#include <string.h>

void setUp(void) {}
void tearDown(void) {}

static void voyage(float dt) {
    director_t d={0};
    bool breached=false, lit=false, surfaced=false, heard=false, rocked=false;
    bool last_thunder=false, last_roar=false;
    float north=0.0F;
    for (int i=0; i<20000 && north<370.0F; ++i) {
        float speed=2.5F;
        director_update(&d,dt,0.0F,north,0.0F,0.0F,speed,370.0F-north,true,false,false);
        north+=speed*dt;
        TEST_ASSERT_TRUE(d.flash>=0.0F && d.flash<=1.0F);
        TEST_ASSERT_TRUE(isfinite(d.beast_y));
        if(d.beast_y>0) {
            TEST_ASSERT_TRUE(d.crossing && d.beast_strength>0);
            breached=true;
        }
        TEST_ASSERT_TRUE(d.beast_strength>=0.0F && d.beast_strength<=1.0F);
        TEST_ASSERT_TRUE(d.impact>=0.0F && d.impact<=1.0F);
        TEST_ASSERT_TRUE(isfinite(d.beast_x) && isfinite(d.beast_z) && isfinite(d.beast_yaw));
        if (d.bolt_at==d.time && d.flash>0.0F) { lit=true; }
        if (d.thunder) { TEST_ASSERT_TRUE(lit); lit=false; heard=true; }
        TEST_ASSERT_FALSE(last_thunder && d.thunder);
        TEST_ASSERT_FALSE(last_roar && d.roar);
        last_thunder=d.thunder;
        last_roar=d.roar;
        if (d.beast_y>-4.0F) {
            TEST_ASSERT_TRUE(d.beast_strength>0.0F);
            TEST_ASSERT_TRUE(d.clearance>7.0F);
            if (!surfaced) { TEST_ASSERT_TRUE(heard); }
            surfaced=true;

        }
        if (d.impact>.3F) { rocked=true; }
        if (d.hint) { TEST_ASSERT_TRUE(strlen(d.hint)<=56U); }
    }
    TEST_ASSERT_TRUE(surfaced && breached && rocked && heard);
    TEST_ASSERT_TRUE(d.beast_strength==0.0F);
    TEST_ASSERT_TRUE(d.encounters>1U);
}

static void test_events_follow_motion(void) {
    voyage(1.0F/24.0F);
    voyage(1.0F/60.0F);
    voyage(.113F);
}

static void test_idle_advice_and_disembark(void) {
    director_t d={0};
    bool helped=false;
    for (int i=0;i<80;++i) {
        director_update(&d,.1F,0,0,0,0,0,370,false,false,false);
        helped=helped || d.hint!=NULL;
    }
    TEST_ASSERT_TRUE(helped);
    TEST_ASSERT_TRUE(d.beast_strength>0.0F);
    director_update(&d,.1F,0,370,0,0,0,0,false,true,false);
    TEST_ASSERT_NULL(d.hint);
    TEST_ASSERT_FALSE(d.roar);
    TEST_ASSERT_TRUE(d.beast_strength==0.0F && d.impact==0.0F);
    for (int i=0;i<800;++i) {
        director_update(&d,.1F,0,370,0,0,0,0,false,true,true);
        TEST_ASSERT_FALSE(d.crossing);
        TEST_ASSERT_NULL(d.hint);
    }
}

static void test_anchored_course_and_avoidance(void) {
    director_t a={0};
    for (int i=0;i<100 && !a.crossing;++i) {
        director_update(&a,.1F,0,0,0,0,0,370,true,false,false);
    }
    TEST_ASSERT_TRUE(a.crossing);
    director_t b=a;
    while (a.crossing) {
        director_update(&a,.1F,0,0,0,0,0,370,true,false,false);
        director_update(&b,.1F,a.beast_x,a.beast_z,1.2F,-2.5F,2.5F,300,true,false,false);
        TEST_ASSERT_TRUE(fabsf(a.beast_x-b.beast_x)<.001F);
        TEST_ASSERT_TRUE(fabsf(a.beast_z-b.beast_z)<.001F);
        TEST_ASSERT_TRUE(b.beast_y < -4.0F && b.beast_strength==0.0F);
    }
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_events_follow_motion);
    RUN_TEST(test_idle_advice_and_disembark);
    RUN_TEST(test_anchored_course_and_avoidance);
    return UNITY_END();
}
