#include "features/navigation.h"
#include "unity.h"
#include "render/tendril.h"
#include <math.h>

void setUp(void) {}
void tearDown(void) {}

static void advance(World *w,game_input_frame_t input,int frames) {
    for(int i=0;i<frames;++i) {
        voyage_tick(w,&input,1.0F/60.0F,1280,720,1);
        input.faster=false; input.slower=false; input.interact=false;
    }
}

static void test_throttle_coast_and_reverse(void) {
    World w;
    voyage_start(&w);
    advance(&w,(game_input_frame_t){.faster=true,.move_up=true},1);
    float first=w.speed;
    advance(&w,(game_input_frame_t){0},60);
    TEST_ASSERT_TRUE(w.gear>0 && first>0 && w.speed>first);
    float cruising=w.speed;
    advance(&w,(game_input_frame_t){.neutral=true},1);
    TEST_ASSERT_TRUE(w.gear==0 && w.speed>0 && w.speed<cruising);
    advance(&w,(game_input_frame_t){.move_down=true,.slower=true},160);
    TEST_ASSERT_TRUE(w.speed<0);
    advance(&w,(game_input_frame_t){.move_right=true},60);
    TEST_ASSERT_TRUE(w.turn_rate<0);
}

static void test_full_route(void) {
    World w;
    voyage_start(&w);
    advance(&w,(game_input_frame_t){.interact=true},1);
    TEST_ASSERT_FALSE(w.ashore);
    advance(&w,(game_input_frame_t){.move_up=true,.faster=true},60);
    for(int i=0;!w.moored && i<30000;++i) { advance(&w,(game_input_frame_t){0},1); }
    TEST_ASSERT_TRUE(w.moored && !w.ashore);
    advance(&w,(game_input_frame_t){.interact=true},1);
    TEST_ASSERT_TRUE(w.ashore);
    float x,y,z,yaw;
    voyage_camera(&w,&x,&y,&z,&yaw);
    float dock=y;
    float dock_yaw=yaw;
    for(int i=0;i<12000 && !w.arrived;++i) {
        float bearing=w.path<31 ? 0 : 1.570796F-(w.path-31)*.25F;
        float delta=atan2f(sinf(bearing-yaw),cosf(bearing-yaw));
        game_input_frame_t movement={.move_up=cosf(delta)>.85F,
            .pan_left=delta<-.01F,.pan_right=delta>.01F};
        if(w.path<31) {TEST_ASSERT_TRUE(fabsf(dock_yaw-yaw)<.001F);}
        advance(&w,movement,1);
        voyage_camera(&w,&x,&y,&z,&yaw);
        TEST_ASSERT_TRUE(isfinite(x+y+z+yaw));
    }
    TEST_ASSERT_TRUE(w.arrived && y>dock);
    TEST_ASSERT_TRUE(w.finale==0);
    advance(&w,(game_input_frame_t){.interact=true},1);
    TEST_ASSERT_TRUE(w.finale>0);
    advance(&w,(game_input_frame_t){.interact=true},1);
    TEST_ASSERT_TRUE(w.arrived && w.finale>0);
    advance(&w,(game_input_frame_t){0},1800);
    advance(&w,(game_input_frame_t){.interact=true},1);
    TEST_ASSERT_TRUE(!w.ashore && !w.arrived && w.finale==0 && w.distance>0);
}

static void test_coils_preserve_link_lengths(void) {
    VoyageDraw pose={0};
    for(int arm=0;arm<7;++arm) {
        float rest=0;
        for(int frame=0;frame<180;++frame) {
            coil(&pose,arm,(float)frame/12);
            for(int i=1;i<=LINKS;++i) {
                float d2=0;
                for(int k=0;k<3;++k) {
                    float d=pose.bones[i][k][3]-pose.bones[i-1][k][3];
                    d2+=d*d;
                    float *r=pose.bones[i][k];
                    TEST_ASSERT_TRUE(fabsf(r[0]*r[0]+r[1]*r[1]+r[2]*r[2]-1)<.001F);
                }
                if(i==1 && frame==0) {rest=d2;}
                TEST_ASSERT_TRUE(rest>0 && fabsf(d2-rest)<rest*.001F);
            }
        }
    }
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_throttle_coast_and_reverse);
    RUN_TEST(test_full_route);
    RUN_TEST(test_coils_preserve_link_lengths);
    return UNITY_END();
}
