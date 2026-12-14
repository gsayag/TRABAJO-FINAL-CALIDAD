[CmdletBinding()]
param([string]$OutputRoot=(Join-Path $PSScriptRoot '../SonarQube_Fase_04/13_New_Code/api'))
. (Join-Path $PSScriptRoot 'common.ps1')
if(!$env:SONAR_TOKEN){throw 'Configure SONAR_TOKEN en esta PowerShell. No compartir credenciales.'}
$run=New-EvidenceRun $OutputRoot 'NewCode'
$keys='new_coverage,new_line_coverage,new_branch_coverage,new_lines_to_cover,new_uncovered_lines,new_conditions_to_cover,new_uncovered_conditions,new_lines'
[void](Invoke-SonarRead ('api/measures/component?component=fuga-improved&metricKeys='+$keys) $run 'new_measures')
[void](Invoke-SonarRead 'api/qualitygates/project_status?projectKey=fuga-improved' $run 'quality_gate_status')
[void](Invoke-SonarRead 'api/project_analyses/search?project=fuga-improved&ps=100' $run 'analysis_history')
[void](Invoke-SonarRead 'api/new_code_periods/show?project=fuga-improved' $run 'new_code_definition')
$tree=Invoke-SonarRead ('api/measures/component_tree?component=fuga-improved&qualifiers=FIL&ps=500&metricKeys='+$keys) $run 'new_files'
foreach($file in $tree.components){
 $key=[uri]::EscapeDataString($file.key)
 $name=($file.path -replace '[^A-Za-z0-9_.-]','_')
 [void](Invoke-SonarRead ('api/sources/lines?key='+$key+'&from=1&to=500') $run ('source_'+$name) -Optional)
}
Write-Host ('Exportacion de solo lectura: '+$run)
