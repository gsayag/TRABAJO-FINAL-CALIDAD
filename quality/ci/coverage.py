"""Measure complete critical packages from real JaCoCo XML; no source exclusions."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def counters(node):
    result = {}
    for counter in node.findall('counter'):
        covered, missed = int(counter.get('covered')), int(counter.get('missed'))
        if covered < 0 or missed < 0:
            raise ValueError('Invalid negative coverage counters')
        total = covered + missed
        result[counter.get('type')] = dict(covered=covered, missed=missed, total=total,
            percent=100 * covered / total if total else None)
    return result


def measure(xml, policy):
    report = ET.parse(xml).getroot()
    packages = {p.get('name'): p for p in report.findall('package')}
    required = policy['criticalViewPackages']
    if not required or any(p not in packages for p in required):
        raise ValueError('Critical package missing; coverage is not measurable for the agreed scope')
    critical = {}
    for name in required:
        values = counters(packages[name])
        if not values.get('LINE', {}).get('total'):
            raise ValueError('Critical package has no line denominator: ' + name)
        for kind, value in values.items():
            entry = critical.setdefault(kind, dict(covered=0, missed=0, total=0))
            for key in entry:
                entry[key] += value[key]
    for value in critical.values():
        value['percent'] = 100 * value['covered'] / value['total'] if value['total'] else None
    threshold = policy['thresholdsBeforeMeasurement']['criticalLineCoverage']
    if threshold != 80:
        raise ValueError('Academic policy changed: review required before changing the 80% target')
    return dict(general=counters(report), critical=critical, criticalPackages=required,
        criticalLineThreshold=threshold, passed=critical['LINE']['percent'] >= threshold)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--xml', required=True, type=Path)
    parser.add_argument('--policy', type=Path, default=Path('quality/measurement-policy.json'))
    parser.add_argument('--scope', required=True, choices=['unit', 'combined'])
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        data = measure(args.xml, json.loads(args.policy.read_text(encoding='utf-8-sig')))
        data.update(scope=args.scope, xml=str(args.xml), state='MEDIDO')
    except (OSError, ValueError, ET.ParseError) as error:
        data = dict(scope=args.scope, state='NO MEDIDO', passed=False, reason=str(error))
    args.output.write_text(json.dumps(data, indent=2), encoding='utf-8')
    print(json.dumps(data))
    return 0 if data['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
