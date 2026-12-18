#include "Renderer.h"
#include "Scene.h"
#include <cmath>

namespace birthday {
void prepareScene()
{
    glClearColor(.22f,.155f,.13f,1);
    glEnable(GL_DEPTH_TEST);
    glEnable(GL_NORMALIZE);
    glEnable(GL_LIGHTING);
    glEnable(GL_LIGHT0);
    glEnable(GL_LIGHT1);
    glEnable(GL_LIGHT2);
    glEnable(GL_COLOR_MATERIAL);
    glColorMaterial(GL_FRONT_AND_BACK,GL_AMBIENT_AND_DIFFUSE);
    const GLfloat ambient[]={.57f,.56f,.56f,1};
    const GLfloat key[]={.59f,.53f,.47f,1};
    const GLfloat fill[]={.14f,.17f,.22f,1};
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT,ambient);
    glLightfv(GL_LIGHT0,GL_DIFFUSE,key);
    glLightfv(GL_LIGHT1,GL_DIFFUSE,fill);
    glLightf(GL_LIGHT2,GL_CONSTANT_ATTENUATION,1);
    glLightf(GL_LIGHT2,GL_LINEAR_ATTENUATION,.9f);
    glLightf(GL_LIGHT2,GL_QUADRATIC_ATTENUATION,1.4f);
    prepareRestaurant();
    preparePortrait();
    prepareCake();
}

void renderFrame(int width,int height,const Shot& shot,const Animation& pose)
{
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    setCamera(shot,width,height);
    const GLfloat keyPosition[]={-.65f,1.1f,.94f,0};
    const GLfloat fillPosition[]={.95f,.28f,.38f,0};
    const GLfloat candlePosition[]={.76f,-.10f,1.74f,1};
    float strength=pose.flameSize*(.95f+.05f*std::sin(pose.seconds*8.2f));
    const GLfloat candleColor[]={.23f*strength,.105f*strength,.02f*strength,1};
    glLightfv(GL_LIGHT0,GL_POSITION,keyPosition);
    glLightfv(GL_LIGHT1,GL_POSITION,fillPosition);
    glLightfv(GL_LIGHT2,GL_POSITION,candlePosition);
    glLightfv(GL_LIGHT2,GL_DIFFUSE,candleColor);
    drawRestaurant();
    drawPortrait(pose.headNod,pose.wristLift);
    drawCake(pose.seconds,pose.flameSize,pose.secondsSinceBlow);
}
}
