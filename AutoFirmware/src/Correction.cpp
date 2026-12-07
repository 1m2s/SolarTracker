#include "Correction.h"
#include "config/Calibration.h"
#include <math.h>

static const float FULL_TURN_DEG = 360.0f;
static const float HALF_TURN_DEG = 180.0f;

static float wrapDeg(float angleDeg)
{
    float wrappedDeg = fmodf(angleDeg, FULL_TURN_DEG);
    if (wrappedDeg < 0.0f) {
        wrappedDeg += FULL_TURN_DEG;
    }
    if (wrappedDeg >= FULL_TURN_DEG) {
        wrappedDeg = 0.0f;
    }
    return wrappedDeg;
}

float panelHeading(float sensorHeadingDeg)
{
    return wrapDeg(sensorHeadingDeg + IMU_TO_PANEL_DEG + MAG_DECLINATION_DEG);
}

float correctedAzimuth(float sunAzimuthDeg, float panelHeadingDeg)
{
    return wrapDeg(sunAzimuthDeg - panelHeadingDeg + HALF_TURN_DEG);
}
