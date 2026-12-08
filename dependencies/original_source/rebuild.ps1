param(
 [string]$Python='python',
 [string]$TexBin='F:\texlive\2026\bin\windows',
 [string]$RuntimeRoot="$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies",
 [string]$SkillDir="$env:USERPROFILE\.codex\plugins\cache\openai-primary-runtime\presentations\26.1020.11127\skills\presentations",
 [string]$Reviews=''
)
$ErrorActionPreference='Stop'
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw "Build command failed: $LASTEXITCODE" } }
if ($Reviews) { & $Python -B (Join-Path $PSScriptRoot 'quality.py') summarize --reviews $Reviews; Check-Exit }
& $Python -B (Join-Path $PSScriptRoot 'analysis.py') evaluate; Check-Exit
& $Python -B (Join-Path $PSScriptRoot 'verify.py'); Check-Exit
& $Python -B (Join-Path $PSScriptRoot 'verify_resume.py'); Check-Exit
& $Python -B (Join-Path $PSScriptRoot 'diagnostics.py'); Check-Exit
& $Python -B (Join-Path $PSScriptRoot 'build_materials.py'); Check-Exit
& $Python -B (Join-Path $PSScriptRoot 'case_study.py'); Check-Exit
Push-Location (Join-Path $PSScriptRoot 'report')
try {
 & (Join-Path $TexBin 'pdflatex.exe') -interaction=nonstopmode -halt-on-error b21_report.tex; Check-Exit
 & (Join-Path $TexBin 'bibtex.exe') b21_report; Check-Exit
 & (Join-Path $TexBin 'pdflatex.exe') -interaction=nonstopmode -halt-on-error b21_report.tex; Check-Exit
 & (Join-Path $TexBin 'pdflatex.exe') -interaction=nonstopmode -halt-on-error b21_report.tex; Check-Exit
} finally { Pop-Location }
$env:RUNTIME_NODE_MODULES=Join-Path $RuntimeRoot 'node\node_modules'
$env:RUNTIME_PYTHON=Join-Path $RuntimeRoot 'python\python.exe'
$env:PRESENTATIONS_SKILL_DIR=$SkillDir
$B21Node=Join-Path $RuntimeRoot 'node\bin\node.exe'
& $B21Node (Join-Path $PSScriptRoot 'make_slides.mjs'); Check-Exit
& $B21Node (Join-Path $PSScriptRoot 'render_slides.mjs'); Check-Exit
& $Python -B (Join-Path $PSScriptRoot 'package.py'); Check-Exit
Write-Output 'Rebuilt B2.1 materials without generation API calls. Review PDF/PPT rendering before submission.'
