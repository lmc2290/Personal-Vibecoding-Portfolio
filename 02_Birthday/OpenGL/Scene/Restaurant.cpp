#include "Geometry.h"
#include "Lettering.h"
#include "Scene.h"
#include <cmath>
#include <cstring>
#include <initializer_list>

namespace birthday {
namespace {
using namespace art;
GLuint restaurantList;

void woodWall()
{
    constexpr Color boards[] = {0x84543d,0x89583f,0x80513d,0x8e5d44,0x82553f};
    box(0,1.18f,-.04f,16,4.12f,.13f,0x654631);
    for (int i = 0; i < 28; ++i) {
        float x = (i-13.5f)*.57f;
        Color board = boards[(i*7)%5];
        box(x,1.25f,.035f,.567f,3.98f,.035f,board);
        // Thin, slightly wandering grain follows the veneer, not the screen.
        for (int line = 0; line < 9; ++line) {
            color(line%3 ? board-0x060503 : board+0x080604);
            glNormal3f(0,0,1);
            glBegin(GL_QUAD_STRIP);
            for (int j = 0; j <= 30; ++j) {
                float y = -.72f+j*.131f;
                float wave = .012f*std::sin(j*.27f+i+line*.21f)
                           + .005f*std::sin(j*.59f+line*2);
                float px = x-.25f+line*.059f+wave;
                glVertex3f(px,y,.054f);
                glVertex3f(px+.002f+(line%3)*.0016f,y,.054f);
            }
            glEnd();
        }
    }
    box(0,-1.97f,0,16,2.52f,.18f,0x513c31);
    box(0,-.76f,.11f,16,.10f,.18f,0x402c24);
    box(0,-.84f,.11f,16,.055f,.15f,0x312521);
    box(0,3.15f,.10f,16,.16f,.20f,0xaaa99a);
    box(0,3.22f,.17f,16,.032f,.21f,0xe0ddc8);
    box(0,3.33f,.01f,16,.20f,.39f,0x34302c);
}

// Award banners have a clipped, rounded lower edge, like those in the photo.
void pennantFace(float w,float h,float z,Color ink)
{
    color(ink);
    glNormal3f(0,0,1);
    glBegin(GL_POLYGON);
    glVertex3f(-w/2,0,z); glVertex3f(w/2,0,z);
    glVertex3f(w/2,-h+.23f,z); glVertex3f(.43f*w,-h+.12f,z);
    glVertex3f(.24f*w,-h+.035f,z); glVertex3f(0,-h,z);
    glVertex3f(-.24f*w,-h+.035f,z); glVertex3f(-.43f*w,-h+.12f,z);
    glVertex3f(-w/2,-h+.23f,z);
    glEnd();
}

void award(float x,float top,float w,float h,bool ivory,int edition)
{
    Color paper = ivory ? 0xe8dacf : 0xa64e43;
    Color print = ivory ? 0x9d4036 : 0xffe2c1;
    glPushMatrix();
    glTranslatef(x,top,.11f);
    glRotatef(edition==1 ? 2.f : -1.f,0,0,1);
    tube({-w*.43f,0,0},{0,.18f,0},.007f,0x514132);
    tube({0,.18f,0},{w*.43f,0,0},.007f,0x514132);
    ellipsoid({0,.18f,-.008f},.020f,.020f,.016f,0xc3a475,10);
    pennantFace(w+.025f,h+.024f,.004f,0x64402f);
    pennantFace(w,h,.013f,0xf2d9bd);
    glTranslatef(0,-.021f,.009f);
    pennantFace(w-.043f,h-.046f,.014f,paper);
    tube({-w*.52f,.024f,.026f},{w*.52f,.024f,.026f},.016f,0xd2ba92);
    discXY({0,-.27f,.031f},.137f,.132f,print);
    discXY({0,-.27f,.034f},.114f,.111f,paper);
    box(0,-.27f,.037f,w*.53f,.112f,.012f,ivory ? 0x34332e : 0x73342e);
    lettering("TUBE STATION",0,-.294f,.045f,.0057f,0xffe9ca);
    stamp(L"站点比萨",0,-.69f,.035f,w*.216f,print);
    lettering("TUBE STATION PIZZA",0,-.80f,.034f,w*.0087f,print);
    stamp(L"荣获",0,-1.05f,.035f,.15f,print);
    discXY({0,-1.30f,.033f},.124f,.124f,print,8);
    discXY({0,-1.30f,.035f},.094f,.094f,paper,8);
    lettering(edition==1 ? "CUP" : "TOP",0,-1.330f,.039f,.009f,print);
    lettering(edition==0 ? "2022" : "2023",0,-1.56f,.034f,.013f,print);
    box(0,-h+.36f,.031f,w-.044f,.151f,.008f,print);
    lettering(edition==1 ? "PIZZA CUP" : "TOP PIZZA",0,-h+.325f,.038f,.0094f,paper);
    glPopMatrix();
}

void neonArc(float x,float y,float r,float from,float to,float width,Color ink,float z)
{
    Point last{x+r*std::cos(radians(from)), y+r*std::sin(radians(from)),z};
    int segments = 42;
    for (int i = 1; i <= segments; ++i) {
        float a = radians(from + (to-from)*i/segments);
        Point next{x+r*std::cos(a),y+r*std::sin(a),z};
        tube(last,next,width,ink);
        last = next;
    }
}

void pizzaNeon()
{
    glPushMatrix();
    glTranslatef(.79f,1.62f,.13f);
    haloXY({0,.16f,.009f},1.24f,.95f,0xffab26,.40f);
    discXY({0,0,.034f},.66f,.66f,0x302c2c,48);
    glPushAttrib(GL_ENABLE_BIT);
    glDisable(GL_LIGHTING);
    neonArc(0,0,.585f,5,178,.022f,0xffc840,.068f);
    neonArc(0,0,.585f,5,178,.008f,0xfff1a0,.088f);
    neonArc(0,0,.624f,100,265,.014f,0x83e6e4,.070f);
    const char* sign = "TUBE STATION PIZZA";
    int count = static_cast<int>(std::strlen(sign));
    for (int i = 0; i < count; ++i) {
        float a = 156.f - 132.f*i/(count-1);
        char ch[2] = {sign[i],0};
        glPushMatrix();
        glTranslatef(.665f*std::cos(radians(a)),.665f*std::sin(radians(a)),.081f);
        glRotatef(a-90.f,0,0,1);
        lettering(ch,0,0,0,.020f,0xffeb77);
        glPopMatrix();
    }
    // Pepperoni rings and the three electric-blue sign rails.
    neonArc(-.14f,.23f,.120f,0,360,.022f,0xff3b54,.082f);
    neonArc(.17f,.26f,.091f,0,360,.019f,0xfe384b,.082f);
    neonArc(.32f,.02f,.076f,0,360,.018f,0xff6760,.082f);
    for (int i = 0; i < 3; ++i) {
        float y = -.10f-i*.065f, right = .84f-i*.085f;
        tube({-.48f,y,.080f},{right,y,.080f},.022f,0x3099e9);
        tube({-.48f,y+.004f,.10f},{right,y+.004f,.10f},.008f,0x9df9ff);
    }
    glPopAttrib();
    glPopMatrix();
}

void pendant(float x,float cordTop,float bulbY,float z)
{
    tube({x-.10f,cordTop,z},{x+.015f,cordTop-.28f,z+.08f},.009f,0x332c29);
    tube({x+.015f,cordTop-.28f,z+.08f},{x,bulbY+.12f,z},.009f,0x423b32);
    cylinderY({x,bulbY+.075f,z},.042f,.115f,0x706148,12);
    haloXY({x,bulbY,z-.05f},.22f,.32f,0xffc052,.48f);
    glPushAttrib(GL_ENABLE_BIT);
    glDisable(GL_LIGHTING);
    ellipsoid({x,bulbY,z},.063f,.126f,.063f,0xffe7a4,12);
    ellipsoid({x,bulbY+.008f,z+.035f},.027f,.089f,.040f,0xfff9db,10);
    glPopAttrib();
}

void chair(float x,float z,float yaw)
{
    glPushMatrix();
    glTranslatef(x,0,z);
    glRotatef(yaw,0,1,0);
    for (float side : {-1.f,1.f}) {
        box(side*.47f,-1.67f,-.30f,.076f,2.46f,.079f,0x312c2a);
        box(side*.45f,-2.42f,.34f,.075f,1.00f,.075f,0x352c26);
    }
    box(0,-.54f,-.31f,1.02f,.24f,.11f,0x292a29);
    box(0,-.77f,-.31f,.95f,.065f,.085f,0x443a32);
    box(0,-1.91f,.02f,1.04f,.14f,.88f,0x42362f);
    glPopMatrix();
}

void diningTable()
{
    box(0,tableTop-.125f,1.74f,7.08f,.24f,5.70f,0x48382c);
    for (int i = 0; i < 13; ++i) {
        float z = -1.1f+(i+.5f)*.437f;
        Color base = i%3==0 ? 0x493e37 : (i%3==1 ? 0x453a33 : 0x4d4037);
        box(0,tableTop-.015f,z,7.08f,.030f,.435f,base);
        for (int line = 0; line < 4; ++line) {
            color(base+0x070604);
            glNormal3f(0,1,0);
            glBegin(GL_QUAD_STRIP);
            for (int j = 0; j <= 36; ++j) {
                float x = -3.54f+j*7.08f/36;
                float v = z-.16f+line*.082f+.014f*std::sin(x*1.8f+i*.7f+line);
                glVertex3f(x,tableTop+.001f,v);
                glVertex3f(x,tableTop+.001f,v+.004f);
            }
            glEnd();
        }
    }
}

void restaurant()
{
    box(0,-3.22f,.8f,17,.12f,15,0x55483e);
    glPushMatrix();
    glTranslatef(0,0,-2.07f);
    glRotatef(-7,0,1,0);
    woodWall();
    award(-2.60f,2.12f,.78f,2.11f,false,0);
    award(-1.66f,2.23f,.77f,2.14f,true,1);
    award(-.73f,2.36f,.81f,2.23f,false,2);
    pizzaNeon();
    pendant(-1.38f,3.38f,2.32f,.36f);
    pendant(1.12f,3.57f,2.50f,.39f);
    glPopMatrix();
    chair(-2.12f,-.93f,9);
    chair(.27f,-.90f,-4);
    diningTable();
}
}

void prepareRestaurant() { restaurantList = art::compileModel(restaurant); }
void drawRestaurant() { glCallList(restaurantList); }
}
