[CmdletBinding()]
param(
 [string]$ProjectPath=(Join-Path $PSScriptRoot '../../FUGA_BASELINE'),
 [string]$OutputRoot=(Join-Path $PSScriptRoot '../SonarQube_Fase_04/03_Baseline'),
 [switch]$PromptForToken
)
. (Join-Path $PSScriptRoot 'common.ps1')
try { Invoke-FugaAnalysis $ProjectPath 'fuga-baseline' 'FUGA-BASELINE' 'Baseline' $OutputRoot -PromptForToken:$PromptForToken; $global:LASTEXITCODE=0 } catch { $global:LASTEXITCODE=1; throw }
