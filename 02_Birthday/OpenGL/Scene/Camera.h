#pragma once
#include "Geometry.h"

namespace birthday {
struct Shot { float yaw, pitch, distance; art::Point target; };
Shot overview();
Shot tourShot(float seconds);
void setCamera(const Shot& shot,int width,int height);
}
