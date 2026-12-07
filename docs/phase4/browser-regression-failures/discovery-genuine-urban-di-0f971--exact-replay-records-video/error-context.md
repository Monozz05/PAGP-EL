# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: discovery.spec.ts >> genuine urban discovery execution remains interactive and exact replay records video
- Location: e2e\discovery.spec.ts:158:1

# Error details

```
Error: browserContext.newPage: Executable doesn't exist at C:\Users\Manjo\AppData\Local\ms-playwright\ffmpeg-1013\ffmpeg-win64.exe
╔═════════════════════════════════════════════════════════════════╗
║ Video rendering requires ffmpeg binary.                         ║
║ Downloading it will not affect any of the system-wide settings. ║
║ Please run the following command:                               ║
║                                                                 ║
║     npx playwright install ffmpeg                               ║
║                                                                 ║
║ <3 Playwright Team                                              ║
╚═════════════════════════════════════════════════════════════════╝
```

# Page snapshot

```yaml
- generic [ref=e3]:
  - banner [ref=e4]:
    - link "WAVE TWINIncremental research" [ref=e5] [cursor=pointer]:
      - /url: /?workspace=research
    - navigation [ref=e6]:
      - link "Dynamic lab" [ref=e7] [cursor=pointer]:
        - /url: /?workspace=dynamic
      - link "Scene studio" [ref=e8] [cursor=pointer]:
        - /url: /?workspace=static
    - generic [ref=e9]: Local ENU / 3.5 GHz
  - main [ref=e10]:
    - complementary [ref=e11]:
      - button "Collapse controls" [ref=e12] [cursor=pointer]
      - heading "Simulation method" [level=2] [ref=e13]
      - generic [ref=e14]:
        - text: Scenario
        - combobox "Research scenario" [ref=e15]:
          - option "CONTROLLED | unchanged free space"
          - option "CONTROLLED | two moving free-space receivers"
          - option "CONTROLLED | supported planar reflection"
          - option "CONTROLLED | reflection leaves finite face"
          - option "CONTROLLED | LOS blockage and restoration"
          - option "CONTROLLED | reflected segment obstruction"
          - option "CONTROLLED | initially absent LOS appears"
          - option "Indiranagar | LOS-only moving receiver"
          - option "Indiranagar | reflection fallback evaluation"
          - option "Indiranagar | held-out mounted LOS trajectory"
          - option "CONTROLLED | receiver emerges beyond wall"
          - option "CONTROLLED | reflection enters finite wall"
          - option "CONTROLLED | reflected segment blocks and restores"
          - option "CONTROLLED | reflection crosses triangulation seam"
          - option "Indiranagar | near-link reflection development" [selected]
          - option "Indiranagar | frozen held-out near-link motion"
      - generic [ref=e16]:
        - text: Method
        - combobox "Research method" [ref=e17]:
          - option "FULL / Sionna every frame"
          - option "REFIT / independent physics"
          - option "DISCOVER / validated candidate search" [selected]
          - option "DISTANCE / approximate"
      - generic [ref=e18]:
        - generic [ref=e19]:
          - text: Search mode
          - combobox "Search mode" [ref=e20]:
            - option "Exhaustive CPU reference"
            - option "Conservative geometric filtering" [selected]
            - option "Bounded deterministic ranking"
        - paragraph [ref=e21]: LOS checked independently. Budget limits reflection attempts, not wall time. Static planar surfaces only; unsupported cases retain FULL fallback.
      - generic [ref=e22]:
        - text: Refresh every N frames (0 disables)
        - spinbutton "Refresh interval" [ref=e23]: "0"
      - generic [ref=e24]:
        - checkbox "Refresh on invalidation" [ref=e25]
        - text: Refresh on invalidation
      - paragraph [ref=e26]: LOS and one static planar reflection. Between full solves, newly available paths may be missing.
      - button "Compute recording" [ref=e27] [cursor=pointer]
      - heading "Recorded runs" [level=2] [ref=e28]
      - button "Load older recordings" [ref=e29] [cursor=pointer]
      - combobox "Research recording" [ref=e30]:
        - option "Choose a recording"
        - option "p4-urban-near-reflections / DISCOVER / off / b8f4cae" [selected]
        - option "p4-urban-heldout-reflections / DISCOVER / off / 181430Z"
        - option "p4-urban-heldout-reflections / REFIT / off / 181430Z"
        - option "p4-urban-heldout-reflections / FULL / off / 181430Z"
        - option "p4-urban-near-reflections / FULL / off / 181430Z"
        - option "p4-urban-near-reflections / REFIT / off / 181430Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 181430Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 181430Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 181430Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 181430Z"
        - option "p4-urban-near-reflections / REFIT / off / 181430Z"
        - option "p4-urban-near-reflections / FULL / off / 181430Z"
        - option "p4-urban-near-reflections / FULL / off / 181430Z"
        - option "p4-urban-near-reflections / REFIT / off / 181430Z"
        - option "p4-urban-near-reflections / REFIT / 4 / 181430Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 181430Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 181430Z"
        - option "p4-urban-near-reflections / DISCOVER / 4 / 181430Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 181430Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 181430Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 181430Z"
        - option "p3-urban-reflections / DISCOVER / off / 181430Z"
        - option "p3-urban-reflections / REFIT / off / 181430Z"
        - option "p3-urban-reflections / FULL / off / 181430Z"
        - option "p3-urban-los / FULL / off / 181430Z"
        - option "p3-urban-los / REFIT / off / 181430Z"
        - option "p3-urban-los / DISCOVER / off / 181430Z"
        - option "p3-moving-free / DISCOVER / off / 181430Z"
        - option "p3-moving-free / REFIT / off / 181430Z"
        - option "p3-moving-free / FULL / off / 181430Z"
        - option "p4-seam / FULL / off / 181430Z"
        - option "p4-seam / REFIT / off / 181430Z"
        - option "p4-seam / DISCOVER / off / 181430Z"
        - option "p4-reflection-restoration / DISCOVER / 4 / 181430Z"
        - option "p4-reflection-restoration / REFIT / 4 / 181430Z"
        - option "p4-reflection-restoration / DISCOVER / off / 181430Z"
        - option "p4-reflection-restoration / REFIT / off / 181430Z"
        - option "p4-reflection-restoration / FULL / off / 181430Z"
        - option "p4-reflection-entry / FULL / off / 181430Z"
        - option "p4-reflection-entry / REFIT / off / 181430Z"
        - option "p4-reflection-entry / DISCOVER / off / 181430Z"
        - option "p4-reflection-entry / DISCOVER / off / 181430Z"
        - option "p4-reflection-entry / DISCOVER / off / 181430Z"
        - option "p4-reflection-entry / DISCOVER / off / 181430Z"
        - option "p4-reflection-entry / REFIT / off / 181430Z"
        - option "p4-reflection-entry / FULL / off / 181430Z"
        - option "p4-reflection-entry / FULL / off / 181430Z"
        - option "p4-reflection-entry / REFIT / off / 181430Z"
        - option "p4-reflection-entry / REFIT / 4 / 181430Z"
        - option "p4-reflection-entry / DISCOVER / off / 181430Z"
        - option "p4-reflection-entry / DISCOVER / off / 181430Z"
        - option "p4-reflection-entry / DISCOVER / 4 / 181430Z"
        - option "p4-reflection-entry / DISCOVER / off / 181430Z"
        - option "p4-reflection-entry / DISCOVER / off / 181430Z"
        - option "p4-reflection-entry / DISCOVER / off / 181430Z"
        - option "p3-los-obstruction / DISCOVER / 4 / 181430Z"
        - option "p3-los-obstruction / REFIT / 4 / 181430Z"
        - option "p3-los-obstruction / DISCOVER / off / 181430Z"
        - option "p3-los-obstruction / REFIT / off / 181430Z"
        - option "p3-los-obstruction / FULL / off / 181430Z"
        - option "p3-los-birth / FULL / off / 181430Z"
        - option "p3-los-birth / REFIT / off / 181430Z"
        - option "p3-los-birth / DISCOVER / off / 181430Z"
        - option "p3-los-birth / REFIT / 4 / 181430Z"
        - option "p3-los-birth / DISCOVER / 4 / 181430Z"
        - option "p4-receiver-los-birth / DISCOVER / off / 181430Z"
        - option "p4-receiver-los-birth / REFIT / off / 181430Z"
        - option "p4-receiver-los-birth / FULL / off / 181430Z"
        - option "p3-los-birth / FULL / off / 181213Z"
        - option "p3-los-birth / REFIT / off / 181213Z"
        - option "p3-los-birth / DISCOVER / off / 181213Z"
        - option "p3-los-birth / REFIT / 4 / 181213Z"
        - option "p3-los-birth / DISCOVER / 4 / 181213Z"
        - option "p4-receiver-los-birth / DISCOVER / off / 181213Z"
        - option "p4-receiver-los-birth / REFIT / off / 181213Z"
        - option "p4-receiver-los-birth / FULL / off / 181213Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 181055Z"
        - option "p4-reflection-entry / DISCOVER / off / 181055Z"
        - option "p3-los-birth / DISCOVER / off / 181055Z"
        - option "p3-urban-reflections / REFIT / 4 / 175955Z"
        - option "p3-urban-reflections / REFIT / off / 175955Z"
        - option "p3-urban-reflections / FULL / off / 175955Z"
        - option "p3-los-birth / REFIT / 4 / 175955Z"
        - option "p3-los-birth / REFIT / off / 175955Z"
        - option "p3-los-birth / FULL / off / 175955Z"
        - option "p3-reflection-blocker / REFIT / 4 / 175955Z"
        - option "p3-reflection-blocker / REFIT / off / 175955Z"
        - option "p3-reflection-blocker / FULL / off / 175955Z"
        - option "p3-planar-motion / REFIT / 4 / 175955Z"
        - option "p3-planar-motion / REFIT / off / 175955Z"
        - option "p3-planar-motion / FULL / off / 175955Z"
        - option "p3-stationary-free / REFIT / 4 / 171217Z"
        - option "p3-stationary-free / REFIT / 4 / a56480a"
        - option "p3-stationary-free / REFIT / 4 / 9914582"
        - option "p3-stationary-free / REFIT / 4 / cfc4663"
        - option "p3-urban-heldout-los / DISTANCE / 4 / 164652Z"
        - option "p3-urban-heldout-los / REFIT / 4 / 164652Z"
        - option "p3-urban-heldout-los / FULL / off / 164652Z"
        - option "p3-urban-seed-173 / FULL / off / 164652Z"
        - option "p3-urban-seed-37 / FULL / off / 164652Z"
        - option "p3-urban-reflections / FULL / off / 164652Z"
      - paragraph [ref=e31]: completed / 17 of 17 frames
      - text: Every requested authoritative state committed
      - heading "Rendering" [level=2] [ref=e32]
      - generic [ref=e33]:
        - text: Quality
        - combobox "Quality" [ref=e34]:
          - option "Performance"
          - option "Balanced" [selected]
          - option "Ultra"
      - generic [ref=e35]:
        - text: Path colour
        - combobox "Path colour" [ref=e36]:
          - option "Kind"
          - option "Gain"
          - option "Delay" [selected]
          - option "Provenance"
          - option "Validation"
      - generic [ref=e37]:
        - checkbox "Rejected candidate diagnostics" [ref=e38]
        - text: Rejected candidate diagnostics
      - generic [ref=e39]:
        - checkbox "Candidate search diagnostics" [ref=e40]
        - text: Candidate search diagnostics
      - generic [ref=e41]:
        - text: Follow entity
        - combobox "Follow entity" [ref=e42]:
          - option "Free camera" [selected]
          - option "tx-01"
          - option "rx-01"
      - paragraph [ref=e43]: OpenStreetMap urban geometryANGLE (AMD, AMD Radeon(TM) Graphics (0x00001638) Direct3D11 vs_5_0 ps_5_0, D3D11)
    - generic [ref=e44]:
      - generic [ref=e45]:
        - strong [ref=e46]: Indiranagar | near-link reflection development
        - generic [ref=e47]:
          - button "Perspective" [ref=e48] [cursor=pointer]
          - button "Top-down" [ref=e49] [cursor=pointer]
          - button "Street" [ref=e50] [cursor=pointer]
      - generic "Active path legend" [ref=e55]:
        - generic [ref=e56]: Low delay
        - generic [ref=e57]: High delay (current paths)
      - generic [ref=e58]:
        - button "Play replay" [ref=e59] [cursor=pointer]
        - button "Reset" [ref=e60] [cursor=pointer]
        - slider "Research frame" [active] [ref=e61]: "1"
        - status [ref=e62]: Frame 1 / 0.25 s
        - combobox "Playback speed" [ref=e63]:
          - option "0.25x"
          - option "0.5x"
          - option "1x" [selected]
          - option "2x"
          - option "4x"
      - generic [ref=e64]:
        - text: "DISCOVER: 3 reused / 0 fresh / 0 invalidated / 0 FULL calls / 0 discovered / 0 restored"
        - generic [ref=e65]: Supported static candidate search; not physical completeness
    - complementary [ref=e66]:
      - heading "Path topology" [level=2] [ref=e67]
      - combobox "Inspect path" [ref=e68]:
        - option "Select a current path" [selected]
        - option "los / rx-01 / topo-2a274d3b648dce1d593ce003"
        - option "specular / rx-01 / topo-2107a17a6b44df319bdc6869"
        - option "specular / rx-01 / topo-2899ae64231512eed770b331"
      - generic [ref=e69]:
        - heading "Discovery search" [level=2] [ref=e70]
        - paragraph [ref=e71]: filtered / executed
        - generic [ref=e72]:
          - term [ref=e73]: Surfaces considered / safely filtered
          - definition [ref=e74]: 1219 / 1196
          - term [ref=e75]: Reflection attempts / visibility checks
          - definition [ref=e76]: 23 / 24
          - term [ref=e77]: Accepted / duplicate / rejected
          - definition [ref=e78]: 0 / 3 / 21
          - term [ref=e79]: Budget
          - definition [ref=e80]: Not truncated; configured 64 reflection attempts in bounded mode
      - heading "Paired comparison" [level=2] [ref=e81]
      - generic [ref=e82]:
        - text: Matching comparison recording
        - combobox "Reference recording" [ref=e83]:
          - option "No overlay" [selected]
          - option "FULL / p4-p4-urban-near-reflections-full-r2-20261206T181430Z"
          - option "REFIT / p4-p4-urban-near-reflections-refit-off-r2-20261206T181430Z"
          - option "REFIT / p4-p4-urban-near-reflections-refit-off-r1-20261206T181430Z"
          - option "FULL / p4-p4-urban-near-reflections-full-r1-20261206T181430Z"
          - option "FULL / p4-p4-urban-near-reflections-full-r0-20261206T181430Z"
          - option "REFIT / p4-p4-urban-near-reflections-refit-off-r0-20261206T181430Z"
          - option "REFIT / p4-p4-urban-near-reflections-refit-k4-r0-20261206T181430Z"
      - paragraph [ref=e84]: Identical physical configuration, clock and seed required. Numerical reference, not field validation.
      - group [ref=e85]:
        - generic "Measured component timings" [ref=e86]
```

