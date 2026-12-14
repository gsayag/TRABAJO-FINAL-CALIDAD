#!/usr/bin/env bash
set -euo pipefail
mkdir -p ci-results/instrumented
# Diagnostics may fail if the emulator crashes; the original test exit status is preserved.
trap 'adb logcat -d > ci-results/instrumented/logcat.txt 2>&1 || true' EXIT
args=()
case "${FUGA_TEST_SCOPE:?Select full or focused}" in
  full) ;;
  focused) args+=('-Pandroid.testInstrumentationRunnerArguments.class=com.example.myapplication.NewCodeCoverageTest') ;;
  *) printf 'Invalid instrumentation scope\n' >&2; exit 2 ;;
esac
bash gradlew :app:connectedDebugAndroidTest "${args[@]}" \
  --dependency-verification strict --no-configuration-cache --max-workers=2 --console=plain \
  2>&1 | tee ci-results/instrumented/tests.log
# Never generate a combined report after a failed instrumented run.
bash gradlew :app:testDebugUnitTest :app:fugaCombinedDebugCoverage \
  --dependency-verification strict --no-configuration-cache --max-workers=2 --console=plain \
  2>&1 | tee ci-results/instrumented/combined.log
python quality/ci/coverage.py --xml app/build/reports/coverage/combined/debug/report.xml \
  --scope combined --output ci-results/instrumented/coverage.json
