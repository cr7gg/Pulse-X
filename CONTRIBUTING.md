# Testing Pulse X

The first milestone is a repeatable comparison between the original VODKA texture budget and Pulse X adaptive mode. A crash report is as useful as a successful run.

1. Build from a named commit and record the exact commit and VODKA version.
2. Use the same GPU, driver, save, route, graphics settings, cache state and session duration. Close both processes between runs.
3. Choose mode 2 for the original policy, then mode 1 for adaptive. Alternate the order in later pairs. Keep separate text logs.
4. Use option 4 to compare completed sessions. Record time to crash separately. Check for texture pop-in, missing objects and severe stalls.
5. Share the summary in a GitHub issue. Remove any personal details. Keep game files, saves, screenshots containing account details and raw logs private.

## Issue template

- Pulse X commit and VODKA version
- Windows version, GPU, dedicated VRAM, driver, CPU and RAM
- Console profile, resolution, upscaler, frame generation and ray tracing
- Route and time played for each run
- Completed, crashed or failed to start
- Peak sampled memory, over-budget samples, total samples and hitch messages in each mode
- Visible glitches or steps to reproduce a problem

Mark synthetic data as synthetic. Report slowdowns and failed attempts alongside successes. Do not infer support for a whole GPU series from one result.
