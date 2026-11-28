#Requires -Version 5.1
<#
Manual sync of remaining thesis evidence that exists only on the user's Windows PC.
SAFE DEFAULTS: clone into a fresh folder, copy (never move/delete) source files,
refuse >90MB files, never force push, print missing optional files explicitly.
Repository is PUBLIC. Review the copied files before sharing publicly.
#>
param([string]$Workspace = "D:\Research\thesis_evidence_git_sync_20261128")
$ErrorActionPreference = "Stop"
$repoUrl = "https://github.com/Hisery123/st-deconvolution-research.git"
$suite = "D:\Research\STdeconv_benchmark\data\groundtruth\rarecell_52scenario_suite"
$missing = New-Object System.Collections.Generic.List[string]
$copied = New-Object System.Collections.Generic.List[string]

function Copy-Evidence {
    param([string]$Source, [string]$RelativeTarget)
    if (-not (Test-Path -LiteralPath $Source -PathType Leaf)) {
        $script:missing.Add("$Source  =>  $RelativeTarget")
        return
    }
    $target = Join-Path $Workspace $RelativeTarget
    $dir = Split-Path $target -Parent
    New-Item -Path $dir -ItemType Directory -Force | Out-Null
    $srcFile = Get-Item -LiteralPath $Source
    if ($srcFile.Length -gt 90000000) { throw "File too large for normal GitHub Git transfer (>90MB): $Source" }
    Copy-Item -LiteralPath $Source -Destination $target
    $script:copied.Add($RelativeTarget)
}
function Find-Downloads {
    param([string]$Pattern)
    $folder = Join-Path $env:USERPROFILE "Downloads"
    if (-not (Test-Path -LiteralPath $folder)) { return $null }
    $hit = Get-ChildItem -LiteralPath $folder -File -Recurse -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like $Pattern } |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($hit) { return $hit.FullName }
    return $null
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Git is unavailable; please install Git for Windows or use GitHub Desktop." }
if (Test-Path -LiteralPath $Workspace) { throw "Workspace already exists. Choose a new empty -Workspace path; this script will not overwrite existing work." }
& git clone --depth 1 $repoUrl $Workspace
if ($LASTEXITCODE -ne 0) { throw "git clone failed; check network and repository access." }

# Required source scripts, all previously located in user's Windows tree.
Copy-Evidence "D:\Research\STdeconv_benchmark\data\groundtruth\build_rarecell_52scenario_suite.py" "CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/local_sources/build_rarecell_52scenario_suite.py"
Copy-Evidence "D:\Research\STdeconv_benchmark\data\groundtruth\build_seqfishplus_rarecell_noleak.py" "CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/local_sources/build_seqfishplus_rarecell_noleak.py"
Copy-Evidence "D:\Research\STdeconv_benchmark\run_carr_lite_v2_seqfishplus_5fold.py" "CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/local_sources/run_carr_lite_v2_seqfishplus_5fold.py"

