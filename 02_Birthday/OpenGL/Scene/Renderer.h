#pragma once
#include "Animation.h"
#include "Camera.h"

namespace birthday {
void prepareScene();
void renderFrame(int width,int height,const Shot& shot,const Animation& pose);
}
