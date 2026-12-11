#include <gtest/gtest.h>
extern "C" {
#include "lc_app.h"
}
extern "C" {
#include "lc_watch.h"
}

// Add this file to a test target linked to the production implementation.
// The build can supply its test entry point via gtest_main.

// A case prepares its own state, calls real code, and checks observable results.
// Use only project headers and dependency controls supported by the inputs.
// If a C header lacks its own C++ linkage guard, include it under extern "C".

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S1
TEST(LcSignedCompare, EqEqualTrue) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_EQ;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 42, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S2
TEST(LcSignedCompare, EqUnequalFalse) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_EQ;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 41, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S3
TEST(LcSignedCompare, NeUnequalTrue) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_NE;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 41, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S4
TEST(LcSignedCompare, NeEqualFalse) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_NE;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 42, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S5
TEST(LcSignedCompare, GtGreaterTrue) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_GT;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 43, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S6
TEST(LcSignedCompare, GtEqualFalse) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_GT;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 42, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S7
TEST(LcSignedCompare, GeEqualTrue) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_GE;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 42, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S8
TEST(LcSignedCompare, GeLessFalse) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_GE;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 41, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S9
TEST(LcSignedCompare, LtLessTrue) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_LT;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 41, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S10
TEST(LcSignedCompare, LtEqualFalse) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_LT;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 42, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S11
TEST(LcSignedCompare, LeEqualTrue) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_LE;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 42, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S12
TEST(LcSignedCompare, LeGreaterFalse) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_LE;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 43, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S13
TEST(LcSignedCompare, LtExtremesTrue) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_LT;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, (-2147483647 - 1), 2147483647);
    EXPECT_EQ(LC_WATCH_TRUE, (actual));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S14
TEST(LcSignedCompare, GtExtremesTrue) {
    LC_WDTEntry_t wdt_entry = {};
    wdt_entry.OperatorID = LC_OPER_GT;
    LC_OperData.WDTPtr = &wdt_entry;
    const uint8 actual = LC_SignedCompare(0U, 2147483647, (-2147483647 - 1));
    EXPECT_EQ(LC_WATCH_TRUE, (actual));
}
