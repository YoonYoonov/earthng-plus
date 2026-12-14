# EarthNG one-shot diagnostic. Run from PowerShell; does not modify the game.
$ErrorActionPreference = 'Continue'
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$Desktop = [Environment]::GetFolderPath('Desktop')
$Report = Join-Path $Desktop "EarthNG-diagnostic-$Stamp.txt"
$Repo = Split-Path -Parent $MyInvocation.MyCommand.Path
$Game = Join-Path $env:LOCALAPPDATA 'BeamNG\BeamNG.drive\current'
$Lines = New-Object System.Collections.Generic.List[string]

function Add-Line([string]$s) {
    $Lines.Add($s)
    Write-Host $s
}
function Section([string]$s) {
    Add-Line ''
    Add-Line ('=' * 78)
    Add-Line $s
    Add-Line ('=' * 78)
}

Add-Line "EarthNG diagnostic started: $(Get-Date -Format o)"
Add-Line "Computer: $env:COMPUTERNAME"
Add-Line "User: $env:USERNAME"
Add-Line "Repository: $Repo"
Add-Line "Expected BeamNG user folder: $Game"

Section '1. REPOSITORY / GIT'
if (Get-Command git -ErrorAction SilentlyContinue) {
    Push-Location $Repo
    Add-Line ("Branch: " + (git branch --show-current 2>&1 | Out-String).Trim())
    Add-Line ("HEAD: " + (git rev-parse HEAD 2>&1 | Out-String).Trim())
    Add-Line ("Origin: " + (git remote get-url origin 2>&1 | Out-String).Trim())
    Add-Line ("Working tree: " + (git status --short 2>&1 | Out-String).Trim())
    Pop-Location
} else {
    Add-Line 'git executable not found.'
}

Section '2. BEAMNG PROCESS'
$procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'BeamNG' }
if ($procs) {
    foreach ($p in $procs) {
        Add-Line ("PROCESS: {0} | PID={1} | EXE={2} | CMD={3}" -f $p.Name, $p.ProcessId, $p.ExecutablePath, $p.CommandLine)
    }
} else {
    Add-Line 'No BeamNG process currently running.'
}

Section '3. MOD FILES AND ZIP ARCHIVES'
$mods = Join-Path $Game 'mods'
Add-Line "Mods folder exists: $(Test-Path $mods)"
if (Test-Path $mods) {
    Get-ChildItem $mods -Force -ErrorAction SilentlyContinue | ForEach-Object {
        $size = if ($_.PSIsContainer) { '<DIR>' } else { [string]$_.Length }
        Add-Line ("MOD ITEM: {0} | {1} bytes | modified {2}" -f $_.FullName, $size, $_.LastWriteTime)
    }

    $zips = @(Get-ChildItem $mods -Recurse -File -Filter '*.zip' -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match 'earthng|earth2road|planet' })

    foreach ($z in $zips) {
        Add-Line ''
        Add-Line ("ZIP: {0} | {1} bytes | modified {2}" -f $z.FullName, $z.Length, $z.LastWriteTime)
        try {
            Add-Type -AssemblyName System.IO.Compression.FileSystem -ErrorAction Stop
            $archive = [System.IO.Compression.ZipFile]::OpenRead($z.FullName)
            try {
                Add-Line ("  Entries: {0}" -f $archive.Entries.Count)
                foreach ($entryName in @('lua/ge/extensions/e2r/updateBanner.lua', 'lua/ge/extensions/e2r/world.lua')) {
                    $entry = $archive.GetEntry($entryName)
                    if ($null -eq $entry) {
                        Add-Line "  MISSING: $entryName"
                        continue
                    }
                    $reader = New-Object System.IO.StreamReader($entry.Open())
                    try { $body = $reader.ReadToEnd() } finally { $reader.Dispose() }
                    Add-Line ("  FOUND: {0} | uncompressed={1}" -f $entryName, $entry.Length)
                    if ($entryName -like '*updateBanner.lua') {
                        Add-Line ("    Banner text: {0}" -f $body.Contains('EARTHNG TEST: UPDATE OK'))
                        Add-Line ("    Has M.draw: {0}" -f ($body -match 'function\s+M\.draw|M\.draw\s*='))
                    } else {
                        Add-Line ("    Requires widget: {0}" -f $body.Contains("require('ge/extensions/e2r/updateBanner')"))
                        Add-Line ("    Calls widget draw: {0}" -f $body.Contains('M.updateBanner.draw(im)'))
                    }
                }
            } finally {
                $archive.Dispose()
            }
        } catch {
            Add-Line ("  ZIP READ ERROR: " + $_.Exception.Message)
        }
    }
    if ($zips.Count -eq 0) {
        Add-Line 'No matching ZIP archives found under mods/.'
    }
}

