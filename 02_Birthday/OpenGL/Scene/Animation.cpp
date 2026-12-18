#include "Animation.h"
#include <algorithm>
#include <cmath>

namespace birthday {

    namespace {

        float flameAt(float t, const CandleState& c)
        {
            float blend =
                std::clamp((t - c.changedAt) / .25f, 0.f, 1.f);

            return c.sizeAtChange +
                ((c.lit ? 1.f : 0.f) - c.sizeAtChange) * blend;
        }

    }

    Animation poseAt(float seconds, const CandleState& candle)
    {
        // Gentle wishing motion.
        float wish =
            .5f - .5f * std::cos(seconds * .88f);

        // Subtle breathing.
        float breath =
            std::sin(seconds * 1.75f);

        // Reduced head movement.
        float headNod =
            3.0f * wish;

        // Reduced wrist movement.
        float wristLift =
            -2.5f * wish + .24f * breath;

        // Keep the original candle animation.
        float flameSize =
            flameAt(seconds, candle);

        float secondsSinceBlow =
            candle.lit ? -1.f : seconds - candle.changedAt;

        return {
            seconds,
            headNod,
            wristLift,
            flameSize,
            secondsSinceBlow
        };
    }

    void toggleCandle(CandleState& candle, float seconds)
    {
        candle.sizeAtChange =
            flameAt(seconds, candle);

        candle.changedAt = seconds;
        candle.lit = !candle.lit;
    }

}