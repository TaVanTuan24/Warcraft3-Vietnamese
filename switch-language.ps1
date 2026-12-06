param(
    [Parameter(Mandatory)][ValidateSet('en', 'vi')][string]$Language,
    [string]$GamePath,
    [string]$PatchPath,
    [switch]$ReplaceExisting
)
$ErrorActionPreference = 'Stop'
if ($Language -eq 'vi') {
    & "$PSScriptRoot\install.ps1" -GamePath $GamePath -PatchPath $PatchPath -ReplaceExisting:$ReplaceExisting
} else {
    & "$PSScriptRoot\uninstall.ps1" -GamePath $GamePath
}
exit $LASTEXITCODE
