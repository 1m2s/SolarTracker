#include <unity.h>
#include <math.h>
#include "Correction.h"

const float TOLERANCE_DEG = 0.001f;

void setUp(void) {}
void tearDown(void) {}

void test_panel_heading_adds_offset_and_declination(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 216.0f, panelHeading(40.1f));
}

void test_panel_heading_wraps_above_360(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 115.9f, panelHeading(300.0f));
}

void test_panel_heading_outdoor_position_2(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 296.5f, panelHeading(120.6f));
}

void test_example_250_and_30_gives_40(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 40.0f, correctedAzimuth(250.0f, 30.0f));
}

void test_panel_south_gives_sun_angle(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG,  50.0f, correctedAzimuth( 50.0f, 180.0f));
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 180.0f, correctedAzimuth(180.0f, 180.0f));
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 310.0f, correctedAzimuth(310.0f, 180.0f));
}

void test_south_target_panel_at_30_gives_330(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 330.0f, correctedAzimuth(180.0f, 30.0f));
}

void test_south_target_panel_at_200_gives_160(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 160.0f, correctedAzimuth(180.0f, 200.0f));
}

void test_south_target_safe_range_edges(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG,  50.0f, correctedAzimuth(180.0f, 310.0f));
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 310.0f, correctedAzimuth(180.0f,  50.0f));
}

void test_south_target_outdoor_position_2(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 63.5f, correctedAzimuth(180.0f, panelHeading(120.6f)));
}

void test_wraps_below_zero(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 290.0f, correctedAzimuth(50.0f, 300.0f));
}

void test_wraps_above_360(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 70.0f, correctedAzimuth(310.0f, 60.0f));
}

void test_exactly_360_becomes_0(void)
{
    TEST_ASSERT_FLOAT_WITHIN(TOLERANCE_DEG, 0.0f, correctedAzimuth(180.0f, 0.0f));
}

void test_result_always_0_to_below_360(void)
{
    for (int sunDeg = 0; sunDeg <= 360; sunDeg += 5) {
        for (int panelDeg = 0; panelDeg <= 360; panelDeg += 5) {
            float resultDeg = correctedAzimuth((float)sunDeg, (float)panelDeg);
            TEST_ASSERT_TRUE(resultDeg >= 0.0f);
            TEST_ASSERT_TRUE(resultDeg < 360.0f);
        }
    }
}

void test_nan_heading_gives_nan(void)
{
    TEST_ASSERT_TRUE(isnan(panelHeading(NAN)));
    TEST_ASSERT_TRUE(isnan(correctedAzimuth(200.0f, NAN)));
}

int runAllTests(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_panel_heading_adds_offset_and_declination);
    RUN_TEST(test_panel_heading_wraps_above_360);
    RUN_TEST(test_panel_heading_outdoor_position_2);
    RUN_TEST(test_example_250_and_30_gives_40);
    RUN_TEST(test_panel_south_gives_sun_angle);
    RUN_TEST(test_south_target_panel_at_30_gives_330);
    RUN_TEST(test_south_target_panel_at_200_gives_160);
    RUN_TEST(test_south_target_safe_range_edges);
    RUN_TEST(test_south_target_outdoor_position_2);
    RUN_TEST(test_wraps_below_zero);
    RUN_TEST(test_wraps_above_360);
    RUN_TEST(test_exactly_360_becomes_0);
    RUN_TEST(test_result_always_0_to_below_360);
    RUN_TEST(test_nan_heading_gives_nan);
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