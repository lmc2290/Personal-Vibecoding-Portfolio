#include "Geometry.h"
#include "PortraitPixels.h"
#include "Scene.h"
#include <algorithm>
#include <cmath>
#include <vector>

namespace birthday {
    namespace {
        using namespace art;
        using portraitPixels::Pattern;
        constexpr int step = portraitPixels::step;
        constexpr float pixelsPerUnit = 246.f;

        enum class Part { Shirt, Neck, Sleeve, Forearm, Hands, Face, Hair };

        struct Column {
            float back, front;
            Color paint, material;
            bool filled;
        };

        GLuint bodyList, sleevesList, headList;

        float gaussian(float x, float y, float cx, float cy, float rx, float ry)
        {
            float u = (x - cx) / rx, v = (y - cy) / ry;
            return std::exp(-u * u - v * v);
        }

        // Face painting: preserve the original facial features and closed eyes.
        Color facePaint(float x, float y)
        {
            constexpr Color skin = 0xd6a481;
            constexpr Color light = 0xe2b18b;
            constexpr Color shade = 0xc28f70;
            constexpr Color shadow = 0xac795f;

            Color tone = skin;

            if (x < 650 && y>512 && y < 583)
                tone = light;

            if (x > 740 + (y - 525) * .15f || y > 637)
                tone = shade;

            if (x > 777 || y > 655 || y < 474)
                tone = shadow;

            // Nose bridge and nose shadow.
            if (y > 513 && y < 556 && x>661 && x < 673)
                tone = light;

            if (y > 523 && y < 554 && x>676 && x < 686)
                tone = shade;

            if (y > 553 && y < 563 && x>650 && x < 686)
                tone = 0xb47f64;

            if (x > 796 && x < 815 && y>497 && y < 532)
                tone = 0xc18a70;

            // Closed eyes: retain the original expression.
            for (int eye = 0; eye < 2; ++eye) {
                float u = (x - (eye == 0 ? 629.f : 721.f))
                    / (eye == 0 ? 22.f : 25.f);

                if (std::abs(u) > 1)
                    continue;

                float lid = (eye == 0 ? 498.f : 502.f)
                    + 4.f * (1 - u * u);

                float brow = lid - 17.f - 4.f * (1 - u * u);

                if (std::abs(y - brow) < 3.7f)
                    return 0x635044;

                if (std::abs(y - lid) < 3.5f)
                    return 0x694e42;

                if (y > lid + 3.5f && y < lid + 9.f)
                    tone = 0xc69377;
            }

            // Very subtle closed-mouth smile.
            // The photo-coordinate Y axis points downward, so a smaller
            // Y value at both corners creates a slight upward smile.
            float lip = (x - 670) / 31.f;

            if (std::abs(lip) < 1) {
                float contour = 1 - lip * lip;

                // Only 3 pixels of upward curvature at the corners.
                float seam = 601.f - 3.f * lip * lip;

                // Keep the mouth closed, without visible teeth.
                if (std::abs(y - seam) < 2.8f)
                    return 0x946054;

                if (y > seam - 7.f * contour &&
                    y < seam + 9.f * contour)
                    return 0xc48a77;
            }

            return tone;
        }

