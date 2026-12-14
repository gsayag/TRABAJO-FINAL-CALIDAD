Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-SourceIdentity([string]$ProjectPath) {
    $root = (Resolve-Path -LiteralPath $ProjectPath).Path
    $files = Get-ChildItem -LiteralPath (Join-Path $root 'app/src') -Recurse -File | Sort-Object FullName
    $rows = @($files | ForEach-Object {
        [pscustomobject]@{file=$_.FullName.Substring($root.Length+1).Replace('\','/'); sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}
    })
    $canonical = ($rows | ForEach-Object { $_.file + ':' + $_.sha256 }) -join "`n"
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $digest = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($canonical))).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
    [pscustomobject]@{sourceTreeSha256=$digest; files=$rows}
}
function New-EvidenceRun([string]$OutputRoot,[string]$Stage) {
    $stamp=(Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')+'-'+[guid]::NewGuid().ToString('N').Substring(0,8)
    $path=Join-Path $OutputRoot ($Stage+'-'+$stamp)
    New-Item -ItemType Directory -Path $path -Force | Out-Null
    (Resolve-Path -LiteralPath $path).Path
}
function Protect-Log([string]$Text) {
    if ($env:SONAR_TOKEN) { return $Text.Replace($env:SONAR_TOKEN,'[REDACTED]') }
    return $Text
}
function Invoke-RecordedGradle([string]$ProjectPath,[string[]]$Tasks,[string]$RunDir) {
    if ($Tasks -match '(?i)sonar\.(token|login)|password=') { throw 'No se admiten credenciales en argumentos.' }
    $wrapper=Join-Path $ProjectPath 'gradlew.bat'
    if (!(Test-Path -LiteralPath $wrapper)) { throw 'No existe Gradle Wrapper.' }
    $start=Get-Date
    $log=Join-Path $RunDir 'gradle.txt'
    ('Comando: gradlew.bat '+($Tasks -join ' ')) | Set-Content -LiteralPath $log -Encoding UTF8
    Push-Location -LiteralPath $ProjectPath
    $prior=$ErrorActionPreference
    try {
        $ErrorActionPreference='Continue'
        & $wrapper @Tasks 2>&1 | ForEach-Object {
            $line=Protect-Log ([string]$_)
            Add-Content -LiteralPath $log -Value $line -Encoding UTF8
            Write-Host $line
        }
        $code=$LASTEXITCODE
    } finally { $ErrorActionPreference=$prior; Pop-Location }
    [pscustomobject]@{exitCode=$code; start=$start.ToUniversalTime().ToString('o'); end=(Get-Date).ToUniversalTime().ToString('o'); elapsedSeconds=((Get-Date)-$start).TotalSeconds; tasks=$Tasks} |
        ConvertTo-Json -Depth 5 | Set-Content (Join-Path $RunDir 'execution.json') -Encoding UTF8
    if ($code -ne 0) { throw "Gradle fallo (exit $code). Consulte el log saneado." }
}
function Invoke-SonarRead([string]$Endpoint,[string]$RunDir,[string]$Name,[switch]$Optional) {
    $hostUrl=if($env:SONAR_HOST_URL){$env:SONAR_HOST_URL.TrimEnd('/')}else{'http://localhost:9000'}
    $headers=@{}
    if($env:SONAR_TOKEN){$headers.Authorization='Bearer '+$env:SONAR_TOKEN}
    try {
        $result=Invoke-RestMethod -Uri ($hostUrl+'/'+$Endpoint) -Headers $headers -TimeoutSec 30
        $text=Protect-Log ($result | ConvertTo-Json -Depth 100)
        [IO.File]::WriteAllText((Join-Path $RunDir ($Name+'.json')),$text,[Text.UTF8Encoding]::new($false))
        return $result
    } catch {
        $status=0
        if($_.Exception.Response){$status=[int]$_.Exception.Response.StatusCode}
        @{endpoint=$Endpoint;httpStatus=$status;estado='NO MEDIDO / endpoint no disponible o sin permiso'} |
            ConvertTo-Json | Set-Content (Join-Path $RunDir ($Name+'.json')) -Encoding UTF8
        if(!$Optional){throw "API $Name no disponible (HTTP $status). No se imprimen cabeceras ni credenciales."}
        return $null
    }
}
function Export-SonarResults([string]$ProjectKey,[string]$RunDir,[string]$AnalysisId) {
    $encoded=[uri]::EscapeDataString($ProjectKey)
    $catalog=Invoke-SonarRead 'api/metrics/search?ps=500' $RunDir 'metric_catalog' -Optional
    $wanted=@('ncloc','lines','coverage','line_coverage','branch_coverage','lines_to_cover','uncovered_lines','conditions_to_cover','uncovered_conditions','tests','test_failures','test_errors','skipped_tests','test_success_density','duplicated_lines_density','duplicated_lines','duplicated_blocks','complexity','cognitive_complexity','sqale_index','sqale_rating','bugs','reliability_rating','vulnerabilities','security_rating','code_smells','security_hotspots','security_hotspots_reviewed','security_review_rating','software_quality_reliability_issues','software_quality_security_issues','software_quality_maintainability_issues','software_quality_reliability_rating','software_quality_security_rating','software_quality_maintainability_rating','software_quality_maintainability_remediation_effort','ncloc_language_distribution','alert_status')
    if($catalog){$available=@($catalog.metrics | ForEach-Object {$_.key});$wanted=@($wanted | Where-Object {$_ -in $available})}
    else {$wanted=@('ncloc','coverage','line_coverage','branch_coverage','lines_to_cover','uncovered_lines','conditions_to_cover','uncovered_conditions','duplicated_lines_density','complexity','cognitive_complexity','security_hotspots','alert_status')}
    $measures=Invoke-SonarRead ('api/measures/component?component='+$encoded+'&metricKeys='+($wanted -join ',')) $RunDir 'overall_measures' -Optional
    [void](Invoke-SonarRead ('api/measures/component?component='+$encoded+'&metricKeys=new_coverage,new_line_coverage,new_branch_coverage,new_lines_to_cover,new_uncovered_lines,new_conditions_to_cover,new_uncovered_conditions') $RunDir 'new_measures' -Optional)
    $gate=Invoke-SonarRead ('api/qualitygates/get_by_project?project='+$encoded) $RunDir 'gate_assignment' -Optional
    if($gate -and $gate.PSObject.Properties['qualityGate']){
        $assigned=$gate.qualityGate
        if($assigned.PSObject.Properties['name']){[void](Invoke-SonarRead ('api/qualitygates/show?name='+[uri]::EscapeDataString($assigned.name)) $RunDir 'gate_conditions' -Optional)}
        elseif($assigned.PSObject.Properties['id']){[void](Invoke-SonarRead ('api/qualitygates/show?id='+$assigned.id) $RunDir 'gate_conditions' -Optional)}
    }
    $query=if($AnalysisId){'analysisId='+[uri]::EscapeDataString($AnalysisId)}else{'projectKey='+$encoded}
    [void](Invoke-SonarRead ('api/qualitygates/project_status?'+$query) $RunDir 'quality_gate_status' -Optional)
    [void](Invoke-SonarRead ('api/new_code_periods/show?project='+$encoded) $RunDir 'new_code_definition' -Optional)
    [void](Invoke-SonarRead ('api/settings/values?keys=sonar.multi-quality-mode.enabled') $RunDir 'classification_mode' -Optional)
    $analyzed=Invoke-SonarRead ('api/components/tree?component='+$encoded+'&qualifiers=FIL&ps=500') $RunDir 'analyzed_files' -Optional
    $page=1;$all=@();$complete=$true;$total=$null
    do {
        $batch=Invoke-SonarRead ('api/issues/search?componentKeys='+$encoded+'&ps=500&p='+$page) $RunDir ('issues_page_'+$page) -Optional
        if(!$batch){$complete=$false;break}
        $all+=@($batch.issues)
        $total=$batch.paging.total
        $page++
    } while($all.Count -lt $total)
    @{issues=@($all);retrieved=$all.Count;complete=$complete;totalExpected=$total} |
        ConvertTo-Json -Depth 100 | Set-Content (Join-Path $RunDir 'issues_all.json') -Encoding UTF8
    $rules=@($all | ForEach-Object {$_.rule} | Select-Object -Unique)
    foreach($rule in $rules){[void](Invoke-SonarRead ('api/rules/show?key='+[uri]::EscapeDataString($rule)) $RunDir ('rule_'+($rule -replace '[^a-zA-Z0-9]','_')) -Optional)}
    [void](Invoke-SonarRead ('api/hotspots/search?projectKey='+$encoded+'&ps=500') $RunDir 'hotspots' -Optional)
    [void](Invoke-SonarRead ('api/project_analyses/search?project='+$encoded+'&ps=100') $RunDir 'analysis_history' -Optional)
    $kotlinCount=$null;$coveragePresent=$false
    if($analyzed){$kotlinCount=@($analyzed.components | Where-Object {$_.PSObject.Properties['language'] -and $_.language -eq 'kotlin'}).Count}
    if($measures){$coveragePresent=@($measures.component.measures | Where-Object {$_.metric -eq 'line_coverage'}).Count -gt 0}
    @{kotlinFiles=$kotlinCount;coverageMeasurePresent=$coveragePresent;note='Confirmar tambien mensaje JaCoCo XML importer del scanner; una medida cero sola no prueba importacion.'} |
        ConvertTo-Json | Set-Content (Join-Path $RunDir 'analysis_verification.json') -Encoding UTF8
    & python (Join-Path $PSScriptRoot 'export_sonar_metrics.py') $RunDir
    if($LASTEXITCODE -ne 0){throw 'No se pudo exportar la evidencia de Sonar.'}
}
function Assert-FugaReference($Gate, $Lock) {
    if(!$Gate.projectStatus.PSObject.Properties['period']){throw 'No se puede comprobar el periodo New Code; se detiene la medicion.'}
    $period=$Gate.projectStatus.period
    if($period.mode -ne $Lock.referenceMode -or $period.date -ne $Lock.referenceDate -or $period.parameter -ne $Lock.referenceParameter){throw 'El periodo New Code difiere de la referencia preservada. No se modifica el servidor.'}
}
function Invoke-FugaAnalysis([string]$ProjectPath,[string]$ProjectKey,[string]$ProjectName,[string]$Stage,[string]$OutputRoot,[switch]$PromptForToken,[string]$AnalysisVersion,[switch]$CombinedCoverage) {
    if($ProjectKey -notin @('fuga-baseline','fuga-improved')){throw 'Proyecto no autorizado para estos scripts.'}
    $root=(Resolve-Path -LiteralPath $ProjectPath).Path
    $target=Join-Path $root 'quality/sonar-target.properties'
    if(!(Test-Path $target) -or !(Select-String -LiteralPath $target -SimpleMatch ('projectKey='+$ProjectKey) -Quiet)){throw 'El destino de medicion no coincide con el proyecto solicitado.'}
    $savedToken=$env:SONAR_TOKEN
    try {
        if(!$env:SONAR_TOKEN -and $PromptForToken){
            $secure=Read-Host 'SONAR_TOKEN (entrada local oculta)' -AsSecureString
            $ptr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
            try{$env:SONAR_TOKEN=[Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)}finally{[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr);$secure.Dispose()}
        }
        if(!$env:SONAR_TOKEN){throw 'SONAR_TOKEN no disponible. Configure el entorno local o use -PromptForToken; no lo pegue en conversaciones.'}
        $run=New-EvidenceRun $OutputRoot $Stage
        $status=Invoke-SonarRead 'api/system/status' $run 'system_status'
        if($status.status -ne 'UP'){throw 'SonarQube no esta UP.'}
        $auth=Invoke-SonarRead 'api/authentication/validate' $run 'authentication'
        if(!$auth.valid){throw 'Credencial no valida; no se ejecuta el scanner.'}
        $project=Invoke-SonarRead ('api/components/show?component='+$ProjectKey) $run 'project_before'
        if($project.component.key -ne $ProjectKey){throw 'Project key inesperado. No se crea ni modifica otro proyecto.'}
        if($ProjectKey -eq 'fuga-baseline'){
            $head=(& git -C $root rev-parse HEAD)
            $expected=(& git -C $root rev-parse 24c185e)
            $diff=@(& git -C $root diff --name-only 24c185e -- app/src)
            $untracked=@(& git -C $root ls-files --others --exclude-standard app/src)
            if($LASTEXITCODE -ne 0 -or $head -ne $expected -or $diff.Count -or $untracked.Count){throw 'La linea base no tiene fuentes/pruebas originales intactas.'}
            $version='baseline-24c185e'
        } else {
            $lock=Get-Content (Join-Path $PSScriptRoot 'new-code-reference.json') -Raw | ConvertFrom-Json
            $version=if($AnalysisVersion){$AnalysisVersion}else{$lock.analysisVersion}
            if($version -ne $lock.analysisVersion){throw 'La version solicitada desplazaria el periodo protegido. Use la version del ultimo analisis.'}
            $history=Invoke-SonarRead ('api/project_analyses/search?project='+$ProjectKey+'&ps=1') $run 'history_before'
            if($history.analyses[0].projectVersion -ne $version){throw 'La version actual del servidor no coincide con la version protegida.'}
            $beforeGate=Invoke-SonarRead ('api/qualitygates/project_status?projectKey='+$ProjectKey) $run 'reference_before'
            Assert-FugaReference $beforeGate $lock
        }
        $identity=Get-SourceIdentity $root
        $identity | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $run 'source_identity.json') -Encoding UTF8
        Invoke-RecordedGradle $root @(':app:assembleDebug',':app:assembleDebugAndroidTest',':app:testDebugUnitTest',':app:createDebugUnitTestCoverageReport') $run
        $xml=Join-Path $root 'app/build/reports/coverage/test/debug/report.xml'
        if(!(Test-Path $xml)){throw 'XML JaCoCo requerido no disponible; no se envia analisis incompleto.'}
        if($CombinedCoverage){
            if($ProjectKey -ne 'fuga-improved'){throw 'La cobertura combinada no se aplica a la linea base.'}
            $deviceResults=@(Get-ChildItem (Join-Path $root 'app/build/outputs/androidTest-results') -Recurse -Filter 'TEST-*.xml' -ErrorAction SilentlyContinue)
            if(!$deviceResults.Count){throw 'No existen resultados instrumentados verificables.'}
            foreach($resultFile in $deviceResults){
                [xml]$deviceResult=[IO.File]::ReadAllText($resultFile.FullName)
                $suite=$deviceResult.DocumentElement
                if([int]$suite.GetAttribute('tests') -le 0 -or [int]$suite.GetAttribute('failures') -gt 0 -or [int]$suite.GetAttribute('errors') -gt 0){throw 'La ejecucion instrumentada no esta aprobada; se conserva su evidencia y no se importa como aprobada.'}
            }
            $combinedRun=Join-Path $run 'combined';New-Item -ItemType Directory -Path $combinedRun | Out-Null
            Invoke-RecordedGradle $root @(':app:fugaCombinedDebugCoverage','--no-configuration-cache') $combinedRun
            $combinedXml=Join-Path $root 'app/build/reports/coverage/combined/debug/report.xml'
            if(!(Test-Path $combinedXml)){throw 'Falta el XML combinado requerido.'}
        }
        & python (Join-Path $PSScriptRoot 'archive_reports.py') $root (Join-Path $run 'reports')
        if($LASTEXITCODE -ne 0){throw 'No se pudieron preservar los reportes.'}
        $scan=Join-Path $run 'scanner';New-Item -ItemType Directory -Path $scan | Out-Null
        $scanArgs=@('sonar','--no-configuration-cache',('-PanalysisVersion='+$version),('-Dsonar.projectKey='+$ProjectKey),('-Dsonar.projectName='+$ProjectName))
        if($CombinedCoverage){
            $init=Join-Path $PSScriptRoot 'combined-coverage.init.gradle'
            $scanArgs+=@('--init-script',$init,'-PfugaCombinedCoverage=true')
            $verification=Join-Path $run 'coverage_import_verification';New-Item -ItemType Directory -Path $verification | Out-Null
            Invoke-RecordedGradle $root @('verifyFugaCoverageImport','--init-script',$init,'-PfugaCombinedCoverage=true',('-PanalysisVersion='+$version),'--no-configuration-cache') $verification
        }
        if(!(Test-Path (Join-Path $root '.git'))){$scanArgs+='-Dsonar.scm.disabled=true'}
        Invoke-RecordedGradle $root $scanArgs $scan
        $taskFile=@((Join-Path $root 'build/sonar/report-task.txt'),(Join-Path $root '.scannerwork/report-task.txt')) | Where-Object {Test-Path $_} | Select-Object -First 1
        if(!$taskFile){throw 'Scanner termino sin report-task.txt verificable.'}
        Copy-Item -LiteralPath $taskFile -Destination (Join-Path $run 'report-task.txt')
        $task=@{};Get-Content -LiteralPath $taskFile | ForEach-Object {if($_ -match '^([^=]+)=(.*)$'){$task[$matches[1]]=$matches[2]}}
        $deadline=(Get-Date).AddMinutes(10)
        do {
            $ce=Invoke-SonarRead ('api/ce/task?id='+[uri]::EscapeDataString($task.ceTaskId)) $run 'compute_engine'
            if($ce.task.status -in @('SUCCESS','FAILED','CANCELED')){break}
            Start-Sleep -Seconds 2
        } while((Get-Date) -lt $deadline)
        if($ce.task.status -ne 'SUCCESS'){throw ('Procesamiento no aprobado: '+$ce.task.status)}
        Export-SonarResults $ProjectKey $run $ce.task.analysisId
        if($ProjectKey -eq 'fuga-improved'){
            $afterGate=Get-Content (Join-Path $run 'quality_gate_status.json') -Raw | ConvertFrom-Json
            Assert-FugaReference $afterGate $lock
            @{analysisVersion=$version;sourceTreeSha256=$identity.sourceTreeSha256;referenceUnchanged=$true;period=$afterGate.projectStatus.period} | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $run 'reference_verification.json') -Encoding UTF8
            if($afterGate.projectStatus.status -ne 'OK'){throw ('Quality Gate no aprobado: '+$afterGate.projectStatus.status+'. Evidencias conservadas.')}
        }
        Write-Host ('Procesamiento SUCCESS. Quality Gate debe leerse en quality_gate_status.json, no deducirse del build. Evidencia: '+$run)
    } finally { $env:SONAR_TOKEN=$savedToken }
}
