#include "Camera.h"
#include "Scene.h"

#include <algorithm>
#include <cmath>

namespace birthday
{

    // Initial camera position
    Shot overview()
    {
        return {
            1.0f,
            referencePitch,
            17.65f,
            { 0, -0.02f, 0.24f }
        };
    }

    // Automatic camera animation
    Shot tourShot(float seconds)
    {
        struct Key
        {
            float time;
            Shot view;
        };

        const Shot cake = {
            -13.0f,
            23.0f,
            10.60f,
            { -0.12f, -0.87f, 2.05f }
        };

        const Shot portrait = {
            10.0f,
            14.0f,
            9.85f,
            { 0.20f, 0.74f, 0.14f }
        };

        const Key track[] =
        {
            { 0, overview() },
            { 3.2f, overview() },
            { 8.2f, cake },
            { 10.8f, cake },
            { 16.0f, portrait },
            { 19.0f, portrait },
            { 25.0f, overview() }
        };

        float t = std::fmod(seconds, 25.0f);

        for (int i = 1; i < 7; ++i)
        {
            if (t > track[i].time)
                continue;

            float u =
                (t - track[i - 1].time) /
                (track[i].time - track[i - 1].time);

            // Smooth interpolation
            u = u * u * (3.0f - 2.0f * u);

            auto mix = [u](float a, float b)
                {
                    return a + (b - a) * u;
                };

            const Shot& a = track[i - 1].view;
            const Shot& b = track[i].view;

            return
            {
                mix(a.yaw, b.yaw),
                mix(a.pitch, b.pitch),
                mix(a.distance, b.distance),

                {
                    mix(a.target.x, b.target.x),
                    mix(a.target.y, b.target.y),
                    mix(a.target.z, b.target.z)
                }
            };
        }

        return overview();
    }

    // Camera projection and position
    void setCamera(const Shot& shot, int width, int height)
    {
        width = std::max(1, width);
        height = std::max(1, height);

        float aspect =
            static_cast<float>(width) / height;

        // Perspective projection
        double halfY =
            std::tan(art::radians(10.75f)) *
            0.1 *
            std::max(1.0f, 0.80f / aspect);

        glViewport(0, 0, width, height);

        glMatrixMode(GL_PROJECTION);
        glLoadIdentity();

        glFrustum(
            -halfY * aspect,
            halfY * aspect,
            -halfY,
            halfY,
            0.1,
            60.0
        );

        glMatrixMode(GL_MODELVIEW);
        glLoadIdentity();

        // Normalize camera angles
        float yawDegrees =
            std::remainder(shot.yaw, 360.0f);

        float pitchDegrees =
            std::clamp(shot.pitch, -80.0f, 80.0f);

        float distance =
            std::max(0.1f, shot.distance);

        float yaw =
            art::radians(yawDegrees);

        float pitch =
            art::radians(pitchDegrees);

        // Calculate camera position
        float horizontal =
            distance * std::cos(pitch);

        float cameraX =
            shot.target.x + horizontal * std::sin(yaw);

        float cameraY =
            shot.target.y + distance * std::sin(pitch);

        float cameraZ =
            shot.target.z + horizontal * std::cos(yaw);

        // Look at scene center
        gluLookAt(
            cameraX,
            cameraY,
            cameraZ,

            shot.target.x,
            shot.target.y,
            shot.target.z,

            0.0f,
            1.0f,
            0.0f
        );
    }

}