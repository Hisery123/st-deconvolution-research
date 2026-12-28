# CTW-RF revalidation on the corrected seqFISH+ benchmark. One stage per call.
#   .\run_reval.ps1 trace | build | s-prep | s-base | s-c2l | s-eval | f-prep | f-base | f-c2l | f-eval | report
#   add -DryRun to s-prep / s-base / s-c2l / f-prep / f-base / f-c2l to check inputs and environments only.
# Nothing under the historical data or result folders is written. See README.md and PROTOCOL.md.
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('trace', 'build', 's-prep', 's-base', 's-c2l', 's-eval', 'f-prep', 'f-base', 'f-c2l', 'f-eval', 'report')]
    [string]$Stage,
    [string]$Root = 'D:\Research\STdeconv_benchmark\revalidation_v1',
    [string]$Official = 'D:\Research\STdeconv_benchmark\data\groundtruth',
    [string]$Python = 'python',
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$fixed = Join-Path $Root 'data\self_benchmark_cortex_svz_fixed'
$logDir = Join-Path $Root 'logs'
New-Item -ItemType Directory -Force $logDir | Out-Null
$log = Join-Path $logDir ("{0}_{1}.log" -f $Stage, (Get-Date -Format 'yyyyMMdd_HHmmss'))
$dry = @()
if ($DryRun) { $dry = @('--dry-run') }

switch ($Stage) {
    'trace'  { $cmd = @("$here\step0_trace_history.py", '--official', $Official, '--report', (Join-Path $Root 'audit\step0_trace.txt')) }
    'build'  { $cmd = @("$here\step1_build_fixed.py", '--official', $Official, '--out', $fixed) }
    's-prep' { $cmd = @("$here\step3_run.py", 'S', 'prep', '--root', $Root) + $dry }
    's-base' { $cmd = @("$here\step3_run.py", 'S', 'base', '--root', $Root) + $dry }
    's-c2l'  { $cmd = @("$here\step3_run.py", 'S', 'base', '--root', $Root, '--methods', 'cell2location') + $dry }
    's-eval' { $cmd = @("$here\step3_run.py", 'S', 'eval', '--root', $Root) }
    'f-prep' { $cmd = @("$here\step3_run.py", 'F', 'prep', '--root', $Root) + $dry }
    'f-base' { $cmd = @("$here\step3_run.py", 'F', 'base', '--root', $Root) + $dry }
    'f-c2l'  { $cmd = @("$here\step3_run.py", 'F', 'base', '--root', $Root, '--methods', 'cell2location') + $dry }
    'f-eval' { $cmd = @("$here\step3_run.py", 'F', 'eval', '--root', $Root) }
    'report' { $cmd = @("$here\step4_report.py", '--root', $Root) }
}
Write-Host "RUN $Python $($cmd -join ' ')"
& $Python @cmd | Tee-Object -FilePath $log
$code = $LASTEXITCODE
Write-Host "EXIT $code   LOG $log"
exit $code
