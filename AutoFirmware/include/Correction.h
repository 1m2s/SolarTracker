#ifndef CORRECTION_H
#define CORRECTION_H

float panelHeading(float sensorHeadingDeg);

float correctedAzimuth(float sunAzimuthDeg, float panelHeadingDeg);

#endif