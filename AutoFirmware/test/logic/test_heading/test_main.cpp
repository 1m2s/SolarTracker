#include <unity.h>
#include <math.h>
#include "Heading.h"

const float RAD_PER_DEG = (float)M_PI / 180.0f;

void setUp(void) {}
void tearDown(void) {}

float headingDiff(float firstHeadingDeg, float secondHeadingDeg)
{
    float differenceDeg = fmodf(fabsf(firstHeadingDeg - secondHeadingDeg), 360.0f);
    return differenceDeg > 180.0f ? 360.0f - differenceDeg : differenceDeg;
}

void test_four_directions(void)
{
    TEST_ASSERT_FLOAT_WITHIN(0.01f,   0.0f, compassHeading( 1,  0));
    TEST_ASSERT_FLOAT_WITHIN(0.01f,  90.0f, compassHeading( 0, -1));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 180.0f, compassHeading(-1,  0));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 270.0f, compassHeading( 0,  1));
}

void test_full_turn(void)
{
    for (int turnDeg = 0; turnDeg < 360; turnDeg++) {
        float magX       =  cosf(turnDeg * RAD_PER_DEG);
        float magY       = -sinf(turnDeg * RAD_PER_DEG);
        float headingDeg = compassHeading(magX, magY);
        TEST_ASSERT_TRUE(headingDeg >= 0.0f && headingDeg < 360.0f);
        TEST_ASSERT_TRUE(headingDiff(headingDeg, (float)turnDeg) < 0.01f);
    }
}

void test_field_strength_does_not_change_the_heading(void)
{
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 135.0f, compassHeading(-1.0f,  -1.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 135.0f, compassHeading(-38.0f, -38.0f));
}

void test_zero_field_gives_zero(void)
{
    float headingDeg = compassHeading(0.0f, 0.0f);
    TEST_ASSERT_FALSE(isnan(headingDeg));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, headingDeg);
}

float rawHeading(int16_t magRawX, int16_t magRawY)
{
    float magX, magY, magZ;
    magCalibrated(magRawX, magRawY, 0, magX, magY, magZ);
    return compassHeading(magX, magY);
}

float rawRadius(int16_t magRawX, int16_t magRawY)
{
    float magX, magY, magZ;
    magCalibrated(magRawX, magRawY, 0, magX, magY, magZ);
    return sqrtf(magX * magX + magY * magY);
}

void test_centre_goes_to_zero(void)
{
    float magX, magY, magZ;
    magCalibrated(20, 183, 0, magX, magY, magZ);
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 0.0f, magX);
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 0.0f, magY);
}

void test_z_unchanged(void)
{
    float magX, magY, magZ;
    magCalibrated(0, 0, 0, magX, magY, magZ);
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 28.0f, magZ);
    magCalibrated(0, 0, -4096, magX, magY, magZ);
    TEST_ASSERT_FLOAT_WITHIN(0.001f, -1172.0f, magZ);
}

void test_real_half_turn(void)
{
    TEST_ASSERT_TRUE(headingDiff(rawHeading(-31, 91), rawHeading(67, 277)) > 175.0f);
}

void test_heading_of_the_outdoor_reading(void)
{
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 116.8f, rawHeading(-23, 85));
}

void test_real_points_on_a_circle(void)
{
    const int16_t points[6][2] = { {-31, 91}, {67, 277}, {-120, 257}, {-24, 87}, {70, 274}, {-23, 85} };
    float radiusMin = 1e9f, radiusMax = 0;
    for (int pointIndex = 0; pointIndex < 6; pointIndex++) {
        float radius = rawRadius(points[pointIndex][0], points[pointIndex][1]);
        if (radius < radiusMin) radiusMin = radius;
        if (radius > radiusMax) radiusMax = radius;
    }
    TEST_ASSERT_TRUE((radiusMax - radiusMin) / radiusMin < 0.10f);
}

void test_field_strength(void)
{
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 5.0f, fieldStrength(3.0f, 4.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 5.0f, fieldStrength(-3.0f, -4.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.0f, fieldStrength(0.0f, 0.0f));
}

void test_field_strength_of_the_outdoor_reading(void)
{
    float magX, magY, magZ;
    magCalibrated(-23, 85, 116, magX, magY, magZ);
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 38.1f, fieldStrength(magX, magY));
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 62.0f, magZ);
}

int runAllTests(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_four_directions);
    RUN_TEST(test_full_turn);
    RUN_TEST(test_field_strength_does_not_change_the_heading);
    RUN_TEST(test_zero_field_gives_zero);
    RUN_TEST(test_centre_goes_to_zero);
    RUN_TEST(test_z_unchanged);
    RUN_TEST(test_real_half_turn);
    RUN_TEST(test_heading_of_the_outdoor_reading);
    RUN_TEST(test_real_points_on_a_circle);
    RUN_TEST(test_field_strength);
    RUN_TEST(test_field_strength_of_the_outdoor_reading);
    return UNITY_END();
}

#ifdef ARDUINO
#include <Arduino.h>
void setup()
{
    delay(2000);
    runAllTests();
}
void loop() {}
#else
int main(void)
{
    return runAllTests();
}
#endif