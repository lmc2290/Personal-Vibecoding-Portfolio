#pragma once
#include "Geometry.h"

namespace art {
// Text is horizontally centered. With positive depth every lit pixel is a 3D block.
void lettering(const char* text, float x, float baseline, float z,
               float pixel, Color ink, float depth = 0);
void stamp(const wchar_t* text, float x, float baseline, float z, float height, Color ink);
}