Section '4. SOURCE FILES IN CHECKOUT'
foreach ($rel in @('mod/lua/ge/extensions/e2r/updateBanner.lua', 'mod/lua/ge/extensions/e2r/world.lua', 'install.py')) {
    $file = Join-Path $Repo $rel
    if (Test-Path $file) {
        $hash = (Get-FileHash $file -Algorithm SHA256).Hash
        Add-Line ("SOURCE: {0} | {1} bytes | SHA256={2}" -f $file, (Get-Item $file).Length, $hash)
    } else {
        Add-Line "SOURCE MISSING: $file"
    }
}

Section '5. BEAMNG LOGS'
$logRoots = @(
    (Join-Path $Game 'logs'),
    $Game,
    (Join-Path $env:LOCALAPPDATA 'BeamNG'),
    (Join-Path $env:USERPROFILE 'Documents\BeamNG.drive'),
    (Join-Path $env:USERPROFILE 'Documents\BeamNG.drive\logs')
) | Select-Object -Unique

$logs = @()
foreach ($root in $logRoots) {
    if (Test-Path $root) {
        $found = Get-ChildItem $root -Recurse -File -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -match 'beamng.*\.log$|\.log$' }
        if ($found) { $logs += $found }
    }
}
$logs = @($logs | Sort-Object FullName -Unique | Sort-Object LastWriteTime -Descending | Select-Object -First 8)

if ($logs.Count -gt 0) {
    foreach ($log in $logs) {
        Add-Line ("LOG: {0} | {1} bytes | modified {2}" -f $log.FullName, $log.Length, $log.LastWriteTime)
        try {
            $hits = Select-String -Path $log.FullName -Pattern 'Earth2Road|updateBanner|EARTHNG TEST|e2r[/\\.]world|e2r[/\\.]updateBanner|Lua error|ERROR.*(lua|extension)|Failed to load.*(lua|extension)' -CaseSensitive:$false -ErrorAction SilentlyContinue |
                Select-Object -Last 100
            if ($hits) {
                foreach ($hit in $hits) {
                    Add-Line ("  {0}: {1}" -f $hit.LineNumber, $hit.Line.Trim())
                }
            } else {
                Add-Line '  No matching EarthNG/widget/Lua error lines found in this log.'
            }
        } catch {
            Add-Line ("  LOG READ ERROR: " + $_.Exception.Message)
        }
    }
} else {
    Add-Line 'No BeamNG log files found in the searched locations.'
}

Section '6. SUMMARY / WHAT THIS REPORT CAN PROVE'
Add-Line 'This report can prove which ZIP files exist, what they contain, and what the local logs mention.'
Add-Line 'A ZIP containing the widget does NOT by itself prove BeamNG loaded or executed it.'
Add-Line 'If logs contain no widget lines, that is not proof of failure unless the widget writes a startup log marker.'
Add-Line "Diagnostic finished: $(Get-Date -Format o)"

$Lines | Set-Content -Path $Report -Encoding UTF8
Write-Host ''
Write-Host "REPORT SAVED: $Report" -ForegroundColor Green
Write-Host 'Attach this single TXT report in the chat.' -ForegroundColor Yellow
Read-Host 'Press Enter to close'
