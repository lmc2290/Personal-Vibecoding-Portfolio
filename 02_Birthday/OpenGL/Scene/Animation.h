#pragma once
namespace birthday {
struct CandleState {
    bool lit = true;
    float changedAt = 0;
    float sizeAtChange = 1;
};
struct Animation {
    float seconds, headNod, wristLift, flameSize, secondsSinceBlow;
};
Animation poseAt(float seconds,const CandleState& candle);
void toggleCandle(CandleState& candle,float seconds);
}
