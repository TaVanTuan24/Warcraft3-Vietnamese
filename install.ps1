param([string]$GamePath, [string]$PatchPath, [switch]$ReplaceExisting)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $parameters = @('-m', 'src.installer', 'install')
    if ($GamePath) { $parameters += @('--game', $GamePath) }
    if ($PatchPath) { $parameters += @('--patch', $PatchPath) }
    if ($ReplaceExisting) { $parameters += '--replace-existing' }
    python @parameters
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
