#Requires -Version 7.3

<#
=================================
rel.ps1 (SE LEANGUISH KIT)
=================================
Updated: 2026-12-24

Run the repository release-validation sequence.
Build and validate the local Python distribution without publishing.

Pre-checks:
- .github/workflows/ci-python-zensical.yml
- sit.ps1

Run with:

.\rel.ps1
.\sit.ps1
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true

function Invoke-Step {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Section,

        [Parameter(Mandatory = $true)]
        [string]$Command,

        [Parameter(Mandatory = $true)]
        [scriptblock]$Script
    )

    Write-Host ""
    Write-Host "============================================================"
    Write-Host $Section
    Write-Host "============================================================"
    Write-Host $Command

    & $Script
}

# ============================================================
# === B) Lean build and tests ===
# ============================================================

# WHY: sit.ps1 skips the Lean reading tests until the Lean code is built.
Invoke-Step "B1) Build Lean library" "lake build --wfail" {
    lake build --wfail
}

Invoke-Step "B2) Run Lean tests" "lake test" {
    lake test
}

# ============================================================
# === C) Check local package command surface ===
# ============================================================

Invoke-Step `
    "C1) Confirm public command is installed" `
    "uv run se-leanguish-kit --help" {
    uv run se-leanguish-kit --help
}

Invoke-Step `
    "C2) Confirm the installed version is reported" `
    "uv run se-leanguish-kit --version" {
    uv run se-leanguish-kit --version
}

# ============================================================
# === D) DO SE PROJECT CHECKS ===
# ============================================================

Invoke-Step "D1) Validate CITATION.cff" "uvx cffconvert --validate" {
    uvx cffconvert --validate
}

Invoke-Step "D2) Validate SE manifest" "uvx se-manifest-schema validate-manifest --strict" {
    uvx se-manifest-schema validate-manifest --strict
}

Invoke-Step "D3) Check Markdown with markdownlint" "npx markdownlint-cli2" {
    npx markdownlint-cli2
}

# ============================================================
# === E) Architectural and code-health checks ===
# ============================================================

Invoke-Step `
    "E1) Check import layers" `
    "uvx --python 3.13 --from import-linter lint-imports --config .github/.importlinter" {
    $oldPythonPath = $env:PYTHONPATH

    try {
        $env:PYTHONPATH = "src"
        uvx --python 3.13 --from import-linter lint-imports --config .github/.importlinter
    }
    finally {
        $env:PYTHONPATH = $oldPythonPath
    }
}

Invoke-Step `
    "E2) Find dead code" `
    "uvx --with-editable . vulture src/se_leanguish_kit" {
    # WHY: Vulture exit code 3 reports potentially unused code.
    #      Treat findings as advisory and fail on execution errors.
    $oldNativeErrorPreference = $PSNativeCommandUseErrorActionPreference

    try {
        $PSNativeCommandUseErrorActionPreference = $false

        uvx --with-editable . vulture src/se_leanguish_kit
        $exitCode = $LASTEXITCODE
    }
    finally {
        $PSNativeCommandUseErrorActionPreference = $oldNativeErrorPreference
    }

    if ($exitCode -notin @(0, 3)) {
        throw "Vulture failed with exit code $exitCode."
    }

    if ($exitCode -eq 3) {
        Write-Host "Vulture reported potentially unused code."
        Write-Host "Release validation will continue."
    }
}

Invoke-Step `
    "E3) Report complexity of C or worse" `
    "uvx radon cc src/se_leanguish_kit -s -a -n C" {
    uvx radon cc src/se_leanguish_kit -s -a -n C
}

Invoke-Step `
    "E4) Report raw code metrics" `
    "uvx radon raw src/se_leanguish_kit -j" {
    uvx radon raw src/se_leanguish_kit -j |
        uv run python -c @'
import json
import sys

data = json.load(sys.stdin)
keys = ("loc", "lloc", "sloc", "comments", "multi", "blank", "single_comments")

for key in keys:
    total = sum(file[key] for file in data.values())
    print(f"{key.upper()}: {total}")
'@
}

# ============================================================
# === F) Build and validate distribution artifacts ===
# ============================================================

Invoke-Step "F1) Build source and wheel distributions" "uv build" {
    uv build
}

Invoke-Step "F2) Check distribution metadata" "uvx twine check dist/*" {
    uvx twine check dist/*
}

# ============================================================
# === R) Repository status ===
# ============================================================

Invoke-Step "R1) Stage final changes" "git add -A" {
    git add -A
}

Invoke-Step "R2) Show repository status" "git status --short" {
    git status --short
}

Write-Host ""
Write-Host "============================================================"
Write-Host "Repository validation completed successfully."
Write-Host "============================================================"
