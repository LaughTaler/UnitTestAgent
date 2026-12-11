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
TEST(LcSignedCompareTest, EqEqualTrue) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_EQ;
    const uint8 Result = LC_SignedCompare(0, 42, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S2
TEST(LcSignedCompareTest, EqUnequalFalse) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_EQ;
    const uint8 Result = LC_SignedCompare(0, 42, 43);
    EXPECT_EQ(LC_WATCH_FALSE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S3
TEST(LcSignedCompareTest, NeUnequalTrue) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_NE;
    const uint8 Result = LC_SignedCompare(0, 42, 43);
    EXPECT_EQ(LC_WATCH_TRUE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S4
TEST(LcSignedCompareTest, NeEqualFalse) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_NE;
    const uint8 Result = LC_SignedCompare(0, 42, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S5
TEST(LcSignedCompareTest, GtGreaterTrue) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_GT;
    const uint8 Result = LC_SignedCompare(0, 43, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S6
TEST(LcSignedCompareTest, GtEqualFalse) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_GT;
    const uint8 Result = LC_SignedCompare(0, 42, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S7
TEST(LcSignedCompareTest, LtLessTrue) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_LT;
    const uint8 Result = LC_SignedCompare(0, 41, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S8
TEST(LcSignedCompareTest, LtEqualFalse) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_LT;
    const uint8 Result = LC_SignedCompare(0, 42, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S9
TEST(LcSignedCompareTest, GeGreaterTrue) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_GE;
    const uint8 Result = LC_SignedCompare(0, 43, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S10
TEST(LcSignedCompareTest, GeEqualTrue) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_GE;
    const uint8 Result = LC_SignedCompare(0, 42, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S11
TEST(LcSignedCompareTest, GeLessFalse) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_GE;
    const uint8 Result = LC_SignedCompare(0, 41, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S12
TEST(LcSignedCompareTest, LeLessTrue) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_LE;
    const uint8 Result = LC_SignedCompare(0, 41, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S13
TEST(LcSignedCompareTest, LeEqualTrue) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_LE;
    const uint8 Result = LC_SignedCompare(0, 42, 42);
    EXPECT_EQ(LC_WATCH_TRUE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S14
TEST(LcSignedCompareTest, LeGreaterFalse) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_LE;
    const uint8 Result = LC_SignedCompare(0, 43, 42);
    EXPECT_EQ(LC_WATCH_FALSE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S15
TEST(LcSignedCompareTest, GtExtremesTrue) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_GT;
    const uint8 Result = LC_SignedCompare(0, INT32_MAX, INT32_MIN);
    EXPECT_EQ(LC_WATCH_TRUE, (Result));
}

// Requirement: lc_FunctionalRequirements.csv:19
// Scenario: S16
TEST(LcSignedCompareTest, LtExtremesTrue) {
    LC_WDTEntry_t WdtEntry[1] = {};
    LC_OperData.WDTPtr = WdtEntry;
    LC_OperData.WDTPtr[0].OperatorID = LC_OPER_LT;
    const uint8 Result = LC_SignedCompare(0, INT32_MIN, INT32_MAX);
    EXPECT_EQ(LC_WATCH_TRUE, (Result));
}