        // Each painted cell is a solid column of voxels.
        // The head receives extra depth on the rear side only,
        // preserving the original front-facing appearance.
        Column makeColumn(
            Part part,
            float x,
            float y,
            float across,
            Color paint)
        {
            float curve =
                std::sqrt(std::max(.04f, 1.f - across * across));

            float center = 0;
            float radius = 1;
            float relief = 0;

            // Additional depth behind the head.
            float rearDepth = 0;

            Color material = 0x98aabc;

            switch (part) {

            case Part::Shirt:
                center = -47;
                radius = 91;
                break;

            case Part::Neck:
                center = -14;
                radius = 76;
                material = 0xb78c70;
                break;

            case Part::Sleeve:
                center = -43 +
                    std::clamp((y - 735) / 350.f, 0.f, 1.f) * 118;

                radius = 52;
                break;

            case Part::Forearm: {
                float wrist =
                    std::clamp(1.f - std::abs(x - 649) / 317.f, 0.f, 1.f);

                center = 65 + 79 * wrist;
                radius = 43;
                break;
            }

            case Part::Hands:
                center = 145;
                radius = 35;
                material = 0xb78b67;

                relief =
                    11 * gaussian(x, y, 622, 851, 20, 61)
                    + 9 * gaussian(x, y, 655, 800, 34, 21);
                break;

            case Part::Face:
                center = -7;
                radius = 94;

                // Add 24 units of rear depth without changing the front.
                rearDepth = 24;

                material = 0xbd8c6e;
                paint = facePaint(x, y);

                relief =
                    13 * gaussian(x, y, 665, 552, 27, 29)
                    + 5 * gaussian(x, y, 674, 526, 20, 47)
                    + 3 * gaussian(x, y, 665, 602, 37, 17);
                break;

            case Part::Hair: {
                float u = (x - 708) / 164;
                float v = (y - 405) / 136;

                curve =
                    std::sqrt(std::max(.06f, 1 - u * u - .53f * v * v));

                center = -3;
                radius = 125;

                // Add a little more volume to the back of the hair.
                rearDepth = 32;

                material = 0x302b2b;

                relief =
                    7 * gaussian(x, y, 609, 440, 49, 39);
                break;
            }
            }

            // Front surface remains unchanged.
            float front =
                step * std::round(
                    (center + radius * curve + relief) / step
                );

            // Only extend the rear surface to increase head volume.
            float back =
                step * std::round(
                    (center - (radius + rearDepth) * curve) / step
                );

            return {
                back,
                std::max(back + step,front),
                paint,
                material,
                true
            };
        }

        void rim(
            float x0, float y0,
            float x1, float y1,
            float nearZ, float farZ,
            float nx, float ny,
            Color ink,
            bool frontBevel = false)
        {
            if (farZ <= nearZ)
                return;

            color(ink);

            if (frontBevel)
                glNormal3f(.32f * nx, .32f * ny, .94f);
            else
                glNormal3f(nx, ny, 0);

            glVertex3f(x0, y0, nearZ);
            glVertex3f(x1, y1, nearZ);
            glVertex3f(x1, y1, farZ);
            glVertex3f(x0, y0, farZ);
        }

        void exposedEdge(
            const Column& cell,
            const Column& neighbor,
            float x0, float y0,
            float x1, float y1,
            float nx, float ny)
        {
            if (!neighbor.filled) {
                float seam =
                    std::max(cell.back, cell.front - step);

                rim(
                    x0, y0, x1, y1,
                    cell.back, seam,
                    nx, ny, cell.material
                );

                rim(
                    x0, y0, x1, y1,
                    seam, cell.front,
                    nx, ny, cell.paint, true
                );

                return;
            }

            rim(
                x0, y0, x1, y1,
                cell.back,
                std::min(cell.front, neighbor.back),
                nx, ny, cell.material
            );

            rim(
                x0, y0, x1, y1,
                std::max(cell.back, neighbor.front),
                cell.front,
                nx, ny, cell.paint, true
            );
        }

