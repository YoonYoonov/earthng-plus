# BeamNG diagnostics capture

This is a read-only Windows performance sampler for the tree LOD investigation.

## Run

1. Download this branch or just this script:
   `diagnostics/Collect-BeamNG-Diagnostics.ps1`
2. Open PowerShell (administrator is not normally required).
3. Run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
& "$env:USERPROFILE\Downloads\Collect-BeamNG-Diagnostics.ps1"
```

If the script is still inside the repository, adjust the path to its actual location.

The script waits for `BeamNG.drive.x64.exe`, then samples once per second. It records:
- BeamNG process CPU, private working set, threads, handles and cumulative I/O;
- per-logical-processor CPU load;
- physical-disk read throughput, read latency and queue length;
- GPU engine utilization and per-process GPU memory, when Windows exposes those counters;
- system, CPU, GPU, driver and physical-disk metadata;
- a copy of the BeamNG log at the end.

## Test sequence

- Start the script first.
- Launch BeamNG and load the Vermont map.
- Drive quickly through a forest for 60-90 seconds while the trees show the low-detail models.
- Stop in a forest clearing or safe place for 15-20 seconds, allowing the trees to switch to detailed models.
- Drive again for another 60 seconds.
- Return to PowerShell and press Ctrl+C.

The output folder is created on the Desktop under `BeamNG-Diagnostics\<timestamp>\`.

Send the entire timestamped folder as a ZIP. The capture does not modify game files, settings, drivers or the mod. GPU telemetry can be absent on some driver/Windows combinations; the CPU, process and disk logs remain useful.
