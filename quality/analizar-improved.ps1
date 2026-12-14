[CmdletBinding()]
param(
 [string]$ProjectPath=(Join-Path $PSScriptRoot '..'),
 [string]$OutputRoot=(Join-Path $PSScriptRoot '../SonarQube_Fase_04/09_Improved_Final'),
 [ValidateSet('Prompt02','Prompt03')][string]$Stage='Prompt03',
 [string]$AnalysisVersion='improved-prompt03-770ff653eab3',
 [switch]$CombinedCoverage,
 [switch]$PromptForToken
)
. (Join-Path $PSScriptRoot 'common.ps1')
try { Invoke-FugaAnalysis $ProjectPath 'fuga-improved' 'FUGA-IMPROVED' $Stage $OutputRoot -AnalysisVersion $AnalysisVersion -CombinedCoverage:$CombinedCoverage -PromptForToken:$PromptForToken; $global:LASTEXITCODE=0 } catch { $global:LASTEXITCODE=1; throw }