        void voxelLayer(const Pattern& pattern, Part part)
        {
            int stride = pattern.width + 2;

            std::vector<Column> grid(
                stride * (pattern.height + 2)
            );

            for (int row = 0; row < pattern.height; ++row) {

                const char* pixels = pattern.rows[row];

                int first = 0;
                int last = pattern.width - 1;

                while (first <= last && pixels[first] == ' ')
                    ++first;

                while (last >= first && pixels[last] == ' ')
                    --last;

                for (int col = first; col <= last; ++col) {

                    char symbol = pixels[col];

                    if (symbol == ' ')
                        continue;

                    int ink =
                        symbol <= '9'
                        ? symbol - '0'
                        : symbol - 'A' + 10;

                    float across =
                        (2.f * col - first - last) / (last - first + 1);

                    float x =
                        pattern.left + (col + .5f) * step;

                    float y =
                        pattern.top + (row + .5f) * step;

                    grid[(row + 1) * stride + col + 1] =
                        makeColumn(
                            part,
                            x,
                            y,
                            across,
                            pattern.colors[ink]
                        );
                }
            }

            glBegin(GL_QUADS);

            for (int row = 0; row < pattern.height; ++row) {

                for (int col = 0; col < pattern.width; ++col) {

                    int i = (row + 1) * stride + col + 1;

                    const Column& cell = grid[i];

                    if (!cell.filled)
                        continue;

                    float x =
                        static_cast<float>(pattern.left + col * step);

                    float y =
                        static_cast<float>(pattern.top + row * step);

                    float right = x + step;
                    float bottom = y + step;

                    // Front surface.
                    color(cell.paint);
                    glNormal3f(0, 0, 1);

                    glVertex3f(x, y, cell.front);
                    glVertex3f(right, y, cell.front);
                    glVertex3f(right, bottom, cell.front);
                    glVertex3f(x, bottom, cell.front);

                    // Rear surface.
                    color(cell.material);
                    glNormal3f(0, 0, -1);

                    glVertex3f(x, y, cell.back);
                    glVertex3f(x, bottom, cell.back);
                    glVertex3f(right, bottom, cell.back);
                    glVertex3f(right, y, cell.back);

                    // Four exposed sides.
                    exposedEdge(
                        cell, grid[i - 1],
                        x, y, x, bottom, -1, 0
                    );

                    exposedEdge(
                        cell, grid[i + 1],
                        right, y, right, bottom, 1, 0
                    );

                    exposedEdge(
                        cell, grid[i - stride],
                        x, y, right, y, 0, -1
                    );

                    exposedEdge(
                        cell, grid[i + stride],
                        x, bottom, right, bottom, 0, 1
                    );
                }
            }

            glEnd();
        }

        void torso()
        {
            voxelLayer(portraitPixels::Shirt, Part::Shirt);
            voxelLayer(portraitPixels::Neck, Part::Neck);
            voxelLayer(portraitPixels::LeftSleeve, Part::Sleeve);
            voxelLayer(portraitPixels::RightSleeve, Part::Sleeve);
        }

        void claspedArms()
        {
            voxelLayer(portraitPixels::LeftForearm, Part::Forearm);
            voxelLayer(portraitPixels::RightForearm, Part::Forearm);
            voxelLayer(portraitPixels::Hands, Part::Hands);
        }

        void head()
        {
            voxelLayer(portraitPixels::Face, Part::Face);
            voxelLayer(portraitPixels::Hair, Part::Hair);
        }

    }

    void preparePortrait()
    {
        bodyList = art::compileModel(torso);
        sleevesList = art::compileModel(claspedArms);
        headList = art::compileModel(head);
    }

    void drawPortrait(float nodDegrees, float wristDegrees)
    {
        // Convert the photo's downward Y axis into the scene's upward Y axis.
        glPushMatrix();

        glRotatef(-referencePitch, 1, 0, 0);

        glScalef(
            1 / pixelsPerUnit,
            -1 / pixelsPerUnit,
            1 / pixelsPerUnit
        );

        glTranslatef(-640, -835, 0);

        glCallList(bodyList);

        glPushMatrix();

        glTranslatef(678, 1065, 80);
        glRotatef(-wristDegrees, 1, 0, 0);
        glTranslatef(-678, -1065, -80);

        glCallList(sleevesList);

        glPopMatrix();

        glTranslatef(697, 638, -12);
        glRotatef(-nodDegrees, 1, 0, 0);
        glTranslatef(-697, -638, 12);

        glCallList(headList);

        glPopMatrix();
    }

}