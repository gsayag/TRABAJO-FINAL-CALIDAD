"""Review publication candidates without staging or printing secret values."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
FORBIDDEN = {'.idea', '.gradle', '.quality-snapshots', '.scannerwork', 'build', 'ci-results',
             'SonarQube_Fase_04', 'Fase_04', 'Fase_05', 'evaluacion_inicial_Fase_03', '__pycache__'}
REQUIRED = ['.github/workflows/android-ci.yml', 'quality/sonar-target.properties',
            'quality/new-code-reference.json', 'quality/measurement-policy.json',
            'gradle/verification-metadata.xml', 'gradle/wrapper/gradle-wrapper.jar',
            'gradle/wrapper/gradle-wrapper.properties', 'gradlew', 'settings.gradle.kts']
SECRET_PATTERNS = [
    rb'\bgh[pousr]_[A-Za-z0-9]{30,}\b', rb'\bgithub_pat_[A-Za-z0-9_]{40,}\b',
    rb'\bsq[up]_[A-Za-z0-9]{30,}\b', rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
    rb'(?mi)^\s*(?:sonar\.token|sonar\.login|password)\s*[=:]\s*[^\s#]+']


def audit():
    result = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'],
                            cwd=ROOT, capture_output=True, check=True)
    names = sorted(set(result.stdout.decode('utf-8').strip('\0').split('\0')))
    findings, rows = [], []
    for name in names:
        path = ROOT / name
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            findings.append(dict(file=name, reason='Symlink or path outside checkout'))
            continue
        if not path.is_file():
            findings.append(dict(file=name, reason='Missing publication candidate'))
            continue
        if FORBIDDEN.intersection(Path(name).parts) or path.suffix.lower() in ['.apk', '.aab', '.ec', '.exec', '.jks', '.keystore'] or path.name == 'local.properties':
            findings.append(dict(file=name, reason='Local/generated/sensitive artifact'))
        data = path.read_bytes()
        if len(data) > 5 * 1024 * 1024:
            findings.append(dict(file=name, reason='File exceeds review size limit'))
        if any(re.search(pattern, data) for pattern in SECRET_PATTERNS):
            findings.append(dict(file=name, reason='Potential secret; value suppressed'))
        rows.append(dict(file=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
    for name in REQUIRED:
        if name not in names:
            findings.append(dict(file=name, reason='Required clean-checkout input missing'))
    return dict(passed=not findings, files=rows, findings=findings,
                limitation='Pattern review is not proof that all possible secrets are absent')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--snapshot', type=Path)
    args = parser.parse_args()
    data = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2), encoding='utf-8')
    if not data['passed']:
        print(json.dumps(data['findings']))
        return 1
    if args.snapshot:
        target = args.snapshot.resolve()
        parent = ROOT / '.quality-snapshots'
        if not target.is_relative_to(parent) or target == parent or target.exists():
            raise ValueError('Snapshot must be a new child of .quality-snapshots; nothing overwritten')
        target.mkdir(parents=True)
        for row in data['files']:
            destination = target / row['file']
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / row['file'], destination)
        print('Materialized candidates without .git, local.properties or previous build state:', target)
    print(f"Publication candidates reviewed: {len(data['files'])}; findings: {len(data['findings'])}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
