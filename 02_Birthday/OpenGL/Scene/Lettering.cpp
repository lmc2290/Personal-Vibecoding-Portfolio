#include "Lettering.h"
#include "PrintGlyphs.h"
#include <cstring>
#include <cwchar>

namespace art {
namespace {
// Five bits per row, from the top of the letter to the baseline.
constexpr unsigned char letters[][7] = {
    {14,17,17,31,17,17,17}, {30,17,17,30,17,17,30}, {14,17,16,16,16,17,14},
    {30,17,17,17,17,17,30}, {31,16,16,30,16,16,31}, {31,16,16,30,16,16,16},
    {14,17,16,23,17,17,15}, {17,17,17,31,17,17,17}, {14,4,4,4,4,4,14},
    {7,2,2,2,18,18,12}, {17,18,20,24,20,18,17}, {16,16,16,16,16,16,31},
    {17,27,21,21,17,17,17}, {17,25,25,21,19,19,17}, {14,17,17,17,17,17,14},
    {30,17,17,30,16,16,16}, {14,17,17,17,21,18,13}, {30,17,17,30,20,18,17},
    {15,16,16,14,1,1,30}, {31,4,4,4,4,4,4}, {17,17,17,17,17,17,14},
    {17,17,17,17,17,10,4}, {17,17,17,21,21,21,10}, {17,17,10,4,10,17,17},
    {17,17,10,4,4,4,4}, {31,1,2,4,8,16,31},
};
constexpr unsigned char digits[][7] = {
    {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},
    {30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,16,30,1,1,30},
    {6,8,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},
    {14,17,17,15,1,2,12}
};
void square(float x,float y,float z,float w)
{
    glVertex3f(x,y,z); glVertex3f(x+w,y,z);
    glVertex3f(x+w,y+w,z); glVertex3f(x,y+w,z);
}
}

void lettering(const char* text, float x, float y, float z, float pixel, Color ink, float depth)
{
    int count = static_cast<int>(std::strlen(text));
    float left = x - (6*count-1)*pixel*.5f;
    if (depth == 0) {
        color(ink);
        glNormal3f(0,0,1);
        glBegin(GL_QUADS);
    }
    for (int c = 0; c < count; ++c) {
        char ch = text[c];
        const unsigned char* rows = nullptr;
        if (ch >= 'A' && ch <= 'Z') rows = letters[ch-'A'];
        if (ch >= '0' && ch <= '9') rows = digits[ch-'0'];
        if (!rows) continue;
        for (int row = 0; row < 7; ++row) {
            for (int col = 0; col < 5; ++col) {
                if (!(rows[row] & (1 << (4-col)))) continue;
                float px = left+(6*c+col)*pixel, py = y+(6-row)*pixel;
                if (depth > 0) {
                    box(px+pixel/2,py+pixel/2,z+depth/2,pixel*.98f,pixel*.98f,depth,ink);
                } else {
                    square(px,py,z,pixel);
                }
            }
        }
    }
    if (depth == 0) glEnd();
}

void stamp(const wchar_t* text, float x, float y, float z, float height, Color ink)
{
    int count = static_cast<int>(std::wcslen(text));
    float pixel = height/16, left = x-(count*17-1)*pixel*.5f;
    color(ink);
    glNormal3f(0,0,1);
    glBegin(GL_QUADS);
    for (int i = 0; i < count; ++i) {
        const wchar_t* pos = std::wcschr(printGlyphs::characters,text[i]);
        if (!pos) continue;
        const auto& glyph = printGlyphs::rows[pos-printGlyphs::characters];
        for (int row = 0; row < 16; ++row)
            for (int col = 0; col < 16; ++col)
                if (glyph[row] & (1u << (15-col)))
                    square(left+(17*i+col)*pixel,y+(15-row)*pixel,z,pixel);
    }
    glEnd();
}
}
