# BeamNG read-only performance diagnostics collector
# Compatible with Windows PowerShell 5.1 and PowerShell 7.
# Samples CPU, BeamNG process I/O/memory, physical-disk queue/latency and GPU engine/memory counters.
# Does not modify BeamNG, drivers, settings, or game files.

[CmdletBinding()]
param(
    [ValidateRange(1, 10)]
    [int]$IntervalSeconds = 1,
    [string]$OutputRoot = (Join-Path ([Environment]::GetFolderPath('Desktop')) 'BeamNG-Diagnostics')
)

$ErrorActionPreference = 'Continue'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$outDir = Join-Path $OutputRoot $stamp
New-Item -ItemType Directory -Path $outDir -Force | Out-Null

function Write-JsonLine {
    param([System.IO.StreamWriter]$Writer, [object]$Value)
    if ($null -ne $Value) {
        $Writer.WriteLine(($Value | ConvertTo-Json -Compress -Depth 6))
        $Writer.Flush()
    }
}

function Get-CimSafe {
    param([string]$ClassName)
    try { @(Get-CimInstance -ClassName $ClassName -ErrorAction Stop) }
    catch { @() }
}

$logicalCpu = [Environment]::ProcessorCount
$gameLog = Join-Path $env:LOCALAPPDATA 'BeamNG\BeamNG.drive\current\beamng.log'

$system = [ordered]@{
    capturedAt = (Get-Date).ToString('o')
    computer = $env:COMPUTERNAME
    os = (Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber, OSArchitecture)
    cpu = (Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed)
    gpu = @(Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion, DriverDate, PNPDeviceID)
    physicalDisks = @(Get-PhysicalDisk -ErrorAction SilentlyContinue | Select-Object FriendlyName, MediaType, BusType, HealthStatus, OperationalStatus, Size)
    systemDrive = (Get-Partition -DriveLetter C -ErrorAction SilentlyContinue | Get-Disk -ErrorAction SilentlyContinue | Select-Object Number, FriendlyName, BusType, HealthStatus, Size)
    logicalProcessorCount = $logicalCpu
    sampleIntervalSeconds = $IntervalSeconds
}
$system | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $outDir 'system.json') -Encoding UTF8

$writers = @{}
foreach ($name in 'samples','cpu','disk','gpu') {
    $writers[$name] = [System.IO.StreamWriter]::new((Join-Path $outDir "$name.jsonl"), $false, [System.Text.UTF8Encoding]::new($false))
}

Write-Host ''
Write-Host 'BeamNG Diagnostics Collector' -ForegroundColor Cyan
Write-Host "Output: $outDir"
Write-Host "Sampling interval: $IntervalSeconds sec"
Write-Host 'Waiting for BeamNG.drive.x64.exe...'
Write-Host 'Start the game and load Vermont. Recording begins automatically.'
Write-Host 'Drive fast through the forest, then stop for 15-20 seconds while the trees improve.'
Write-Host 'After the test, return to this window and press Ctrl+C.'
Write-Host ''

$started = $false
$startTime = Get-Date
$sampleCount = 0
$lastProcessRead = @{}
$lastDiskRead = @{}
$lastSampleAt = Get-Date

