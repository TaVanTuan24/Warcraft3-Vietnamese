param([string]$GamePath)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $parameters = @('-m', 'src.installer', 'uninstall')
    if ($GamePath) { $parameters += @('--game', $GamePath) }
    python @parameters
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
