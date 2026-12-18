#pragma once

namespace birthday {
constexpr float tableTop = -1.65f;
constexpr float referencePitch = 16.f;

void preparePortrait();
void drawPortrait(float nodDegrees, float wristDegrees);
void prepareRestaurant();
void drawRestaurant();
void prepareCake();
void drawCake(float seconds, float flameSize, float secondsSinceBlow);
}
