param(
 [ValidateSet('check','run','plain','score')][string]$Mode='check',
 [ValidateSet('core','all')][string]$Pool='core'
)
$ErrorActionPreference='Stop'
$py='D:\ProgramData\miniconda3\python.exe'
$runner=Join-Path $PSScriptRoot 'runner.py'
if (!(Test-Path -LiteralPath $py)) { throw "Missing $py" }
if ($Mode -eq 'run') {
    $expected='D:\Research\CTWRF_revalidation_v1\kit'
    if ($PSScriptRoot -ne $expected) { throw "Extract kit under $expected for WSL" }
    $trace="trace_$(Get-Date -Format yyyyMMdd_HHmmss).tsv"
    $cmd="cd /mnt/d/Research/CTWRF_revalidation_v1/kit && /home/hisery/nextflow -C nf.config run main.nf --panel $Pool -with-trace $trace"
    wsl.exe -d Ubuntu -- bash -lc $cmd
    if ($LASTEXITCODE -ne 0) { throw 'Workflow incomplete. Inspect task logs. No scores computed.' }
    $Mode='score'
}
& $py -B -u $runner $Mode $Pool
if ($LASTEXITCODE -ne 0) { throw "CTW $Mode incomplete. See output above." }
