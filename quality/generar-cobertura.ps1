[CmdletBinding()]
param(
 [string]$ProjectPath=(Join-Path $PSScriptRoot '..'),
 [string]$OutputRoot=(Join-Path $PSScriptRoot '../SonarQube_Fase_04/05_JaCoCo'),
 [string]$Stage='unit'
)
. (Join-Path $PSScriptRoot 'common.ps1')
try {
$root=(Resolve-Path -LiteralPath $ProjectPath).Path
$run=New-EvidenceRun $OutputRoot $Stage
Get-SourceIdentity $root | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $run 'source_identity.json') -Encoding UTF8
Invoke-RecordedGradle $root @(':app:assembleDebug',':app:testDebugUnitTest',':app:createDebugUnitTestCoverageReport') $run
$xml=Join-Path $root 'app/build/reports/coverage/test/debug/report.xml'
if(!(Test-Path $xml)){throw 'No existe el XML JaCoCo esperado.'}
[xml]$coverage=[IO.File]::ReadAllText($xml)
$instruction=$coverage.SelectSingleNode('/report/counter[@type="INSTRUCTION"]')
if(!$instruction -or ([long]$instruction.GetAttribute('covered')+[long]$instruction.GetAttribute('missed')) -le 0){throw 'Reporte sin denominador valido; cobertura NO MEDIDA.'}
& python (Join-Path $PSScriptRoot 'archive_reports.py') $root (Join-Path $run 'reports')
if($LASTEXITCODE -ne 0){throw 'Fallo al preservar reportes.'}
Write-Host ('Cobertura preservada: '+$run)

$global:LASTEXITCODE=0
} catch { $global:LASTEXITCODE=1; throw }
