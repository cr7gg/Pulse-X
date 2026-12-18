# Pulse X • Adaptive GPU memory

This experimental patch targets the [VODKA v0.7.7 runtime](https://github.com/skuza-oss/vodka/commit/6a4f304a73eb96a7ba3504a956ec93f4d6527614). VODKA supplies the actual Xbox Series compatibility layer. No game data is included. Use a copy you are authorized to use.

## How it works

The upstream card-memory manager samples the active adapter's current DXGI budget, applies a lower launch cap if requested and deducts its own safety margin. Pulse X receives the resulting **target** in bytes at every elastic texture pool decision. The target can be far below the number printed on the GPU box.

Pulse X sets two different thresholds. It allows expansion only if the next step fits below the growth limit after accounting for reusable heap space. It requests pressure-driven trimming when current usage exceeds the trim limit and expansion did not win. The original step, allocation floor, ceiling and calm-period trimming stay in place. No live resources are explicitly freed by this patch.

| Example target | Extra growth margin | Growth limit | Trim limit |
| ---: | ---: | ---: | ---: |
| 5 GiB | 256 MiB | 4864 MiB | 4992 MiB |
| 8 GiB | 192 MiB | 8000 MiB | 8096 MiB |
| 12 GiB | 64 MiB | 12224 MiB | 12256 MiB |
| 16 GiB | 32 MiB | 16352 MiB | 16368 MiB |
| 24 GiB | 32 MiB | 24544 MiB | 24560 MiB |
| 32 GiB | 32 MiB | 32736 MiB | 32752 MiB |

The extra margin starts at one sixteenth of the target, capped at 256 MiB. That cap tapers by 32 MiB per GiB above 6 GiB down to 32 MiB. The trim margin is half the growth margin. Values outside 1–128 GiB use the original thresholds. These are design choices for testing. They do not reserve physical memory. Earlier trimming could reduce peak usage or cause extra texture reloads and stutter.

## Start and compare

Extract the full built package. Run **Pulse-X.exe** (or **Play-Pulse-X.cmd** as a fallback) and select **1** or **2**. The helper opens the upstream launcher. Install the required runtimes there. Exit both the launcher and game before changing profiles. If the launcher resets your environment, drag your Xbox Series title executable onto Play-Pulse-X.cmd to request the direct Series S command instead. Do not use the helper in an unpatched VODKA installation.

The profile is read once per process. An unset PULSE_X_PROFILE or **auto** selects adaptive mode. **off** and unknown values retain the original thresholds. **6g** retains the older experiment up to a target of 6 GiB. The first usable pager decision logs **Pulse X first pager sample** with the selected mode and initial limits. Check the log for **Auto** or **Stock** before comparing. Missing data cannot confirm which mode ran.

For a fair comparison, keep the same save, route, resolution, driver, upscaler, cache state and frame generation setting. Try 20 minutes per run, alternate order and use at least three pairs. Record crashes, missing geometry and texture pop-in alongside logged memory peaks and hitch counts. Report the actual GPU, dedicated memory, driver version and measured duration. Do not publish raw logs or game files. A successful build or launch alone does not establish stable gameplay.

## Building a patched upstream checkout directly

The kit runs the upstream portable build for you. For an already patched checkout, use Windows x64, Rust via rustup, Visual Studio C++ x64 tools, Windows SDK with DXC, Node.js 24, pnpm 11 and WebView2. From the modified VODKA root, run these commands individually.

```powershell
cargo test --locked --manifest-path crates/larp-gpu/Cargo.toml --lib pulse_x
.\scripts\build-release.ps1 -AllowDirty -SkipInstaller
```

For a manual checkout build, compile the Pulse X console launcher from the same root after the portable build completes.

```powershell
rustc --edition=2021 -O pulse_launcher.rs -o dist\vodka-win64\Pulse-X.exe
.\dist\vodka-win64\Pulse-X.exe --check
```

The manual commands above add the executable to the folder only. The kit's Build-Windows.cmd produces the combined ZIP. To compare two text logs from the extracted combined release, use ` .\Pulse-X.exe --compare stock.log auto.log `. Each log must contain a single profile marker in the correct order. The comparison uses sampled values and counts messages, not frame rates.

Keep the generated shaders and DLLs next to both executables. For direct builds copy Play-Pulse-X.cmd and this guide into the extracted release. Keep the matching source including shader sources, launcher code and build scripts for distribution.

## Attribution

Upstream [VODKA](https://github.com/skuza-oss/vodka), LARP and VIctory authors retain credit for game compatibility, graphics and audio. Pulse X is an independent modification developed with assistance from OpenAI Codex under GPL-3.0-or-later. Retain the upstream license and third-party notices.
