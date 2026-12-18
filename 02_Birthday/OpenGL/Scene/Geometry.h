#pragma once
#include <GL/glut.h>

namespace art {
using Color = unsigned int;  // 0xRRGGBB
struct Point { float x, y, z; };
constexpr float pi = 3.14159265f;
float radians(float degrees);
void color(Color rgb);
GLuint compileModel(void (*draw)());
void box(float x, float y, float z, float w, float h, float d, Color ink);
void ellipsoid(Point center, float rx, float ry, float rz, Color ink, int facets = 16);
void cylinderY(Point base, float radius, float height, Color ink, int facets = 32);
void tube(Point start, Point end, float radius, Color ink, int facets = 8);
void discXY(Point center, float rx, float ry, Color ink, int facets = 24);
void haloXY(Point center, float rx, float ry, Color ink, float opacity);
void shadowXZ(Point center, float rx, float rz, float opacity);
}
