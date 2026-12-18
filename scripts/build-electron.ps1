$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
npm run build
npx electron-builder --win --config electron-builder.yml
Pop-Location
