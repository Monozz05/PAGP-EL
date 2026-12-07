# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: discovery.spec.ts >> discovery births, restoration, selected diagnostics, budgets and paired comparisons
- Location: e2e\discovery.spec.ts:42:1

# Error details

```
Test timeout of 100000ms exceeded.
```

```
Error: locator.scrollIntoViewIfNeeded: Test timeout of 100000ms exceeded.
Call log:
  - waiting for getByLabel('Reflection candidate budget')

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
          - option "CONTROLLED | reflection enters finite wall" [selected]
          - option "CONTROLLED | reflected segment blocks and restores"
          - option "CONTROLLED | reflection crosses triangulation seam"
          - option "Indiranagar | near-link reflection development"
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
            - option "Conservative geometric filtering"
            - option "Bounded deterministic ranking" [selected]
        - generic [ref=e21]:
          - text: Reflection candidate budget
          - spinbutton "Candidate budget" [ref=e22]: "0"
        - paragraph [ref=e23]: LOS checked independently. Budget limits reflection attempts, not wall time. Static planar surfaces only; unsupported cases retain FULL fallback.
      - generic [ref=e24]:
        - text: Refresh every N frames (0 disables)
        - spinbutton "Refresh interval" [ref=e25]: "0"
      - generic [ref=e26]:
        - checkbox "Refresh on invalidation" [ref=e27]
        - text: Refresh on invalidation
      - paragraph [ref=e28]: LOS and one static planar reflection. Between full solves, newly available paths may be missing.
      - button "Compute recording" [ref=e29] [cursor=pointer]
      - heading "Recorded runs" [level=2] [ref=e30]
      - button "Load older recordings" [ref=e31] [cursor=pointer]
      - combobox "Research recording" [ref=e32]:
        - option "Choose a recording"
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
        - option "p4-reflection-entry / DISCOVER / off / 181430Z" [selected]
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
      - paragraph [ref=e33]: completed / 17 of 17 frames
      - text: Every requested authoritative state committed
      - heading "Rendering" [level=2] [ref=e34]
      - generic [ref=e35]:
        - text: Quality
        - combobox "Quality" [ref=e36]:
          - option "Performance"
          - option "Balanced" [selected]
          - option "Ultra"
      - generic [ref=e37]:
        - text: Path colour
        - combobox "Path colour" [ref=e38]:
          - option "Kind"
          - option "Gain"
          - option "Delay"
          - option "Provenance" [selected]
          - option "Validation"
      - generic [ref=e39]:
        - checkbox "Rejected candidate diagnostics" [ref=e40]
        - text: Rejected candidate diagnostics
      - generic [ref=e41]:
        - checkbox "Candidate search diagnostics" [checked] [ref=e42]
        - text: Candidate search diagnostics
      - generic [ref=e43]:
        - text: Follow entity
        - combobox "Follow entity" [ref=e44]:
          - option "Free camera" [selected]
          - option "tx-01"
          - option "rx-01"
      - paragraph [ref=e45]: Controlled numerical fixtureANGLE (AMD, AMD Radeon(TM) Graphics (0x00001638) Direct3D11 vs_5_0 ps_5_0, D3D11)
    - generic [ref=e46]:
      - generic [ref=e47]:
        - strong [ref=e48]: CONTROLLED | reflection enters finite wall
        - generic [ref=e49]:
          - button "Perspective" [ref=e50] [cursor=pointer]
          - button "Top-down" [ref=e51] [cursor=pointer]
          - button "Street" [ref=e52] [cursor=pointer]
      - generic "Active path legend" [ref=e57]:
        - generic [ref=e58]: Fresh FULL
        - generic [ref=e59]: Continuing REFIT
        - generic [ref=e60]: New discovery
        - generic [ref=e61]: Restored
        - generic [ref=e62]: Approximate
        - generic [ref=e63]: Unsupported
        - generic [ref=e64]: "Red dashed: rejected, inactive"
      - generic [ref=e65]:
        - button "Play replay" [ref=e66] [cursor=pointer]
        - button "Reset" [ref=e67] [cursor=pointer]
        - slider "Research frame" [active] [ref=e68]: "7"
        - status [ref=e69]: Frame 7 / 1.75 s
        - combobox "Playback speed" [ref=e70]:
          - option "0.25x"
          - option "0.5x"
          - option "1x" [selected]
          - option "2x"
          - option "4x"
      - generic [ref=e71]:
        - text: "DISCOVER: 1 reused / 0 fresh / 0 invalidated / 0 FULL calls / 0 discovered / 0 restored"
        - generic [ref=e72]: "Search truncated: supported births may be missed"
    - complementary [ref=e73]:
      - heading "Path topology" [level=2] [ref=e74]
      - combobox "Inspect path" [ref=e75]:
        - option "Select a current path" [selected]
        - option "los / rx-01 / topo-f7c30a1209a3f90448e613b2"
      - generic [ref=e76]:
        - heading "Discovery search" [level=2] [ref=e77]
        - paragraph [ref=e78]: bounded / executed
        - generic [ref=e79]:
          - term [ref=e80]: Surfaces considered / safely filtered
          - definition [ref=e81]: 1 / 0
          - term [ref=e82]: Reflection attempts / visibility checks
          - definition [ref=e83]: 0 / 1
          - term [ref=e84]: Accepted / duplicate / rejected
          - definition [ref=e85]: 0 / 1 / 0
          - term [ref=e86]: Budget
          - definition [ref=e87]: "TRUNCATED: 1 candidates not searched; configured 0 reflection attempts in bounded mode"
      - generic [ref=e88]:
        - heading "Candidate inspection" [level=2] [ref=e89]
        - generic [ref=e90]:
          - text: Selected candidate
          - combobox "Selected candidate" [ref=e91]:
            - option "LOS / rx-01 / duplicate" [selected]
        - paragraph [ref=e92]: "One diagnostic candidate rendered. Recorded subset: 1; omitted: 0. Intermediate attempts may be discarded on FULL fallback."
        - generic [ref=e93]:
          - term [ref=e94]: Topology / surface
          - definition [ref=e95]: topo-f7c30a1209a3f90448e613b2Direct LOS
          - term [ref=e96]: Outcome / reason
          - definition [ref=e97]: "duplicate: continuing_topology_already_validated"
          - term [ref=e98]: Blocker
          - definition [ref=e99]: None reported
      - heading "Paired comparison" [level=2] [ref=e100]
      - generic [ref=e101]:
        - text: Matching comparison recording
        - combobox "Reference recording" [ref=e102]:
          - option "No overlay" [selected]
          - option "FULL / p4-p4-reflection-entry-full-r2-20261206T181430Z"
          - option "REFIT / p4-p4-reflection-entry-refit-off-r2-20261206T181430Z"
          - option "REFIT / p4-p4-reflection-entry-refit-off-r1-20261206T181430Z"
          - option "FULL / p4-p4-reflection-entry-full-r1-20261206T181430Z"
          - option "FULL / p4-p4-reflection-entry-full-r0-20261206T181430Z"
          - option "REFIT / p4-p4-reflection-entry-refit-off-r0-20261206T181430Z"
          - option "REFIT / p4-p4-reflection-entry-refit-k4-r0-20261206T181430Z"
      - paragraph [ref=e103]: Identical physical configuration, clock and seed required. Numerical reference, not field validation.
      - group [ref=e104]:
        - generic "Measured component timings" [ref=e105]
```