try {
    while ($true) {
        $now = Get-Date
        $game = Get-CimInstance Win32_Process -Filter "Name='BeamNG.drive.x64.exe'" -ErrorAction SilentlyContinue |
            Select-Object -First 1

        if (-not $game) {
            $game = Get-CimInstance Win32_Process -Filter "Name='BeamNG.drive.exe'" -ErrorAction SilentlyContinue |
                Select-Object -First 1
        }

        if (-not $game) {
            if ($started) {
                Write-Host 'BeamNG process ended. Finishing capture.'
                break
            }
            Start-Sleep -Seconds 1
            continue
        }

        if (-not $started) {
            $started = $true
            $startTime = $now
            Write-Host "Recording started. PID=$($game.ProcessId)" -ForegroundColor Green
        }

        $elapsed = [math]::Round(($now - $startTime).TotalSeconds, 2)
        $procPerf = Get-CimSafe 'Win32_PerfFormattedData_PerfProc_Process' |
            Where-Object { $_.IDProcess -eq $game.ProcessId } | Select-Object -First 1

        $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$($game.ProcessId)" -ErrorAction SilentlyContinue |
            Select-Object -First 1

        $readTotal = $null
        $writeTotal = $null
        if ($proc) {
            $readTotal = [double]$proc.ReadTransferCount
            $writeTotal = [double]$proc.WriteTransferCount
        }

        $readRate = $null
        if ($null -ne $readTotal) {
            if ($lastProcessRead.ContainsKey([string]$game.ProcessId)) {
                $readRate = [math]::Round(($readTotal - $lastProcessRead[[string]$game.ProcessId]) / [math]::Max(0.1, ($now - $lastSampleAt).TotalSeconds), 0)
            }
            $lastProcessRead[[string]$game.ProcessId] = $readTotal
        }

        $sample = [ordered]@{
            timestamp = $now.ToString('o')
            elapsedSeconds = $elapsed
            pid = [int]$game.ProcessId
            processName = $game.Name
            processCpuPercentRaw = if ($procPerf) { [double]$procPerf.PercentProcessorTime } else { $null }
            processCpuPercentNormalized = if ($procPerf) { [math]::Round(([double]$procPerf.PercentProcessorTime / [math]::Max(1,$logicalCpu)), 2) } else { $null }
            workingSetMB = if ($procPerf) { [math]::Round(([double]$procPerf.WorkingSetPrivate / 1MB), 1) } else { $null }
            threadCount = if ($procPerf) { [int]$procPerf.ThreadCount } else { $null }
            handleCount = if ($procPerf) { [int]$procPerf.HandleCount } else { $null }
            processReadBytesTotal = $readTotal
            processWriteBytesTotal = $writeTotal
            processReadBytesPerSecond = $readRate
        }
        Write-JsonLine $writers.samples $sample

        $cpuRows = Get-CimSafe 'Win32_PerfFormattedData_PerfOS_Processor'
        foreach ($row in $cpuRows) {
            Write-JsonLine $writers.cpu ([ordered]@{
                timestamp = $now.ToString('o')
                elapsedSeconds = $elapsed
                logicalProcessor = $row.Name
                busyPercent = [double]$row.PercentProcessorTime
            })
        }

        $diskRows = Get-CimSafe 'Win32_PerfFormattedData_PerfDisk_PhysicalDisk'
        foreach ($row in $diskRows) {
            Write-JsonLine $writers.disk ([ordered]@{
                timestamp = $now.ToString('o')
                elapsedSeconds = $elapsed
                diskInstance = $row.Name
                readBytesPerSecond = [double]$row.DiskReadBytesPersec
                avgReadLatencyMs = [math]::Round(([double]$row.AvgDisksecPerRead * 1000), 3)
                currentQueueLength = [double]$row.CurrentDiskQueueLength
                percentDiskTime = [double]$row.PercentDiskTime
            })
        }

        $gpuEngineRows = Get-CimSafe 'Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine'
        foreach ($row in $gpuEngineRows) {
            $instance = [string]$row.Name
            if ($instance -match "pid_$($game.ProcessId)(_|$)") {
                Write-JsonLine $writers.gpu ([ordered]@{
                    timestamp = $now.ToString('o')
                    elapsedSeconds = $elapsed
                    type = 'engine'
                    instance = $instance
                    utilizationPercent = [double]$row.UtilizationPercentage
                    dedicatedUsageBytes = $null
                    sharedUsageBytes = $null
                })
            }
        }

        $gpuMemoryRows = Get-CimSafe 'Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory'
        foreach ($row in $gpuMemoryRows) {
            if ([int]$row.ProcessID -eq [int]$game.ProcessId) {
                Write-JsonLine $writers.gpu ([ordered]@{
                    timestamp = $now.ToString('o')
                    elapsedSeconds = $elapsed
                    type = 'processMemory'
                    instance = $row.Name
                    utilizationPercent = $null
                    dedicatedUsageBytes = [double]$row.DedicatedUsage
                    sharedUsageBytes = [double]$row.SharedUsage
                })
            }
        }

        $sampleCount++
        if (($sampleCount % 10) -eq 0) {
            Write-Host ("Captured {0} samples ({1}s)..." -f $sampleCount, $elapsed)
        }

        $lastSampleAt = $now
        Start-Sleep -Seconds $IntervalSeconds
    }
}
finally {
    foreach ($writer in $writers.Values) {
        try { $writer.Flush(); $writer.Dispose() } catch {}
    }

    if (Test-Path -LiteralPath $gameLog) {
        Copy-Item -LiteralPath $gameLog -Destination (Join-Path $outDir 'beamng.log') -Force -ErrorAction SilentlyContinue
    }

    $summary = [ordered]@{
        finishedAt = (Get-Date).ToString('o')
        recordingStarted = $started
        samples = $sampleCount
        durationSeconds = if ($started) { [math]::Round(((Get-Date) - $startTime).TotalSeconds, 2) } else { 0 }
        gameLogCopied = (Test-Path -LiteralPath (Join-Path $outDir 'beamng.log'))
        note = 'GPU counters depend on Windows driver exposure. Missing gpu.jsonl rows do not mean zero GPU usage.'
    }
    $summary | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $outDir 'summary.json') -Encoding UTF8
    Write-Host ''
    Write-Host "Diagnostics saved to: $outDir" -ForegroundColor Green
    Write-Host "Samples: $sampleCount"
}
