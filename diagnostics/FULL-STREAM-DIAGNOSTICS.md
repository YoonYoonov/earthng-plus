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

## Install the instrumented build

1. Close BeamNG completely.
2. Open PowerShell in your local repository folder:
   C:\Users\aleksei\Documents\Github Projects\earthng-plus
3. Check for local changes: git status --short. If it lists files you edited, stop and review them before pulling.
4. Update the development branch:
   git fetch origin
   git switch development
   git pull --ff-only origin development
   If the local development branch does not exist, use: git switch -c development --track origin/development
5. Install the updated Lua files into the currently installed official planet archive:
   py -3.13 install.py
   The installer creates a backup of the existing planet ZIP before replacing it. It overlays the repository's mod files; it does not rebuild private planet assets.
6. Restart BeamNG. The instrumented Lua code writes settings/earthng_stream_diagnostics.jsonl while the native EarthNG world is running.

## Run the Windows collector

1. Open a second Windows PowerShell window in the repository folder.
2. If script execution is blocked, allow scripts for this PowerShell process only:
   Set-ExecutionPolicy -Scope Process Bypass
3. Run:
   .\diagnostics\Run-Full-Stream-Diagnostics.ps1
4. Start BeamNG and load Vermont. Recording starts automatically when BeamNG appears.
5. Drive one continuous route. Hold 120, 160 and 210-220 km/h for at least 20 seconds each, then stop for 15-20 seconds. Do not change graphics settings or launch other heavy programs during the capture.
6. Return to PowerShell and press Ctrl+C after the recovery phase. The collector copies the game log and EarthNG telemetry, captures DXDiag/events and creates a ZIP.
7. Upload the ZIP from Desktop\BeamNG-Full-Diagnostics\<timestamp>\<timestamp>.zip.

## Notes

The Lua telemetry file is only created if the matching instrumented EarthNG build is active. The collector reports whether it found that file. Missing GPU or disk counters are unknown, not zero. No settings, drivers, registry keys or game data are modified by the collector. The installer backs up the existing planet ZIP before installing the patched files.