# Dataset construction metadata, not the full 3rd-party raw cell expression matrices.
foreach ($f in @("base_build_manifest.csv", "scenario_manifest.csv", "suite_build_progress.json", "suite_build_summary.json")) {
    Copy-Evidence (Join-Path $suite $f) ("CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/local_sources/suite/" + $f)
}
Copy-Evidence (Join-Path $suite "scenario_views\scenario_view_manifest.csv") "CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/local_sources/suite/scenario_view_manifest.csv"
foreach ($base in @(Get-ChildItem -LiteralPath $suite -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^B\d{2}_' })) {
    foreach ($f in @("build_config_and_audit.json","cell_split_summary.csv","cell_split_manifest.csv")) {
        Copy-Evidence (Join-Path $base.FullName $f) ("CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/local_sources/bases/" + $base.Name + "/" + $f)
    }
}
# 52 baseline prediction CSVs, each kept under its original scenario name.
$viewRoot = Join-Path $suite "scenario_views"
$predictions = @(Get-ChildItem -LiteralPath $viewRoot -Recurse -File -Filter "Tangram_self_benchmark.csv" -ErrorAction SilentlyContinue)
if ($predictions.Count -ne 52) {
    throw "Expected 52 Tangram prediction CSVs; found $($predictions.Count). No push was performed. Inspect source tree."
}
foreach ($p in $predictions) {
    $scene = $p.Directory.Parent.Name
    Copy-Evidence $p.FullName ("CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/local_sources/tangram_predictions/" + $scene + "/Tangram_self_benchmark.csv")
}

# Optional historical manuscripts and exact locally rendered figure bundle.
$ctwZip = Find-Downloads "SU0032_Final_Verification_Bonnie*.zip"
if ($ctwZip) {
    Copy-Evidence $ctwZip "CTW-RF/manuscript/historical/SU0032_Final_Verification_Bonnie.zip"
    $extract = Join-Path $Workspace "_CTW_extract_tmp"
    Expand-Archive -LiteralPath $ctwZip -DestinationPath $extract
    foreach ($old in @(Get-ChildItem -LiteralPath $extract -Recurse -File | Where-Object { $_.Extension -in @(".tex",".bib",".bbl",".pdf") })) {
        Copy-Evidence $old.FullName ("CTW-RF/manuscript/historical/extracted/" + $old.Name)
    }
    Remove-Item -LiteralPath $extract -Recurse -Force
} else { $missing.Add("Optional CTW manuscript ZIP: save SU0032_Final_Verification_Bonnie(1).zip in Downloads.") }
$carrPdf = Find-Downloads "论文2.pdf"
if ($carrPdf) { Copy-Evidence $carrPdf "CARR-lite-V2/manuscript/historical/CARR-lite_V2_Chinese_pre_supplement.pdf" }
else { $missing.Add("Optional historical CARR PDF: save 论文2.pdf in Downloads.") }
$figZip = Find-Downloads "ctw_carr_supplement_thesis_figures_20261128.zip"
if ($figZip) {
    Copy-Evidence $figZip "THESIS_SOURCE_PACKAGES/2026-11-28_ctw_carr_supplement_thesis_figures.zip"
    $unpack = Join-Path $Workspace "_FIG_extract_tmp"
    Expand-Archive -LiteralPath $figZip -DestinationPath $unpack
    foreach ($file in @(Get-ChildItem -LiteralPath $unpack -Recurse -File)) {
        $relative = $file.FullName.Substring($unpack.Length).TrimStart('\')
        Copy-Evidence $file.FullName ("THESIS_SOURCE_PACKAGES/2026-11-28_ctw_carr_unpacked/" + $relative)
    }
    Remove-Item -LiteralPath $unpack -Recurse -Force
} else { $missing.Add("Optional exact figure bundle: download ctw_carr_supplement_thesis_figures_20261128.zip to Downloads.") }

Write-Host ("Copied " + $copied.Count + " files. Previewing staged Git changes:") -ForegroundColor Cyan
& git -C $Workspace status --short
if ($LASTEXITCODE -ne 0) { throw "git status failed" }
if ($missing.Count -gt 0) {
    Write-Warning ("Missing/optional files: " + $missing.Count)
    foreach ($x in $missing) { Write-Warning $x }
}
if ($copied.Count -lt 60) {
    throw "Unexpectedly few files copied ($($copied.Count), expected at least 60 including 52 Tangram). No push performed."
}
& git -C $Workspace add --all
if ($LASTEXITCODE -ne 0) { throw "git add failed" }
& git -C $Workspace commit -m "docs(thesis): sync local CARR source builders, 52 Tangram views and historical manuscripts"
if ($LASTEXITCODE -ne 0) { throw "git commit failed; check git user.name/user.email configuration" }
& git -C $Workspace push origin main
if ($LASTEXITCODE -ne 0) { throw "git push failed; do not force push. Return the error to ChatGPT." }
Write-Host "PUSH SUCCEEDED. Check the commit in GitHub:" -ForegroundColor Green
& git -C $Workspace log -1 --oneline
