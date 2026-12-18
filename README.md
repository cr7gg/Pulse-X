# Pulse-X
Pulse X is an independent, experimental Xbox Series compatibility project for Windows, developed by cr7gg with assistance from OpenAI Codex. Built upon VODKA, focusing on adaptive memory management and gaming performance.

Pulse X adds a Windows console launcher, an adaptive texture memory policy and local comparison tools to VODKA. Run the same route twice to see how the memory policy changes your results.

A patch and Windows build kit for [VODKA v0.7.7](https://github.com/skuza-oss/vodka/releases/tag/v0.7.7). The same executable is intended for RTX 30, 40 and 50 series GPUs, including the RTX 5090. It uses the active adapter’s changing memory budget. There is no model whitelist.

## Download the Windows test build

[Download Pulse X for Windows x64 with matching source](https://github.com/cr7gg/Pulse-X/actions/runs/50301547102/artifacts/17228523472) · [Build log](https://github.com/cr7gg/Pulse-X/actions/runs/50301547102) · [Tests](https://github.com/cr7gg/Pulse-X/actions/runs/50301547048)

**Experimental build [a2779e5](https://github.com/cr7gg/Pulse-X/commit/a2779e592822fe6a3bc006a607603f870344b8bb)** compiled on Windows and passed the package check. GTA VI gameplay, frame rate and hardware compatibility are unverified. VODKA provides the Xbox Series compatibility layer. No game files are included.

1. Sign in to GitHub and download the build artifact. GitHub lists its expiration as March 18, 2027.
2. Extract the download. Inside it, extract **Pulse-X-win64.zip** into a new folder. Keep the included source ZIP and SHA256SUMS.txt if redistributing.
3. Open **Pulse-X.exe** from the extracted folder. Option **3** checks the package files. Option **1** opens the launcher in adaptive mode. Use the launcher’s runtime setup and select your own Xbox Series title folder. Keep the shader directory and both VODKA executables together.

The SHA-256 of the inner **Pulse-X-win64.zip** is `77426e43719cd2b8e14111bc7c4368fbb2dc77e6926ee133d4848a566abc1312`. The developer tools below are only needed to compile from source.

## Build from source on Windows 11

1. Download the repository source using **Code → Download ZIP**. Right-click that ZIP, choose **Extract All** and use a short path such as C:\PulseX. Use a fresh folder if you tried an earlier version.
2. Open the extracted folder and run **Setup-Windows.cmd**. Python 3.10+ and Windows App Installer (WinGet) are required. Start as an ordinary user.
3. Review any proposed tool installations. Type **Y** if you want to install them. Select the C++ x64 desktop tools and Windows 11 SDK in Visual Studio Installer. Use Rustup’s default MSVC installation. If prompted to restart, restart and rerun setup.
4. When checks pass, type **Y** to attempt the build. This downloads the pinned upstream source and dependencies. The build runs the Rust tests before compiling the Windows runtime and launcher. It needs internet access and several GB of free space. If tools are already installed you can use **Build-Windows.cmd** directly.
5. A successful build creates **out/release/Pulse-X-win64.zip**, a matching source ZIP and checksums. Extract the entire portable ZIP to a new folder and open **Pulse-X.exe**. Choose **1** for adaptive or **2** for the original thresholds. Finish runtime setup in the launcher and point it to your own Xbox Series game folder. Keep game files outside the repository.

The helper checks common tool locations without permanently editing PATH. Tool installers can change PATH. The build expects Git, MSVC, the Windows SDK with DXC, Rust via rustup, Node.js 24, pnpm 11 and WebView2. Switch incompatible versions manually. When retrying after a failed compilation, move the previous out folder aside first. Keep the first error above the final status line.

## Alternative Windows build on GitHub

Open [Build Windows portable](https://github.com/cr7gg/Pulse-X/actions/workflows/windows.yml) and select **Run workflow**. The job also runs when the Windows workflow itself changes on main. It needs no game files. If successful it produces an artifact named Pulse-X-win64-with-source. The separate Verify Pulse X workflow tests setup and Rust pager decisions on each push. Neither workflow tests gameplay.

## What the launcher does

| Menu | Purpose |
| --- | --- |
| 1. Adaptive | Start VODKA with the changing memory thresholds |
| 2. Original | Use the original VODKA thresholds in the same build |
| 3. Check files | Check executable headers and the presence of a compiled shader |
| 4. Compare | Select two local text logs, original first, to compare peak sampled memory, over-budget samples and hitch messages |

Exit both processes before switching modes. Each log needs one matching Pulse X profile marker. If either file is incomplete or mixes sessions, the comparison can fail. No game data or raw logs are uploaded by this tool. Only compare equal-duration, completed runs. A smaller hitch count in an early crash does not indicate better performance.

## GPU test plan

| Targets | Suggested first test | Status |
| --- | --- | --- |
| RTX 30 series with 8 GB or more | Compare streaming stalls in one repeatable scene | Untested |
| RTX 40 series with 8 GB or more | Compare peak sampled usage and hitch counts | Untested |
| RTX 50 series including 5090 | Verify adapter selection and check for regressions with a large budget | Untested |
| RTX laptop GPUs with 6 GB | Check launch and sustained memory pressure separately | Below upstream minimum |

The [upstream requirements](https://github.com/skuza-oss/vodka/tree/v0.7.7#requirements) include 8 GB VRAM, Direct3D 12, enhanced barriers, Shader Model 6.6, Resource Binding Tier 3 and 32-lane waves. A model number alone cannot establish compatibility. Radeon support remains experimental upstream.

## Developers

From the kit root, run each command in order. Stop at the first failure.

```powershell
python -m unittest discover -s tests -v
python tools/prepare.py out/vodka
python tools/verify.py out/vodka
```

The preparation step checks the full release revision, creates a separate **pulse-x-auto** branch and stages the changes for inspection. A local Git clone can be selected with **--local**. The Rust tests compare the extracted old and new pager functions with constants from the same revision. The Python model tests are independent checks of the proposed math.

See [the memory policy and test procedure](PULSE-X.md). To summarize one local text log from the kit root, run the following command.

```powershell
python tools/report.py "D:\Logs\one-session.log"
```

The report omits original lines, file paths and account information. Use the same duration, settings and logging threshold for both runs. A log may not capture every spike.

## Credits

The VODKA, LARP and VIctory contributors retain credit for the compatibility layer. Pulse X adds the adaptive thresholds, comparison tests, launch helper, log summary and build automation. Developed with assistance from OpenAI Codex. The modifications are GPL-3.0-or-later. Preserve upstream notices and include complete matching source with distributed builds.

### Existing pinned checkout

If you already have a clean VODKA v0.7.7 checkout, the included Pulse-X-auto.patch is an alternative to the preparation script. Run `git apply --check path/to/Pulse-X-auto.patch` from that checkout. If successful, run `git apply path/to/Pulse-X-auto.patch` once and follow PULSE-X.md for the manual build. Use only one patching route.