# Test source

```ts
  43  |   page,
  44  |   request,
  45  | }) => {
  46  |   test.setTimeout(100_000);
  47  |   const errors: string[] = [];
  48  |   page.on("pageerror", (e) => errors.push(e.message));
  49  |   await page.goto("/?workspace=research");
  50  |   await open(page, "p3-los-obstruction");
  51  |   await expect(
  52  |     page.getByLabel("Candidate search diagnostics"),
  53  |   ).not.toBeChecked();
  54  |   await expect(page.getByLabel("Research method", { exact: true })).toHaveValue(
  55  |     "DISCOVER",
  56  |   );
  57  |   await shot(page, "01-discover-selection");
  58  |   await seek(page, 1);
  59  |   await expect(page.locator(".research-accounting")).toContainText("1 reused");
  60  |   await shot(page, "02-initial-los");
  61  |   await seek(page, 6);
  62  |   await expect(page.locator(".research-accounting")).toContainText("0 reused");
  63  |   await shot(page, "03-los-disappearance");
  64  |   await seek(page, 11);
  65  |   await expect(page.locator(".research-accounting")).toContainText(
  66  |     "1 restored",
  67  |   );
  68  |   await page.getByLabel("Inspect path").selectOption({ index: 1 });
  69  |   await expect(page.locator(".research-inspector")).toContainText(
  70  |     "restored at frame 11",
  71  |   );
  72  |   await shot(page, "04-restored-los");
  73  |   await page.getByLabel("Path colour").selectOption("Provenance");
  74  |   await expect(page.getByLabel("Active path legend")).toHaveCount(1);
  75  |   await expect(page.getByLabel("Active path legend")).toContainText("Restored");
  76  |   await shot(page, "09-provenance-colours");
  77  |   await page.getByLabel("Path colour").selectOption("Delay");
  78  |   await expect(page.getByLabel("Active path legend")).not.toContainText(
  79  |     "Restored",
  80  |   );
  81  |   await page.getByLabel("Path colour").selectOption("Provenance");
  82  |   const run = await open(page, "p4-reflection-entry");
  83  |   await seek(page, 7);
  84  |   const option = (
  85  |     await page.getByLabel("Inspect path").locator("option").allTextContents()
  86  |   ).find((t) => t.startsWith("specular"))!;
  87  |   await page.getByLabel("Inspect path").selectOption({ label: option });
  88  |   await expect(page.locator(".research-inspector")).toContainText(
  89  |     "new_reflection at frame 7",
  90  |   );
  91  |   await shot(page, "05-new-reflection");
  92  |   await shot(page, "06-selected-surface");
  93  |   await page.getByLabel("Candidate search diagnostics").check();
  94  |   await page.getByLabel("Selected candidate").selectOption({ index: 1 });
  95  |   await expect(page.getByTestId("candidate-inspector")).toContainText(
  96  |     "accepted",
  97  |   );
  98  |   await page.getByTestId("candidate-inspector").scrollIntoViewIfNeeded();
  99  |   await shot(page, "07-candidate-inspector");
  100 |   await page
  101 |     .getByLabel("Reference recording")
  102 |     .selectOption(recording("p4-reflection-entry", "full").id);
  103 |   await expect(page.getByTestId("research-comparison")).toContainText(
  104 |     "FULL / DISCOVER",
  105 |   );
  106 |   await page.getByTestId("research-comparison").scrollIntoViewIfNeeded();
  107 |   await shot(page, "11-full-versus-discover");
  108 |   await page.getByText("Measured component timings", { exact: true }).click();
  109 |   await page.locator(".research-inspector details").scrollIntoViewIfNeeded();
  110 |   await shot(page, "14-computation-times");
  111 |   await page.getByText("Measured component timings", { exact: true }).click();
  112 |   await page
  113 |     .getByLabel("Reference recording")
  114 |     .selectOption(recording("p4-reflection-entry", "refit-off").id);
  115 |   await expect(page.getByTestId("research-comparison")).toContainText(
  116 |     "REFIT / DISCOVER",
  117 |   );
  118 |   await expect(page.getByTestId("research-comparison")).toContainText(
  119 |     "not ground truth",
  120 |   );
  121 |   await shot(page, "12-refit-versus-discover");
  122 |   const mismatch = await request.post(api + "/compare", {
  123 |     data: {
  124 |       reference_run_id: recording("p3-los-birth", "full").id,
  125 |       method_run_id: run.id,
  126 |       frame_index: 7,
  127 |     },
  128 |   });
  129 |   expect(mismatch.status()).toBe(409);
  130 |   await open(page, "p3-los-birth");
  131 |   await seek(page, 1);
  132 |   await page.getByLabel("Selected candidate").selectOption({ index: 0 });
  133 |   await expect(page.getByTestId("candidate-inspector")).toContainText(
  134 |     "segment_obstructed",
  135 |   );
  136 |   await page.getByTestId("candidate-inspector").scrollIntoViewIfNeeded();
  137 |   await shot(page, "08-rejected-candidate");
  138 |   await open(page, "p4-reflection-entry", "discover-budget-0");
  139 |   await seek(page, 7);
  140 |   await expect(page.getByTestId("discovery-statistics")).toContainText(
  141 |     "TRUNCATED",
  142 |   );
> 143 |   await page.getByLabel("Candidate budget").scrollIntoViewIfNeeded();
      |                                                        ^ Error: locator.scrollIntoViewIfNeeded: Test timeout of 100000ms exceeded.
  144 |   await page.getByTestId("discovery-statistics").scrollIntoViewIfNeeded();
  145 |   await shot(page, "10-search-budget");
  146 |   await page.getByLabel("Candidate search diagnostics").uncheck();
  147 |   await open(page, "p3-urban-reflections");
  148 |   await seek(page, 1);
  149 |   await expect(page.locator(".research-inspector")).toContainText(
  150 |     "near_grazing_outside_verified_reuse_domain",
  151 |   );
  152 |   await shot(page, "15-grazing-fallback");
  153 |   expect(errors).toEqual([]);
  154 | });
  155 | 
  156 | test("genuine urban discovery execution remains interactive and exact replay records video", async ({
  157 |   page,
  158 |   browser,
  159 | }) => {
  160 |   test.setTimeout(100_000);
  161 |   await page.goto("/?workspace=research");
  162 |   await open(page, "p4-urban-near-reflections");
  163 |   await page.evaluate(() => window.waveTwinCity!.orbit(600));
  164 |   const posted = page.waitForResponse(
  165 |     (r) =>
  166 |       r.url().endsWith("/api/research/runs") && r.request().method() === "POST",
  167 |   );
  168 |   await page
  169 |     .getByRole("button", { name: "Compute recording", exact: true })
  170 |     .click();
  171 |   const submitted = await (await posted).json();
  172 |   await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  173 |   const orbit = page.evaluate(() => window.waveTwinCity!.orbit(45000));
  174 |   const started = performance.now();
  175 |   await page.getByLabel("Path colour").selectOption("Delay");
  176 |   await expect(page.getByLabel("Path colour")).toHaveValue("Delay");
  177 |   const interactionMs = performance.now() - started;
  178 |   await expect(page.locator(".research-config")).toContainText(
  179 |     "completed / 17 of 17 frames",
  180 |     { timeout: 90000 },
  181 |   );
  182 |   await page.evaluate(() => window.waveTwinCity!.stopOrbit());
  183 |   await orbit;
  184 |   const metrics = await page.evaluate(() => window.waveTwinCity!.snapshot());
  185 |   const samples = [...metrics.frameTimesMs].sort((a, b) => a - b);
  186 |   const mean = samples.reduce((a, b) => a + b, 0) / samples.length;
  187 |   await writeFile(
  188 |     path.join(evidence, "discovery-renderer.json"),
  189 |     JSON.stringify(
  190 |       {
  191 |         run: submitted.id,
  192 |         scope:
  193 |           "Actual render callbacks during complete DISCOVER worker lifecycle including initialization; independent of solver update rate",
  194 |         interactionMs,
  195 |         mean_camera_fps: 1000 / mean,
  196 |         median_ms: samples[Math.floor(samples.length * 0.5)],
  197 |         p95_ms: samples[Math.floor(samples.length * 0.95)],
  198 |         ...metrics,
  199 |       },
  200 |       null,
  201 |       2,
  202 |     ),
  203 |   );
  204 |   expect(samples.length).toBeGreaterThan(30);
  205 |   expect(1000 / mean).toBeGreaterThanOrEqual(30);
  206 |   await seek(page, 1);
  207 |   await expect(page.locator(".research-accounting")).toContainText("3 reused");
  208 |   const context = await browser.newContext({
  209 |     viewport: { width: 1440, height: 1000 },
  210 |     recordVideo: {
  211 |       dir: path.join(evidence, "video-source"),
  212 |       size: { width: 1440, height: 1000 },
  213 |     },
  214 |   });
  215 |   const replay = await context.newPage();
  216 |   await replay.goto("http://127.0.0.1:4173/?workspace=research");
  217 |   await open(replay, "p4-urban-heldout-reflections");
  218 |   await replay.getByLabel("Path colour").selectOption("Provenance");
  219 |   await replay
  220 |     .getByRole("button", { name: "Play replay", exact: true })
  221 |     .click();
  222 |   await replay.waitForTimeout(2800);
  223 |   await replay
  224 |     .getByRole("button", { name: "Pause replay", exact: true })
  225 |     .click();
  226 |   await seek(replay, 10);
  227 |   await shot(replay, "13-urban-discovery-playback");
  228 |   await replay.waitForTimeout(1000);
  229 |   const video = replay.video();
  230 |   await context.close();
  231 |   await video!.saveAs(path.join(evidence, "urban-discovery-playback.webm"));
  232 | });
  233 | 
```