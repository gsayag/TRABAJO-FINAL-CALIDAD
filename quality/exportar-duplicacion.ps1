[CmdletBinding()]
param([string]$OutputRoot=(Join-Path $PSScriptRoot '../SonarQube_Fase_04/12_Optimizacion_Final/duplicacion_api'))
$ErrorActionPreference='Stop'
if ([string]::IsNullOrWhiteSpace($env:SONAR_TOKEN)) { throw 'SONAR_TOKEN no disponible en esta sesión.' }
$server=if($env:SONAR_HOST_URL){$env:SONAR_HOST_URL.TrimEnd('/')}else{'http://localhost:9000'}
$run=Join-Path $OutputRoot ([DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ'))
New-Item -ItemType Directory -Path $run -Force | Out-Null
$headers=@{Authorization=('Bearer '+$env:SONAR_TOKEN)}
try {
 $tree=Invoke-RestMethod -Uri ($server+'/api/measures/component_tree?component=fuga-improved&metricKeys=duplicated_lines,duplicated_blocks,duplicated_lines_density&qualifiers=FIL&ps=500') -Headers $headers
 $tree | ConvertTo-Json -Depth 100 | Set-Content (Join-Path $run 'component_tree.json') -Encoding UTF8
 foreach($file in $tree.components) {
  if(@($file.measures | Where-Object { $_.metric -eq 'duplicated_lines' -and [double]$_.value -gt 0 }).Count -eq 0){continue}
  $key=[Uri]::EscapeDataString($file.key)
  $data=Invoke-RestMethod -Uri ($server+'/api/duplications/show?key='+$key) -Headers $headers
  $name=($file.path -replace '[^A-Za-z0-9_.-]','_')+'.json'
  $data | ConvertTo-Json -Depth 100 | Set-Content (Join-Path $run $name) -Encoding UTF8
 }
 Write-Host ('Detalles de duplicación conservados en '+$run)
} finally { $headers.Clear() }
