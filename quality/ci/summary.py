"""Generate local/GitHub summaries using actual reports, never fixed test counts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


def junit(folder):
    paths = list(Path(folder).rglob('TEST-*.xml')) if Path(folder).exists() else []
    if not paths:
        return dict(state='NO EJECUTADO / sin reporte')
    result = dict(state='MEDIDO', executed=0, passed=0, failed=0, skipped=0)
    for path in paths:
        root = ET.parse(path).getroot()
        cases = list(root.iter('testcase'))
        declared = root.get('tests')
        if declared is not None and int(declared) != len(cases):
            raise ValueError('JUnit report incomplete: ' + str(path))
        for case in cases:
            result['executed'] += 1
            if case.find('failure') is not None or case.find('error') is not None:
                result['failed'] += 1
            elif case.find('skipped') is not None:
                result['skipped'] += 1
            else:
                result['passed'] += 1
    return result


def lint(path):
    if not Path(path).exists():
        return dict(state='NO EJECUTADO / sin reporte')
    issues = ET.parse(path).getroot().findall('issue')
    return dict(state='MEDIDO', errors=sum(i.get('severity') in ['Fatal', 'Error'] for i in issues),
                warnings=sum(i.get('severity') == 'Warning' for i in issues))


def git_value(*args):
    process = subprocess.run(['git', *args], capture_output=True, text=True)
    return process.stdout.strip() if process.returncode == 0 else 'NO DISPONIBLE'


def safe_report(reader, path):
    try:
        return reader(path)
    except (OSError, ValueError, ET.ParseError) as error:
        return dict(state='INCOMPLETO / ERROR DE REPORTE', reason=str(error))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['unit', 'instrumented'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    data = dict(platform='GitHub Actions' if os.environ.get('GITHUB_ACTIONS') == 'true' else 'LOCAL',
        commit=os.environ.get('GITHUB_SHA') or git_value('rev-parse', 'HEAD'),
        branch=os.environ.get('GITHUB_REF_NAME') or git_value('branch', '--show-current'),
        scope=args.mode, instrumentationScope=os.environ.get('FUGA_TEST_SCOPE', 'NO EJECUTADO'),
        steps={key: os.environ.get('FUGA_' + key.upper() + '_STATUS', 'NO INFORMADO')
               for key in ['build', 'tests', 'lint', 'coverage', 'critical']},
        unit=safe_report(junit, 'app/build/test-results/testDebugUnitTest'),
        lint=safe_report(lint, 'app/build/reports/lint-results-debug.xml'))
    if args.mode == 'instrumented':
        data['instrumented'] = safe_report(junit, 'app/build/outputs/androidTest-results')
    coverage_file = args.output / 'coverage.json'
    data['coverage'] = json.loads(coverage_file.read_text(encoding='utf-8')) if coverage_file.exists() else dict(state='NO MEDIDO')
    data['apk'] = [dict(file=str(p), bytes=p.stat().st_size,
                       sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                   for p in Path('app/build/outputs/apk/debug').glob('*.apk')]
    (args.output / 'summary.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
    lines = ['# FUGA - Resumen de calidad', '', f"Entorno: {data['platform']}",
             f"Commit: `{data['commit']}`", f"Rama: `{data['branch']}`", '',
             '| Actividad | Resultado del paso |', '|---|---|']
    lines += [f'| {key} | {value} |' for key, value in data['steps'].items()]
    for key in ['unit', 'instrumented', 'lint']:
        if key in data:
            lines += ['', f'{key}: ' + json.dumps(data[key], ensure_ascii=False)]
    coverage = data['coverage']
    if coverage.get('state') == 'MEDIDO':
        lines += ['', 'Cobertura ' + coverage['scope'] + ' (no intercambiable con otros alcances):',
            f"- Líneas generales: {coverage['general']['LINE']['covered']}/{coverage['general']['LINE']['total']} ({coverage['general']['LINE']['percent']:.2f} %)",
            f"- Líneas críticas: {coverage['critical']['LINE']['covered']}/{coverage['critical']['LINE']['total']} ({coverage['critical']['LINE']['percent']:.2f} %)",
            f"- Meta crítica: {coverage['criticalLineThreshold']} %; cumple: {coverage['passed']}"]
    else:
        lines += ['', 'Cobertura: NO MEDIDA.']
    lines += ['', 'APK disponibles para publicación: ' + json.dumps(data['apk']), '',
        'Los reportes y logs disponibles se conservan incluso con fallos. La publicación se informa por separado.',
        'SonarQube local no es accesible desde este runner: no se ejecuta ni se hereda su Quality Gate.',
        'Un job unitario no valida Compose; una ejecución focalizada no acredita la suite instrumentada completa.',
        'API del emulador CI: 35; compileSdk/targetSdk: 37. Otras API y usabilidad humana no evaluadas.']
    text = '\n'.join(lines) + '\n'
    (args.output / 'summary.md').write_text(text, encoding='utf-8')
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as stream:
            stream.write(text)
    print(text)


if __name__ == '__main__':
    main()
