#include "Display.h"

const int LAST_DIGIT = 7;
const int BRIGHTNESS = 15;

const uint8_t REG_DECODE_MODE  = 0x09u;
const uint8_t REG_DISPLAY_TEST = 0x0Fu;
const uint8_t DECODE_OFF       = 0x00u;
const uint8_t DISPLAY_TEST_OFF = 0x00u;

static void writeDisplayRegister(uint8_t registerAddr, uint8_t value)
{
    digitalWrite(PIN_DISPLAY_LOAD, LOW);
    shiftOut(PIN_DISPLAY_DATA, PIN_DISPLAY_CLOCK, MSBFIRST, registerAddr);
    shiftOut(PIN_DISPLAY_DATA, PIN_DISPLAY_CLOCK, MSBFIRST, value);
    digitalWrite(PIN_DISPLAY_LOAD, HIGH);
}

void showVoltage(LedControl &lc, int U)
{
    if (U < -999 || U > 999) {
        return;
    }
    if (U < 0) {
        U = -U;
    }
    int ones = U % 10;
    int tens = (U / 10) % 10;

    lc.setLed(0, 7, 2, true);
    lc.setLed(0, 7, 3, true);
    lc.setLed(0, 7, 4, true);
    lc.setLed(0, 7, 5, true);
    lc.setLed(0, 7, 6, true);
    lc.setLed(0, 6, 4, true);
    lc.setLed(0, 6, 7, true);

    lc.setDigit(0, 5, (byte)tens, false);
    lc.setDigit(0, 4, (byte)ones, false);
}

void showPower(LedControl &lc, int P)
{
    if (P < -999 || P > 999) {
        return;
    }
    if (P < 0) {
        P = -P;
    }
    int ones = P % 10;
    int tens = (P / 10) % 10;

    lc.setChar(0, 3, 'P', false);
    lc.setLed(0, 2, 4, true);
    lc.setLed(0, 2, 7, true);

    lc.setDigit(0, 1, (byte)tens, false);
    lc.setDigit(0, 0, (byte)ones, false);
}

void wakeDisplay(LedControl &lc)
{
    writeDisplayRegister(REG_DISPLAY_TEST, DISPLAY_TEST_OFF);
    writeDisplayRegister(REG_DECODE_MODE, DECODE_OFF);
    lc.setScanLimit(0, LAST_DIGIT);
    lc.setIntensity(0, BRIGHTNESS);
    lc.shutdown(0, false);
}