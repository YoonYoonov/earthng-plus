# Full BeamNG + EarthNG diagnostics (read-only, Windows PowerShell 5.1+)
param([ValidateRange(500,5000)][int]$IntervalMs=1000)
$ErrorActionPreference='Continue'
$root=Join-Path ([Environment]::GetFolderPath('Desktop')) 'BeamNG-Full-Diagnostics'
$dir=Join-Path $root (Get-Date -Format 'yyyyMMdd-HHmmss')
New-Item -ItemType Directory -Force $dir | Out-Null
$gameRoot=Join-Path $env:LOCALAPPDATA 'BeamNG\BeamNG.drive\current'
$names=@('BeamNG.drive.x64','BeamNG.drive')
$files=@{}
foreach($n in 'samples','cpu','disk','gpu','memory','processes','network'){$files[$n]=Join-Path $dir "$n.jsonl";New-Item -ItemType File -Force $files[$n]|Out-Null}
function Add-Line($path,$value){if($null -ne $value){[IO.File]::AppendAllText($path,(($value|ConvertTo-Json -Compress -Depth 8)+[Environment]::NewLine),[Text.UTF8Encoding]::new($false))}}
function Safe-Cim($class){try{@(Get-CimInstance $class -ErrorAction Stop)}catch{@()}}
$os=Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
[ordered]@{
 capturedAt=(Get-Date).ToString('o');os=($os|Select-Object Caption,Version,BuildNumber,OSArchitecture,LastBootUpTime,TotalVisibleMemorySize,FreePhysicalMemory)
 cpu=(Safe-Cim Win32_Processor|Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed)
 gpu=(Safe-Cim Win32_VideoController|Select-Object Name,AdapterRAM,DriverVersion,DriverDate,VideoProcessor,PNPDeviceID)
 displayDrivers=(Safe-Cim Win32_PnPSignedDriver|Where-Object DeviceClass -eq 'DISPLAY'|Select-Object DeviceName,DriverVersion,DriverDate,Manufacturer)
 physicalDisks=(Get-PhysicalDisk -ErrorAction SilentlyContinue|Select-Object FriendlyName,MediaType,BusType,HealthStatus,OperationalStatus,Size,FirmwareVersion)
 diskDrives=(Safe-Cim Win32_DiskDrive|Select-Object Model,MediaType,InterfaceType,Size,Status,DeviceID)
 volumes=(Safe-Cim Win32_LogicalDisk|Select-Object DeviceID,DriveType,FileSystem,Size,FreeSpace)
 powerPlan=(powercfg /getactivescheme|Out-String).Trim();intervalMs=$IntervalMs
}|ConvertTo-Json -Depth 8|Set-Content (Join-Path $dir 'system.json') -Encoding UTF8
Write-Host "Output: $dir" -ForegroundColor Cyan
Write-Host 'Load Vermont. Drive 120, 160 and 210-220 km/h for at least 20 seconds each; then stop 15-20 seconds.'
Write-Host 'Recording starts when BeamNG appears. After the test return here and press Ctrl+C.'
$start=Get-Date;$last=Get-Date;$count=0;$started=$false;$read=@{};$write=@{}
try{
 while($true){
  $now=Get-Date;$games=@(Get-Process -ErrorAction SilentlyContinue|Where-Object{$_.ProcessName -in $names})
  if(!$games){if($started){break};Start-Sleep -Milliseconds 500;continue}
  if(!$started){$started=$true;$start=$now;Write-Host 'Recording started' -ForegroundColor Green}
  $elapsed=($now-$start).TotalSeconds;$dt=[math]::Max(.05,($now-$last).TotalSeconds)
  foreach($g in $games){
   $p=Get-CimInstance Win32_Process -Filter "ProcessId=$($g.Id)" -ErrorAction SilentlyContinue
   $perf=Safe-Cim Win32_PerfFormattedData_PerfProc_Process|Where-Object IDProcess -eq $g.Id|Select-Object -First 1
   $rb=$null;$wb=$null;$rr=$null;$wr=$null
   if($p){$rb=[double]$p.ReadTransferCount;$wb=[double]$p.WriteTransferCount;if($read.ContainsKey("$($g.Id)")){$rr=($rb-$read["$($g.Id)"])/$dt};if($write.ContainsKey("$($g.Id)")){$wr=($wb-$write["$($g.Id)"])/$dt};$read["$($g.Id)"]=$rb;$write["$($g.Id)"]=$wb}
   Add-Line $files.samples ([ordered]@{time=$now.ToString('o');elapsed=$elapsed;pid=$g.Id;cpuRaw=if($perf){$perf.PercentProcessorTime}else{$null};cpuNormalized=if($perf){[math]::Round($perf.PercentProcessorTime/[Environment]::ProcessorCount,2)}else{$null};workingSet=$g.WorkingSet64;privateBytes=$g.PrivateMemorySize64;threads=$g.Threads.Count;handles=$g.HandleCount;readTotal=$rb;writeTotal=$wb;readBps=$rr;writeBps=$wr;responding=$g.Responding})
   try{Add-Line $files.processes ([ordered]@{time=$now.ToString('o');pid=$g.Id;threads=@($g.Threads|ForEach-Object{[ordered]@{id=$_.Id;state=[string]$_.ThreadState;wait=if($_.ThreadState -eq 'Wait'){[string]$_.WaitReason}else{$null};cpuMs=$_.TotalProcessorTime.TotalMilliseconds}})})}catch{}
  }
  foreach($r in Safe-Cim Win32_PerfFormattedData_PerfOS_Processor){Add-Line $files.cpu ([ordered]@{time=$now.ToString('o');elapsed=$elapsed;core=$r.Name;busy=$r.PercentProcessorTime;interrupt=$r.PercentInterruptTime;dpc=$r.PercentDPCTime})}
  foreach($r in Safe-Cim Win32_PerfFormattedData_PerfDisk_PhysicalDisk){Add-Line $files.disk ([ordered]@{time=$now.ToString('o');elapsed=$elapsed;disk=$r.Name;readBps=$r.DiskReadBytesPersec;writeBps=$r.DiskWriteBytesPersec;readLatencyMs=$r.AvgDisksecPerRead*1000;writeLatencyMs=$r.AvgDisksecPerWrite*1000;queue=$r.CurrentDiskQueueLength;active=$r.PercentDiskTime})}
  foreach($r in Safe-Cim Win32_PerfFormattedData_PerfOS_Memory){Add-Line $files.memory ([ordered]@{time=$now.ToString('o');elapsed=$elapsed;available=$r.AvailableBytes;committed=$r.CommittedBytes;commitLimit=$r.CommitLimit;cache=$r.CacheBytes;pagesPerSec=$r.PagesPersec;pageReads=$r.PageReadsPersec;pageWrites=$r.PageWritesPersec})}
  foreach($r in Safe-Cim Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine){foreach($g in $games){if($r.Name -match "pid_$($g.Id)(_|$)"){Add-Line $files.gpu ([ordered]@{time=$now.ToString('o');elapsed=$elapsed;pid=$g.Id;type='engine';instance=$r.Name;utilization=$r.UtilizationPercentage})}}}
  foreach($r in Safe-Cim Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory){foreach($g in $games){if($r.ProcessID -eq $g.Id){Add-Line $files.gpu ([ordered]@{time=$now.ToString('o');elapsed=$elapsed;pid=$g.Id;type='memory';dedicated=$r.DedicatedUsage;shared=$r.SharedUsage})}}}
  foreach($r in Safe-Cim Win32_PerfFormattedData_Tcpip_NetworkInterface){Add-Line $files.network ([ordered]@{time=$now.ToString('o');elapsed=$elapsed;name=$r.Name;rx=$r.BytesReceivedPersec;tx=$r.BytesSentPersec;rxErrors=$r.PacketsReceivedErrors;txErrors=$r.PacketsOutboundErrors})}
  $count++;if($count%20 -eq 0){Write-Host "Samples: $count; elapsed: $([math]::Round($elapsed,1))s"};$last=$now;Start-Sleep -Milliseconds $IntervalMs
 }
}finally{
 $end=Get-Date;$settings=Join-Path $gameRoot 'settings'
 if(Test-Path (Join-Path $gameRoot 'beamng.log')){Copy-Item (Join-Path $gameRoot 'beamng.log') (Join-Path $dir 'beamng.log') -Force}
 foreach($f in 'earthng_stream_diagnostics.jsonl','earthng_groundcover_diagnostics.jsonl','earthng_journal.json'){$src=Join-Path $settings $f;if(Test-Path $src){Copy-Item $src (Join-Path $dir $f) -Force}}
 $providers='Display','amdkmdag','amdwddmg','WHEA-Logger','disk','stornvme','storahci','Ntfs','Microsoft-Windows-DxgKrnl';$events=@()
 foreach($ln in 'System','Application'){try{$events+=Get-WinEvent -FilterHashtable @{LogName=$ln;StartTime=$start;EndTime=$end} -ErrorAction Stop|Where-Object{$_.ProviderName -in $providers -or $_.Level -le 3}|Select-Object TimeCreated,LogName,ProviderName,Id,LevelDisplayName,Message}catch{}}
 $events|ConvertTo-Json -Depth 6|Set-Content (Join-Path $dir 'events.json') -Encoding UTF8
 try{$dx=Join-Path $dir 'dxdiag.txt';Start-Process dxdiag.exe -ArgumentList @('/whql:off','/t',$dx) -Wait -WindowStyle Hidden}catch{}
 [ordered]@{started=$started;startTime=$start.ToString('o');endTime=$end.ToString('o');samples=$count;streamLog=(Test-Path (Join-Path $dir 'earthng_stream_diagnostics.jsonl'));gameLog=(Test-Path (Join-Path $dir 'beamng.log'));note='Missing performance counters mean unavailable, not zero.'}|ConvertTo-Json|Set-Content (Join-Path $dir 'summary.json') -Encoding UTF8
 try{Compress-Archive -Path (Join-Path $dir '*') -DestinationPath "$dir.zip" -Force}catch{}
 Write-Host "Saved: $dir" -ForegroundColor Green;Write-Host "ZIP: $dir.zip"
}
