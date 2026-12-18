#include "Geometry.h"
#include "Lettering.h"
#include "Scene.h"
#include <algorithm>
#include <cmath>
#include <initializer_list>

namespace birthday {
namespace {
using namespace art;
constexpr float cakeX = -.17f, cakeZ = 1.92f;
constexpr float base = tableTop+.096f, top = base+.83f;
constexpr Point wick{.93f,top+.52f,-.18f};
GLuint cakeList;

void icing()
{
    cylinderY({0,base,0},1.18f,top-base,0xf0dcab,72);
    cylinderY({0,top-.025f,0},1.19f,.035f,0xffefca,72);
    // Cream flows over the edge in irregular lobes.
    color(0xf9e8bf);
    glBegin(GL_QUAD_STRIP);
    for (int i = 0; i <= 216; ++i) {
        float a = 2*pi*i/216, x = std::sin(a), z = std::cos(a);
        float lobe = .5f+.5f*std::cos(15*a+.85f*std::sin(3*a));
        float drip = .14f + (.08f+.15f*(.5f+.5f*std::cos(7*a)))*lobe*lobe;
        glNormal3f(x,0,z);
        glVertex3f(x*1.188f,top,z*1.188f);
        glVertex3f(x*1.188f,top-drip,z*1.188f);
    }
    glEnd();
    for (int i = 0; i < 65; ++i) {
        float a=2*pi*i/65;
        ellipsoid({1.167f*std::sin(a),base+.035f,1.167f*std::cos(a)},.062f,.041f,.056f,0xffedc8,8);
    }
}

void foldingFan()
{
    glPushMatrix();
    glTranslatef(.29f,top+.045f,-.43f);
    glRotatef(-10,1,0,0);
    constexpr int folds = 30;
    for (int i = 0; i < folds; ++i) {
        float a = radians(5 + 170.f*i/folds), b = radians(5+170.f*(i+1)/folds);
        float za = i%2 ? -.047f : .047f, zb = -za;
        float ax = .77f*std::cos(a), ay = .70f*std::sin(a);
        float bx = .77f*std::cos(b), by = .70f*std::sin(b);
        color(i%2 ? 0xc08232 : 0xf3bf60);
        glNormal3f((i%2 ? -.44f : .44f)*std::sin(a),.13f,1);
        glBegin(GL_TRIANGLES);
        glVertex3f(0,0,0); glVertex3f(ax,ay,za); glVertex3f(bx,by,zb);
        glEnd();
        tube({ax,ay,za},{bx,by,zb},.005f,0xffcf79,5);
        if (i%2==0) tube({0,.004f,.004f},{ax,ay,za+.003f},.005f,0xffce77,5);
    }
    glPopMatrix();
}

enum class Tile { Bamboo, SixDots, OneDot, RedDragon, East, Nine, Border, South };

void pip(float x,float y,float z,float r,Color ink)
{
    discXY({x,y,z},r,r,ink,16);
    discXY({x,y,z+.001f},r*.65f,r*.65f,0xf3dcb6,14);
    discXY({x,y,z+.002f},r*.40f,r*.40f,ink,12);
}

void tileFace(Tile pattern)
{
    constexpr float z=.062f;
    constexpr Color green=0x28594b, red=0xbb3837, black=0x363733;
    switch (pattern) {
    case Tile::Bamboo:
        for (int col = -1; col <= 1; ++col)
            for (int row = 0; row < 2; ++row) {
                float x=col*.055f, y=.099f+row*.126f;
                Color ink=col==0 ? red : green;
                box(x,y,z,.017f,.096f,.004f,ink);
                box(x,y+.022f,z+.003f,.024f,.011f,.003f,ink);
            }
        break;
    case Tile::SixDots:
        for (int row=0; row<3; ++row)
            for (int col=0; col<2; ++col)
                pip((col-.5f)*.082f,.085f+row*.085f,z,.032f,row==1?red:green);
        break;
    case Tile::OneDot:
        pip(0,.166f,z,.085f,green);
        for (int i=0; i<8; ++i) {
            float a=2*pi*i/8;
            discXY({.061f*std::cos(a),.166f+.061f*std::sin(a),z+.003f},.009f,.009f,0xf8e7c7,8);
        }
        discXY({0,.166f,z+.004f},.030f,.030f,red);
        break;
    case Tile::RedDragon: stamp(L"中",0,.073f,z,.186f,red); break;
    case Tile::East: stamp(L"東",0,.073f,z,.18f,black); break;
    case Tile::South: stamp(L"南",0,.073f,z,.18f,green); break;
    case Tile::Nine:
        stamp(L"九",0,.177f,z,.128f,black);
        stamp(L"萬",0,.037f,z,.13f,red);
        break;
    case Tile::Border:
        for (int i=0; i<2; ++i) {
            float x=.077f-i*.017f, low=.045f+i*.017f, high=.28f-i*.017f;
            tube({-x,low,z},{x,low,z},.004f,green);
            tube({x,low,z},{x,high,z},.004f,green);
            tube({x,high,z},{-x,high,z},.004f,green);
            tube({-x,high,z},{-x,low,z},.004f,green);
        }
        break;
    }
}

void mahjongTile(float x,float y,float z,float yaw,float lean,float roll,Tile pattern)
{
    glPushMatrix();
    glTranslatef(x,y,z);
    glRotatef(yaw,0,1,0);
    glRotatef(lean,1,0,0);
    glRotatef(roll,0,0,1);
    box(0,.164f,-.059f,.226f,.316f,.023f,0x829885);
    box(0,.164f,0,.232f,.326f,.107f,0xeedab7);
    box(0,.164f,.054f,.221f,.314f,.013f,0xffedcc);
    tileFace(pattern);
    glPopMatrix();
}

void birthdayTopper()
{
    constexpr float z=-.39f, x=-.57f;
    tube({x-.21f,top,z},{x-.21f,top+.57f,z},.010f,0xce963e);
    tube({x+.20f,top,z},{x+.20f,top+.57f,z},.010f,0xce963e);
    lettering("HAPPY",x,top+.55f,z,.022f,0xffce69,.018f);
    lettering("BIRTHDAY",x,top+.35f,z,.020f,0xefb951,.018f);
}

void nameOnBoard()
{
    glPushMatrix();
    glTranslatef(0,base-.01f,1.39f);
    glRotatef(-10,1,0,0);
    box(0,.208f,0,1.38f,.435f,.092f,0xa37940);
    box(0,.208f,.047f,1.34f,.405f,.018f,0x233d3c);
    lettering("CHU",0,.047f,.058f,.048f,0xffdb82,.087f);
    for (float x : {-.593f,.593f})
        ellipsoid({x,.205f,.061f},.019f,.019f,.012f,0xdbb063,10);
    glPopMatrix();
}

void cake()
{
    glPushMatrix();
    glTranslatef(cakeX,0,cakeZ);
    shadowXZ({.07f,tableTop+.003f,.11f},1.86f,1.63f,.53f);
    box(0,tableTop+.032f,.12f,2.88f,.060f,2.90f,0xb89468);
    box(0,tableTop+.074f,.12f,2.91f,.027f,2.93f,0xfff1d8);
    shadowXZ({0,base-.007f,.03f},1.29f,1.29f,.38f);
    icing();
    foldingFan();
    birthdayTopper();
    // Two rows of upright tiles, plus loose tiles resting on the cake board.
    mahjongTile(-.79f,top,-.01f,-14,-10,9,Tile::Nine);
    mahjongTile(-.50f,top,-.09f,9,-12,-7,Tile::South);
    mahjongTile(-.16f,top,-.04f,-9,-14,7,Tile::RedDragon);
    mahjongTile(.17f,top,.02f,5,-9,-4,Tile::East);
    mahjongTile(.52f,top,-.11f,-5,-16,8,Tile::Nine);
    mahjongTile(-.83f,top,.52f,-8,-10,-8,Tile::Bamboo);
    mahjongTile(-.48f,top,.61f,5,-12,5,Tile::RedDragon);
    mahjongTile(-.18f,top,.70f,-4,-8,-3,Tile::SixDots);
    mahjongTile(.12f,top,.56f,2,-13,-5,Tile::OneDot);
    mahjongTile(.41f,top,.61f,-3,-8,-9,Tile::East);
    mahjongTile(.74f,top,.40f,12,-17,-18,Tile::Border);
    mahjongTile(-1.13f,base,.63f,-14,-16,11,Tile::South);
    mahjongTile(.99f,base,.81f,12,-20,-5,Tile::Nine);
    for (int i=0; i<24; ++i) {
        float a = 2*pi*i/24+.12f;
        float r = 1.06f-.04f*(i%3);
        float pearl = i%3==0 ? .026f : .017f;
        ellipsoid({r*std::cos(a),top+.020f,r*std::sin(a)},pearl,pearl,pearl,0xd3a54f,8);
    }
    glPushAttrib(GL_LIGHTING_BIT);
    const GLfloat goldSpecular[] = {.80f,.64f,.38f,1};
    glMaterialfv(GL_FRONT_AND_BACK,GL_SPECULAR,goldSpecular);
    glMaterialf(GL_FRONT_AND_BACK,GL_SHININESS,35);
    ellipsoid({.83f,top+.13f,.04f},.13f,.13f,.13f,0xd1a457);
    ellipsoid({-1.19f,base+.104f,.48f},.111f,.104f,.11f,0xc7984f);
    glPopAttrib();
    cylinderY({wick.x,top+.01f,wick.z},.034f,.47f,0xffe9b1,12);
    Point previous{wick.x+.034f,top+.035f,wick.z};
    for (int i=1; i<=48; ++i) {
        float a = i*2*pi/12;
        Point next{wick.x+.034f*std::cos(a),top+.035f+.009f*i,wick.z+.034f*std::sin(a)};
        tube(previous,next,.005f,0xd2a34c,6);
        previous=next;
    }
    tube({wick.x,top+.47f,wick.z},wick,.008f,0x4b3b34);
    nameOnBoard();
    glPopMatrix();
}

void flame(float t,float amount)
{
    glPushMatrix();
    glTranslatef(wick.x,wick.y,wick.z);
    float sway = .018f*std::sin(6.4f*t)+.009f*std::sin(11.7f*t);
    glScalef(amount,amount*(1+.085f*std::sin(8.2f*t)),amount);
    haloXY({sway,.078f,-.04f},.18f,.23f,0xff9a32,.52f);
    glPushAttrib(GL_ENABLE_BIT);
    glDisable(GL_LIGHTING);
    constexpr float heights[] = {0,.032f,.077f,.125f,.177f};
    constexpr float radii[] = {.009f,.037f,.032f,.019f,.001f};
    constexpr Color colors[] = {0xffad36,0xffbc47,0xffd579,0xffdc80,0xff9443};
    for (int ring=0; ring<4; ++ring) {
        glBegin(GL_QUAD_STRIP);
        for (int i=0; i<=12; ++i) {
            float a=2*pi*i/12;
            for (int level=ring; level<=ring+1; ++level) {
                color(colors[level]);
                float offset=sway*level*level/9;
                glVertex3f(offset+radii[level]*std::cos(a),heights[level],radii[level]*std::sin(a));
            }
        }
        glEnd();
    }
    ellipsoid({sway*.15f,.044f,.019f},.017f,.039f,.018f,0xfff6ce,10);
    glPopAttrib();
    glPopMatrix();
}
}

void prepareCake() { cakeList=art::compileModel(cake); }
void drawCake(float seconds,float flameSize,float secondsSinceBlow)
{
    glCallList(cakeList);
    glPushMatrix();
    glTranslatef(cakeX,0,cakeZ);
    if (flameSize>.004f) flame(seconds,flameSize);
    if (secondsSinceBlow >= 0 && secondsSinceBlow < 2.4f) {
        for (int i=0; i<9; ++i) {
            float age=secondsSinceBlow-.07f*i;
            if (age<0 || age>1.75f) continue;
            float size=.023f+.038f*age;
            float x=wick.x+.045f*std::sin(age*6)+.044f*age;
            haloXY({x,wick.y+age*.27f,wick.z},size,size*1.42f,0xc6bec0,.25f*(1-age/1.75f));
        }
    }
    glPopMatrix();
}
}
