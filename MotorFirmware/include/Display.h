#ifndef DISPLAY_H
#define DISPLAY_H

#include <stdint.h>
#include <LedControl.h>

const uint8_t PIN_DISPLAY_DATA  = 10u;
const uint8_t PIN_DISPLAY_CLOCK = 12u;
const uint8_t PIN_DISPLAY_LOAD  = 11u;

void showVoltage(LedControl &lc, int U);
void showPower(LedControl &lc, int P);
void wakeDisplay(LedControl &lc);

#endif