#include "Geometry.h"
#include <cmath>

namespace art {
float radians(float degrees) { return degrees * pi / 180.f; }

void color(Color ink)
{
    glColor3ub(static_cast<GLubyte>(ink >> 16), static_cast<GLubyte>(ink >> 8),
               static_cast<GLubyte>(ink));
}

GLuint compileModel(void (*draw)())
{
    GLuint id = glGenLists(1);
    glNewList(id, GL_COMPILE);
    draw();
    glEndList();
    return id;
}

void box(float x, float y, float z, float w, float h, float d, Color ink)
{
    color(ink);
    glPushMatrix();
    glTranslatef(x,y,z);
    glScalef(w,h,d);
    glutSolidCube(1);
    glPopMatrix();
}

void ellipsoid(Point p, float rx, float ry, float rz, Color ink, int facets)
{
    color(ink);
    glPushMatrix();
    glTranslatef(p.x,p.y,p.z);
    glScalef(rx,ry,rz);
    glutSolidSphere(1, facets, facets / 2 + 1);
    glPopMatrix();
}

void cylinderY(Point p, float r, float h, Color ink, int facets)
{
    color(ink);
    glBegin(GL_QUAD_STRIP);
    for (int i = 0; i <= facets; ++i) {
        float a = 2*pi*i/facets, x = std::cos(a), z = std::sin(a);
        glNormal3f(x,0,z);
        glVertex3f(p.x+r*x,p.y,p.z+r*z);
        glVertex3f(p.x+r*x,p.y+h,p.z+r*z);
    }
    glEnd();
    for (int cap = 0; cap < 2; ++cap) {
        glNormal3f(0, cap ? 1.f : -1.f, 0);
        glBegin(GL_TRIANGLE_FAN);
        glVertex3f(p.x,p.y+cap*h,p.z);
        for (int i = 0; i <= facets; ++i) {
            float a = 2*pi*i/facets;
            glVertex3f(p.x+r*std::cos(a),p.y+cap*h,p.z+r*std::sin(a));
        }
        glEnd();
    }
}

static Point cross(Point a, Point b)
{
    return {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x};
}

static Point unit(Point p)
{
    float length = std::sqrt(p.x*p.x + p.y*p.y + p.z*p.z);
    return {p.x/length,p.y/length,p.z/length};
}

void tube(Point a, Point b, float r, Color ink, int facets)
{
    Point axis = unit({b.x-a.x,b.y-a.y,b.z-a.z});
    Point reference = std::abs(axis.y) < .9f ? Point{0,1,0} : Point{1,0,0};
    Point u = unit(cross(axis,reference));
    Point v = cross(axis,u);
    color(ink);
    glBegin(GL_QUAD_STRIP);
    for (int i = 0; i <= facets; ++i) {
        float angle = 2*pi*i/facets, c = std::cos(angle), s = std::sin(angle);
        Point n = {u.x*c+v.x*s, u.y*c+v.y*s, u.z*c+v.z*s};
        glNormal3f(n.x,n.y,n.z);
        glVertex3f(a.x+r*n.x,a.y+r*n.y,a.z+r*n.z);
        glVertex3f(b.x+r*n.x,b.y+r*n.y,b.z+r*n.z);
    }
    glEnd();
}

void discXY(Point p, float rx, float ry, Color ink, int facets)
{
    color(ink);
    glNormal3f(0,0,1);
    glBegin(GL_TRIANGLE_FAN);
    glVertex3f(p.x,p.y,p.z);
    for (int i = 0; i <= facets; ++i) {
        float a = 2*pi*i/facets;
        glVertex3f(p.x+rx*std::cos(a),p.y+ry*std::sin(a),p.z);
    }
    glEnd();
}

// Soft light on the sign and contact shadows on the table use a radial alpha falloff.
static void radialGradient(Point p, float rx, float secondRadius, Color ink,
                           float opacity, bool horizontal)
{
    glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT);
    glDisable(GL_LIGHTING);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, horizontal ? GL_ONE_MINUS_SRC_ALPHA : GL_ONE);
    glDepthMask(GL_FALSE);
    glBegin(GL_TRIANGLE_FAN);
    float r = ((ink >> 16) & 255)/255.f, g = ((ink >> 8) & 255)/255.f, b = (ink & 255)/255.f;
    glColor4f(r,g,b,opacity);
    glVertex3f(p.x,p.y,p.z);
    glColor4f(r,g,b,0);
    for (int i = 0; i <= 48; ++i) {
        float a = 2*pi*i/48, v = secondRadius*std::sin(a);
        glVertex3f(p.x+rx*std::cos(a), p.y+(horizontal ? 0 : v), p.z+(horizontal ? v : 0));
    }
    glEnd();
    glPopAttrib();
}

void haloXY(Point p, float rx, float ry, Color ink, float opacity)
{ radialGradient(p,rx,ry,ink,opacity,false); }
void shadowXZ(Point p, float rx, float rz, float opacity)
{ radialGradient(p,rx,rz,0x281b17,opacity,true); }
}
