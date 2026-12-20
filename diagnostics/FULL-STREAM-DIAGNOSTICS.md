# Full BeamNG + EarthNG streaming diagnostics

Read-only capture for the Vermont tree / geometry LOD delay.

## What it records

- Windows build, CPU, GPU, display driver, physical disk models, bus/media type, volumes and free space.
- DXDiag report and relevant System/Application events (display driver, WHEA, disk, NVMe, NTFS).
- Per-logical-core CPU, interrupt and DPC time.
- BeamNG CPU, working/private memory, thread list, handles, process read/write totals and rates.
- Physical disk throughput, queue, active time and read/write latency.
- System memory, commit, cache and paging.
- GPU engine and per-process dedicated/shared memory when Windows exposes the counters.
- Network interface throughput and errors.
- EarthNG Lua streaming telemetry every 0.5 seconds: speed, generation budget, wanted/queued/parked/waiting/failed tiles, current work stage, cached geometry layers, cache triangle/vertex counts, lost scenes/grass, per-stage generation time, source read/concat timing and slow generator resumes.
- Existing ground-cover diagnostics, when present.

## Run

1. Update the local repository to the latest development branch and install/build the matching mod so the patched native.lua and world.lua are active in BeamNG.
2. Open Windows PowerShell in the repository folder.
3. If needed, allow scripts for this PowerShell process only: Set-ExecutionPolicy -Scope Process Bypass
4. Run: .\diagnostics\Run-Full-Stream-Diagnostics.ps1
5. Start BeamNG and load Vermont. Recording starts automatically.
6. Drive one continuous route. Hold 120, 160 and 210-220 km/h for at least 20 seconds each, then stop for 15-20 seconds. Do not change graphics settings or launch other heavy programs during the capture.
7. Return to PowerShell and press Ctrl+C after the recovery phase. The collector copies the game log and EarthNG telemetry, captures DXDiag/events and creates a ZIP.
8. Upload the ZIP from Desktop\BeamNG-Full-Diagnostics\<timestamp>\<timestamp>.zip.

## Notes

The Lua telemetry file is only created if the matching patched EarthNG build is active. The collector reports whether it found that file. Missing GPU or disk counters are unknown, not zero. No settings, drivers, registry keys or game data are modified.
