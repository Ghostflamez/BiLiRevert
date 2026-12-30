# 合并 src 下的模块，生成单文件用户脚本 BiLiRevert.user.js
# MITNC 第 1 条要求每份副本都附带完整许可证，因此把 LICENSE 全文以注释形式嵌入脚本头之后
$root = $PSScriptRoot
$read = { param($p) Get-Content -Raw -Encoding UTF8 (Join-Path $root $p) }
$license = (& $read 'LICENSE').TrimEnd() -split "`r?`n" | ForEach-Object { if ($_) { " * $_" } else { ' *' } }
$licenseBlock = @(
  '// SPDX-License-Identifier: LicenseRef-MITNC-1.1'
  '// Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE'
  '/*'
) + $license + ' */'
$parts = @((& $read 'src\header.js').TrimEnd(), ($licenseBlock -join "`n"), (& $read 'src\core.js'), (& $read 'src\ui.js'))
[System.IO.File]::WriteAllText((Join-Path $root 'BiLiRevert.user.js'), ($parts -join "`n"), (New-Object System.Text.UTF8Encoding $false))
Write-Output "已生成 BiLiRevert.user.js"