# Test source

```ts
  117 |   await expect(page.getByTestId("research-comparison")).toContainText(
  118 |     "REFIT / DISCOVER",
  119 |   );
  120 |   await expect(page.getByTestId("research-comparison")).toContainText(
  121 |     "not ground truth",
  122 |   );
  123 |   await shot(page, "12-refit-versus-discover");
  124 |   const mismatch = await request.post(api + "/compare", {
  125 |     data: {
  126 |       reference_run_id: recording("p3-los-birth", "full").id,
  127 |       method_run_id: run.id,
  128 |       frame_index: 7,
  129 |     },
  130 |   });
  131 |   expect(mismatch.status()).toBe(409);
  132 |   await open(page, "p3-los-birth");
  133 |   await seek(page, 1);
  134 |   await page.getByLabel("Selected candidate").selectOption({ index: 0 });
  135 |   await expect(page.getByTestId("candidate-inspector")).toContainText(
  136 |     "segment_obstructed",
  137 |   );
  138 |   await page.getByTestId("candidate-inspector").scrollIntoViewIfNeeded();
  139 |   await shot(page, "08-rejected-candidate");
  140 |   await open(page, "p4-reflection-entry", "discover-budget-0");
  141 |   await seek(page, 7);
  142 |   await expect(page.getByTestId("discovery-statistics")).toContainText(
  143 |     "TRUNCATED",
  144 |   );
  145 |   await page.getByLabel("Candidate budget").scrollIntoViewIfNeeded();
  146 |   await page.getByTestId("discovery-statistics").scrollIntoViewIfNeeded();
  147 |   await shot(page, "10-search-budget");
  148 |   await page.getByLabel("Candidate search diagnostics").uncheck();
  149 |   await open(page, "p3-urban-reflections");
  150 |   await seek(page, 1);
  151 |   await expect(page.locator(".research-inspector")).toContainText(
  152 |     "near_grazing_outside_verified_reuse_domain",
  153 |   );
  154 |   await shot(page, "15-grazing-fallback");
  155 |   expect(errors).toEqual([]);
  156 | });
  157 | 
  158 | test("genuine urban discovery execution remains interactive and exact replay records video", async ({
  159 |   page,
  160 |   browser,
  161 | }) => {
  162 |   test.setTimeout(100_000);
  163 |   await page.goto("/?workspace=research");
  164 |   await open(page, "p4-urban-near-reflections");
  165 |   await page.evaluate(() => window.waveTwinCity!.orbit(600));
  166 |   const posted = page.waitForResponse(
  167 |     (r) =>
  168 |       r.url().endsWith("/api/research/runs") && r.request().method() === "POST",
  169 |   );
  170 |   await page
  171 |     .getByRole("button", { name: "Compute recording", exact: true })
  172 |     .click();
  173 |   const submitted = await (await posted).json();
  174 |   await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  175 |   const orbit = page.evaluate(() => window.waveTwinCity!.orbit(45000));
  176 |   const started = performance.now();
  177 |   await page.getByLabel("Path colour").selectOption("Delay");
  178 |   await expect(page.getByLabel("Path colour")).toHaveValue("Delay");
  179 |   const interactionMs = performance.now() - started;
  180 |   await expect(page.locator(".research-config")).toContainText(
  181 |     "completed / 17 of 17 frames",
  182 |     { timeout: 90000 },
  183 |   );
  184 |   await page.evaluate(() => window.waveTwinCity!.stopOrbit());
  185 |   await orbit;
  186 |   const metrics = await page.evaluate(() => window.waveTwinCity!.snapshot());
  187 |   const samples = [...metrics.frameTimesMs].sort((a, b) => a - b);
  188 |   const mean = samples.reduce((a, b) => a + b, 0) / samples.length;
  189 |   await writeFile(
  190 |     path.join(evidence, "discovery-renderer.json"),
  191 |     JSON.stringify(
  192 |       {
  193 |         run: submitted.id,
  194 |         scope:
  195 |           "Actual render callbacks during complete DISCOVER worker lifecycle including initialization; independent of solver update rate",
  196 |         interactionMs,
  197 |         mean_camera_fps: 1000 / mean,
  198 |         median_ms: samples[Math.floor(samples.length * 0.5)],
  199 |         p95_ms: samples[Math.floor(samples.length * 0.95)],
  200 |         ...metrics,
  201 |       },
  202 |       null,
  203 |       2,
  204 |     ),
  205 |   );
  206 |   expect(samples.length).toBeGreaterThan(30);
  207 |   expect(1000 / mean).toBeGreaterThanOrEqual(30);
  208 |   await seek(page, 1);
  209 |   await expect(page.locator(".research-accounting")).toContainText("3 reused");
  210 |   const context = await browser.newContext({
  211 |     viewport: { width: 1440, height: 1000 },
  212 |     recordVideo: {
  213 |       dir: path.join(evidence, "video-source"),
  214 |       size: { width: 1440, height: 1000 },
  215 |     },
  216 |   });
> 217 |   const replay = await context.newPage();
      |                                ^ Error: browserContext.newPage: Executable doesn't exist at C:\Users\Manjo\AppData\Local\ms-playwright\ffmpeg-1013\ffmpeg-win64.exe
  218 |   await replay.goto("http://127.0.0.1:4173/?workspace=research");
  219 |   await open(replay, "p4-urban-heldout-reflections");
  220 |   await replay.getByLabel("Path colour").selectOption("Provenance");
  221 |   await replay
  222 |     .getByRole("button", { name: "Play replay", exact: true })
  223 |     .click();
  224 |   await replay.waitForTimeout(2800);
  225 |   await replay
  226 |     .getByRole("button", { name: "Pause replay", exact: true })
  227 |     .click();
  228 |   await seek(replay, 10);
  229 |   await shot(replay, "13-urban-discovery-playback");
  230 |   await replay.waitForTimeout(1000);
  231 |   const video = replay.video();
  232 |   await context.close();
  233 |   await video!.saveAs(path.join(evidence, "urban-discovery-playback.webm"));
  234 | });
  235 | 
```