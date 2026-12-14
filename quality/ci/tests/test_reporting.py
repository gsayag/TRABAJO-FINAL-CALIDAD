"""Synthetic parser/control tests; these are not Android application metrics."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]


def module(name):
    spec = importlib.util.spec_from_file_location(name, BASE / (name + '.py'))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


coverage = module('coverage')
summary = module('summary')


class ReportingControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.policy = dict(criticalViewPackages=['finance', 'storage'],
                           thresholdsBeforeMeasurement=dict(criticalLineCoverage=80))

    def tearDown(self):
        self.temp.cleanup()

    def report(self, covered, missed, storage=True):
        line = f'<counter type="LINE" covered="{covered}" missed="{missed}"/>'
        text = '<report><package name="finance">' + line + '</package>'
        if storage:
            text += '<package name="storage">' + line + '</package>'
        path = self.root / 'coverage.xml'
        path.write_text(text + line + '</report>', encoding='utf-8')
        return path

    def test_coverage_below_target_fails_without_rounding_up(self):
        self.assertFalse(coverage.measure(self.report(799, 201), self.policy)['passed'])

    def test_exact_target_is_accepted_with_real_denominator(self):
        result = coverage.measure(self.report(80, 20), self.policy)
        self.assertTrue(result['passed'])
        self.assertEqual(200, result['critical']['LINE']['total'])

    def test_missing_critical_package_cannot_shrink_scope(self):
        with self.assertRaises(ValueError):
            coverage.measure(self.report(100, 0, storage=False), self.policy)

    def test_zero_denominator_is_not_zero_percent_measurement(self):
        with self.assertRaises(ValueError):
            coverage.measure(self.report(0, 0), self.policy)

    def test_nested_junit_counts_failures_and_skips_once(self):
        (self.root / 'TEST-fixture.xml').write_text('''<testsuites tests="3"><testsuite>
          <testcase/><testcase><failure/></testcase><testcase><skipped/></testcase>
          </testsuite></testsuites>''', encoding='utf-8')
        result = summary.junit(self.root)
        self.assertEqual(dict(state='MEDIDO', executed=3, passed=1, failed=1, skipped=1), result)

    def test_incomplete_junit_cannot_be_reported_as_passed(self):
        (self.root / 'TEST-fixture.xml').write_text('<testsuite tests="2"><testcase/></testsuite>', encoding='utf-8')
        with self.assertRaises(ValueError):
            summary.junit(self.root)

    def test_missing_report_is_explicitly_unmeasured(self):
        self.assertIn('sin reporte', summary.junit(self.root)['state'])


if __name__ == '__main__':
    unittest.main()
