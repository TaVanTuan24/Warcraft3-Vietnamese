param([string]$GamePath, [switch]$Extract, [switch]$WithoutFont, [switch]$Preview)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    if ($Extract -or -not (Test-Path -LiteralPath 'workspace\archive-index.json')) {
        if (-not $GamePath) {
            $GamePath = python -c "from src.installer import detect_game; print(detect_game())"
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
        python -m src.extractor --game $GamePath
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    $parameters = @('-m', 'src.builder')
    if ($Preview) {
        $parameters += @('--batch', 'translations/ui.json', '--batch', 'translations/object-names.json',
                         '--out', 'patch/preview')
    }
    if (-not $WithoutFont) {
        $oldPythonPath = $env:PYTHONPATH
        try {
            $env:PYTHONPATH = (Resolve-Path -LiteralPath 'workspace\python-deps').Path
            python -m src.font_manager 'workspace/font-sources/Alegreya[wght].ttf' workspace/Alegreya-Medium.ttf
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        } finally {
            $env:PYTHONPATH = $oldPythonPath
        }
        $parameters += @('--font', 'workspace/Alegreya-Medium.ttf')
    }
    python @parameters
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
