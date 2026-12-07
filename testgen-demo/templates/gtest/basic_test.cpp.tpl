#include <gtest/gtest.h>
$project_headers

// Add this file to a test target linked to the production implementation.
// The build can supply its test entry point via gtest_main.

// A case prepares its own state, calls real code, and checks observable results.
// Use only project headers and dependency controls supported by the inputs.
// If a C header lacks its own C++ linkage guard, include it under extern "C".

$test_cases
@@CASE@@
// Requirement: $requirement
// Scenario: $scenario
TEST($suite, $name) {
$body
}
