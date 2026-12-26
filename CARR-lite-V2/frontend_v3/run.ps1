# Usage: powershell -ExecutionPolicy Bypass -File run.ps1 check|smoke|stage1|confirm [-Plain]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('check', 'smoke', 'stage1', 'confirm')]
    [string]$Stage,
    [switch]$Plain,
    [string]$Distro = 'Ubuntu'
)
$folder = $PSScriptRoot
$linux = '/mnt/' + $folder.Substring(0, 1).ToLower() + $folder.Substring(2).Replace('\', '/')
$engine = if ($Plain) { 'plain' } else { 'nextflow' }
wsl.exe -d $Distro -- bash "$linux/run.sh" $Stage $engine
exit $LASTEXITCODE
