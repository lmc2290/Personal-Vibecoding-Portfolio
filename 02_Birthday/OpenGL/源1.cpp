#include "Scene/Renderer.h"
#include <algorithm>
#include <cmath>
#include <cstdlib>

// Main program: window, keyboard and mouse controls.
namespace {

    using namespace birthday;

    int windowWidth = 720;
    int windowHeight = 880;

    Shot currentShot = overview();
    CandleState candle;

    bool playing = true;
    float tourTime = 0;
    float previousTime = 0;

    // Mouse control
    bool dragging = false;
    int lastMouseX = 0;
    int lastMouseY = 0;

    // Get elapsed time in seconds
    float seconds()
    {
        return glutGet(GLUT_ELAPSED_TIME) * 0.001f;
    }

    // Keep yaw within 0~360 degrees
    void normalizeYaw()
    {
        currentShot.yaw = std::fmod(currentShot.yaw, 360.0f);

        if (currentShot.yaw < 0.0f)
            currentShot.yaw += 360.0f;
    }

    // Render scene
    void display()
    {
        renderFrame(
            windowWidth,
            windowHeight,
            currentShot,
            poseAt(seconds(), candle)
        );

        glutSwapBuffers();
    }

    // Handle window resizing
    void resize(int width, int height)
    {
        windowWidth = std::max(1, width);
        windowHeight = std::max(1, height);

        glutPostRedisplay();
    }

    // Automatic camera animation
    void tick(int)
    {
        float now = seconds();

        if (playing)
        {
            tourTime += now - previousTime;
            currentShot = tourShot(tourTime);
        }

        previousTime = now;

        glutPostRedisplay();
        glutTimerFunc(33, tick, 0);
    }

    // Keyboard controls
    void keyboard(unsigned char key, int, int)
    {
        switch (key)
        {
        case ' ':
            playing = !playing;

            if (playing)
                tourTime = 0;

            previousTime = seconds();
            break;

        case 'r':
        case 'R':
            playing = false;
            dragging = false;
            tourTime = 0;
            currentShot = overview();
            break;

        case 'c':
        case 'C':
            toggleCandle(candle, seconds());
            break;

        case 27:
            std::exit(0);
        }

        glutPostRedisplay();
    }

    // Arrow key controls
    void arrow(int key, int, int)
    {
        switch (key)
        {
        case GLUT_KEY_LEFT:
            currentShot.yaw -= 4.0f;
            break;

        case GLUT_KEY_RIGHT:
            currentShot.yaw += 4.0f;
            break;

        case GLUT_KEY_UP:
            currentShot.distance -= 0.7f;
            break;

        case GLUT_KEY_DOWN:
            currentShot.distance += 0.7f;
            break;

        default:
            return;
        }

        playing = false;

        normalizeYaw();

        currentShot.distance =
            std::clamp(currentShot.distance, 7.6f, 23.0f);

        glutPostRedisplay();
    }

    // Mouse button control
    void mouseButton(int button, int state, int x, int y)
    {
        if (button != GLUT_LEFT_BUTTON)
            return;

        if (state == GLUT_DOWN)
        {
            dragging = true;

            // Stop automatic camera animation
            playing = false;

            lastMouseX = x;
            lastMouseY = y;
        }
        else if (state == GLUT_UP)
        {
            dragging = false;
        }
    }

    // Mouse movement: 360-degree camera rotation
    void mouseMove(int x, int y)
    {
        if (!dragging)
            return;

        int dx = x - lastMouseX;
        int dy = y - lastMouseY;

        // Horizontal rotation
        currentShot.yaw += dx * 0.5f;

        // Vertical rotation
        currentShot.pitch -= dy * 0.35f;

        // Prevent camera flipping
        currentShot.pitch =
            std::clamp(currentShot.pitch, -78.0f, 78.0f);

        // Allow continuous 360-degree rotation
        normalizeYaw();

        lastMouseX = x;
        lastMouseY = y;

        glutPostRedisplay();
    }

}

// Program entry
int main(int argc, char** argv)
{
    glutInit(&argc, argv);

    glutInitDisplayMode(
        GLUT_RGB |
        GLUT_DEPTH |
        GLUT_DOUBLE
    );

    windowHeight =
        std::clamp(glutGet(GLUT_SCREEN_HEIGHT) - 130, 420, 900);

    windowWidth =
        static_cast<int>(windowHeight * 0.84f);

    glutInitWindowSize(windowWidth, windowHeight);

    glutCreateWindow("CHU | Birthday Wish");

    birthday::prepareScene();

    previousTime = seconds();

    // Register callbacks
    glutDisplayFunc(display);
    glutReshapeFunc(resize);

    glutKeyboardFunc(keyboard);
    glutSpecialFunc(arrow);

    // Register mouse callbacks
    glutMouseFunc(mouseButton);
    glutMotionFunc(mouseMove);

    glutTimerFunc(33, tick, 0);

    glutMainLoop();

    return 0;
}