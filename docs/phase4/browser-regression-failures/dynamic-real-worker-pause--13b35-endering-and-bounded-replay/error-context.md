# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dynamic.spec.ts >> real worker pause resume cancel, responsive rendering and bounded replay
- Location: e2e\dynamic.spec.ts:283:1

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: "completed"
Received: "pending"

Call Log:
- Timeout 30000ms exceeded while waiting on the predicate
```

# Page snapshot

```yaml
- generic [ref=e3]:
  - banner [ref=e4]:
    - link "〰 WAVE TWIN URBAN WIRELESS DIGITAL TWIN" [ref=e5] [cursor=pointer]:
      - /url: /?workspace=dynamic
      - generic [ref=e6]: 〰
      - text: WAVE TWIN
      - generic [ref=e7]: URBAN WIRELESS DIGITAL TWIN
    - generic [ref=e8]: Dynamic Lab / Indiranagar
    - link "Incremental research" [ref=e9] [cursor=pointer]:
      - /url: /?workspace=research
    - link "Static workspace ↗" [ref=e10] [cursor=pointer]:
      - /url: /?workspace=static
    - generic [ref=e11]: FULL RECOMPUTATION · 02
  - navigation [ref=e12]:
    - button "Scenario" [ref=e13] [cursor=pointer]:
      - generic [ref=e14]: ◇
      - text: Scenario
    - button "Entities" [ref=e15] [cursor=pointer]:
      - generic [ref=e16]: ▥
      - text: Entities
    - button "Recordings" [ref=e17] [cursor=pointer]:
      - generic [ref=e18]: ▤
      - text: Recordings
    - button "Display" [ref=e19] [cursor=pointer]:
      - generic [ref=e20]: ☷
      - text: Display
    - link "Checks ↗" [ref=e21] [cursor=pointer]:
      - /url: /?workspace=validation
  - generic [ref=e22]:
    - complementary [ref=e23]:
      - generic [ref=e24]:
        - text: Scenario
        - button "Collapse scenario panel" [ref=e25] [cursor=pointer]: ‹
      - generic [ref=e26]:
        - generic [ref=e27]:
          - generic [ref=e28]: Scene & saved scenario
          - combobox "Choose scenario" [ref=e29] [cursor=pointer]:
            - option "Controlled · moving receivers"
            - option "Controlled · LOS blocked and restored"
            - option "Controlled · finite reflection boundary"
            - option "Indiranagar · urban traffic"
            - option "Indiranagar · walking receiver"
            - option "Indiranagar · roof antenna"
            - option "Indiranagar · multiple entities" [selected]
            - option "Indiranagar · vehicle obstruction"
        - group [ref=e30]:
          - generic [ref=e31]:
            - generic [ref=e32]: Scenario name
            - textbox "Scenario name" [ref=e33]: Indiranagar · multiple entities
          - generic [ref=e34]:
            - generic [ref=e35]:
              - generic [ref=e36]: Duration (s)
              - spinbutton "Duration (s)" [ref=e37]: "8"
            - generic [ref=e38]:
              - generic [ref=e39]: Time step (s)
              - spinbutton "Time step (s)" [ref=e40]: "0.1"
          - paragraph [ref=e41]: 81 inclusive frames · full recomputation at every timestamp. No execution-duration estimate.
          - group [ref=e42]:
            - generic "Vehicles 3" [ref=e43] [cursor=pointer]:
              - text: Vehicles
              - generic [ref=e44]: "3"
            - generic [ref=e45]:
              - strong [ref=e46]: car-01
              - generic [ref=e47]:
                - generic [ref=e48]:
                  - text: Model
                  - combobox "car-01 model" [ref=e49] [cursor=pointer]:
                    - option "car" [selected]
                    - option "van"
                    - option "bus"
                - generic [ref=e50]:
                  - text: Body
                  - textbox "car-01 color" [ref=e51]: "#30b3c4"
              - generic [ref=e52]:
                - generic [ref=e53]: car-01 speed (m/s)
                - spinbutton "car-01 speed (m/s)" [ref=e54]: "8"
              - generic [ref=e55]:
                - text: Replace with full road route
                - combobox "car-01 route" [ref=e56] [cursor=pointer]:
                  - option "Current configured segment" [selected]
                  - option "100 Feet Road · 27227507"
                  - option "1st Cross Road · 59358897"
                  - option "100 Feet Road · 543470383"
                  - option "Sai Baba Mandira Road · 173431796"
                  - option "1st Cross Road · 36054714"
                  - option "Appareddy Palya Road · 59358702"
                  - option "6th Main Road · 691155107"
                  - option "6th Main Road · 59358833"
                  - option "Local road · 59358822"
              - button "Remove vehicle" [ref=e57] [cursor=pointer]
            - generic [ref=e58]:
              - strong [ref=e59]: van-01
              - generic [ref=e60]:
                - generic [ref=e61]:
                  - text: Model
                  - combobox "van-01 model" [ref=e62] [cursor=pointer]:
                    - option "car"
                    - option "van" [selected]
                    - option "bus"
                - generic [ref=e63]:
                  - text: Body
                  - textbox "van-01 color" [ref=e64]: "#de9958"
              - generic [ref=e65]:
                - generic [ref=e66]: van-01 speed (m/s)
                - spinbutton "van-01 speed (m/s)" [ref=e67]: "7"
              - generic [ref=e68]:
                - text: Replace with full road route
                - combobox "van-01 route" [ref=e69] [cursor=pointer]:
                  - option "Current configured segment" [selected]
                  - option "100 Feet Road · 27227507"
                  - option "1st Cross Road · 59358897"
                  - option "100 Feet Road · 543470383"
                  - option "Sai Baba Mandira Road · 173431796"
                  - option "1st Cross Road · 36054714"
                  - option "Appareddy Palya Road · 59358702"
                  - option "6th Main Road · 691155107"
                  - option "6th Main Road · 59358833"
                  - option "Local road · 59358822"
              - button "Remove vehicle" [ref=e70] [cursor=pointer]
            - generic [ref=e71]:
              - strong [ref=e72]: bus-01
              - generic [ref=e73]:
                - generic [ref=e74]:
                  - text: Model
                  - combobox "bus-01 model" [ref=e75] [cursor=pointer]:
                    - option "car"
                    - option "van"
                    - option "bus" [selected]
                - generic [ref=e76]:
                  - text: Body
                  - textbox "bus-01 color" [ref=e77]: "#b3b8d1"
              - generic [ref=e78]:
                - generic [ref=e79]: bus-01 speed (m/s)
                - spinbutton "bus-01 speed (m/s)" [ref=e80]: "6"
              - generic [ref=e81]:
                - text: Replace with full road route
                - combobox "bus-01 route" [ref=e82] [cursor=pointer]:
                  - option "Current configured segment" [selected]
                  - option "100 Feet Road · 27227507"
                  - option "1st Cross Road · 59358897"
                  - option "100 Feet Road · 543470383"
                  - option "Sai Baba Mandira Road · 173431796"
                  - option "1st Cross Road · 36054714"
                  - option "Appareddy Palya Road · 59358702"
                  - option "6th Main Road · 691155107"
                  - option "6th Main Road · 59358833"
                  - option "Local road · 59358822"
              - button "Remove vehicle" [ref=e83] [cursor=pointer]
            - button "+ Add vehicle" [ref=e84] [cursor=pointer]
          - group [ref=e85]:
            - generic "Receivers 3" [ref=e86] [cursor=pointer]:
              - text: Receivers
              - generic [ref=e87]: "3"
            - option "car-01" [selected]
            - option "van-01"
            - option "bus-01"
            - option "car-01"
            - option "van-01" [selected]
            - option "bus-01"
          - group [ref=e88]:
            - generic "Transmitter & solver" [ref=e89] [cursor=pointer]
          - group [ref=e90]:
            - generic "Waypoints & advanced JSON" [ref=e91] [cursor=pointer]
          - button "Save as new scenario" [ref=e92] [cursor=pointer]
      - generic [ref=e93]: One geometry source.Recorded poses and genuine paths.
    - main [ref=e94]:
      - generic [ref=e95]:
        - generic [ref=e96]:
          - generic [ref=e97]: DYNAMIC SIMULATION / BENGALURU
          - heading "Indiranagar · multiple entities" [level=1] [ref=e98]
        - generic [ref=e99]:
          - button "Toggle scenario panel" [ref=e100] [cursor=pointer]: ◧
          - button "Toggle inspector" [ref=e101] [cursor=pointer]: ◨
      - generic [ref=e102]:
        - generic [ref=e103]:
          - button "Perspective" [ref=e104] [cursor=pointer]
          - button "Top-down" [ref=e105] [cursor=pointer]
          - button "Street" [ref=e106] [cursor=pointer]
          - button "Fit / reset" [ref=e107] [cursor=pointer]
        - generic [ref=e108]:
          - combobox "Rendering style" [ref=e109] [cursor=pointer]:
            - option "Architectural" [selected]
            - option "Scientific"
            - option "Materials"
          - combobox "Rendering quality" [ref=e110] [cursor=pointer]:
            - option "Performance"
            - option "Balanced" [selected]
            - option "Ultra"
      - generic [ref=e111]:
        - generic: 197 buildings · 3 vehicles · 3 receivers
        - generic: EXACT COMPUTED STATE · t = 0.00 s
      - generic [ref=e115]:
        - generic [ref=e116]:
          - strong [ref=e117]: CANCELLED
          - generic [ref=e119]: Cancelled at frame boundary; committed frames preserved
        - button "▶ Compute scenario" [ref=e121] [cursor=pointer]
      - generic [ref=e122]:
        - progressbar [ref=e123]
        - generic [ref=e124]: 15/81 frames
        - generic [ref=e125]: "Latest computed: 18 paths · 3 LOS · 15 reflected"
        - generic [ref=e126]: Render 0.0 callbacks/s
        - generic [ref=e127]: Latest solve 177.5 ms
        - generic [ref=e128]: Compute elapsed 12.6 s
        - generic [ref=e129]: 1.19 solver frames/s incl. setup
      - region "Recorded playback" [ref=e130]:
        - generic [ref=e131]:
          - strong [ref=e132]: RECORDED PLAYBACK
          - generic [ref=e133]: Frame 1 / 15 · 0.00 s
          - generic [ref=e134]:
            - checkbox "Follow latest during computation" [ref=e135]
            - text: Follow latest during computation
        - slider "Playback timeline" [active] [ref=e136] [cursor=pointer]: "0"
        - generic [ref=e137]:
          - generic [ref=e138]:
            - button "Restart playback" [ref=e139] [cursor=pointer]: ↤
            - button "Previous frame" [disabled] [ref=e140]: ‹
            - button "Play recording" [ref=e141] [cursor=pointer]
            - button "Next frame" [ref=e142] [cursor=pointer]: ›
            - combobox "Playback speed" [ref=e143] [cursor=pointer]:
              - option "0.25×"
              - option "0.5×"
              - option "1×" [selected]
              - option "2×"
              - option "4×"
          - generic [ref=e144]:
            - generic [ref=e145]:
              - checkbox "Loop" [checked] [ref=e146]
              - text: Loop
            - generic [ref=e147]:
              - checkbox "Smooth visual motion" [ref=e148]
              - text: Smooth visual motion
        - generic [ref=e149]: Seeking reads stored frames. Exact inspection preserves scientific poses, paths and coefficients. Smooth motion hides paths; scientific mode stays exact.
      - generic [ref=e150]:
        - generic [ref=e151]:
          - strong [ref=e152]: Propagation 6
          - combobox "Path receiver" [ref=e153] [cursor=pointer]:
            - option "All receivers"
            - option "rx-01" [selected]
            - option "rx-02"
            - option "rx-03"
          - combobox "Path type" [ref=e154] [cursor=pointer]:
            - option "All" [selected]
            - option "LOS"
            - option "Reflected"
          - combobox "Path color" [ref=e155] [cursor=pointer]:
            - option "Kind" [selected]
            - option "Gain"
            - option "Delay"
          - generic [ref=e156]: ━ LOS ┄ Reflection
        - generic [ref=e157]:
          - button "rx-01 · 0000 LOS 451.01 ns appeared" [ref=e158] [cursor=pointer]:
            - generic [ref=e159]: rx-01 · 0000
            - generic [ref=e160]: LOS
            - generic [ref=e161]: 451.01 ns
            - generic [ref=e162]: appeared
          - button "rx-01 · 0001 REFLECTED 483.08 ns appeared" [ref=e163] [cursor=pointer]:
            - generic [ref=e164]: rx-01 · 0001
            - generic [ref=e165]: REFLECTED
            - generic [ref=e166]: 483.08 ns
            - generic [ref=e167]: appeared
          - button "rx-01 · 0002 REFLECTED 463.12 ns appeared" [ref=e168] [cursor=pointer]:
            - generic [ref=e169]: rx-01 · 0002
            - generic [ref=e170]: REFLECTED
            - generic [ref=e171]: 463.12 ns
            - generic [ref=e172]: appeared
          - button "rx-01 · 0003 REFLECTED 451.55 ns appeared" [ref=e173] [cursor=pointer]:
            - generic [ref=e174]: rx-01 · 0003
            - generic [ref=e175]: REFLECTED
            - generic [ref=e176]: 451.55 ns
            - generic [ref=e177]: appeared
          - button "rx-01 · 0004 REFLECTED 483.58 ns appeared" [ref=e178] [cursor=pointer]:
            - generic [ref=e179]: rx-01 · 0004
            - generic [ref=e180]: REFLECTED
            - generic [ref=e181]: 483.58 ns
            - generic [ref=e182]: appeared
          - button "rx-01 · 0005 REFLECTED 463.64 ns appeared" [ref=e183] [cursor=pointer]:
            - generic [ref=e184]: rx-01 · 0005
            - generic [ref=e185]: REFLECTED
            - generic [ref=e186]: 463.64 ns
            - generic [ref=e187]: appeared
    - complementary [ref=e188]:
      - generic [ref=e189]:
        - text: Inspector
        - button "Collapse inspector" [ref=e190] [cursor=pointer]: ›
      - generic [ref=e191]:
        - text: RECORDING CONTEXT
        - heading "A dynamic urban reference." [level=2] [ref=e192]
        - paragraph [ref=e193]: Full Sionna tracing at each authoritative timestamp. Playback does not start the solver.
        - generic [ref=e194]:
          - generic [ref=e195]:
            - generic [ref=e196]: "3"
            - text: Vehicles
          - generic [ref=e197]:
            - generic [ref=e198]: "3"
            - text: Receivers
          - generic [ref=e199]:
            - generic [ref=e200]: "197"
            - text: Buildings
          - generic [ref=e201]:
            - generic [ref=e202]: "15"
            - text: Recorded frames
        - generic [ref=e203]:
          - term [ref=e204]: Scene
          - definition [ref=e205]: bengaluru-indiranagar-300
          - term [ref=e206]: Simulation step
          - definition [ref=e207]: 0.1 s
          - term [ref=e208]: Run status
          - definition [ref=e209]: cancelled
          - term [ref=e210]: Storage
          - definition [ref=e211]: 238,501 frame bytes
          - term [ref=e212]: Correspondence
          - definition [ref=e213]: Ordered object + primitive topology. Ambiguities are explicit; array indices are not track IDs.
          - term [ref=e214]: Scientific limits
          - definition [ref=e215]: LOS/specular only, finite sampling, modeled heights/materials, no physical calibration or Doppler.
        - button "Export exact frame JSON" [ref=e216] [cursor=pointer]
      - generic [ref=e217]: Simulation / rendering / playback clocks are separate.
  - contentinfo [ref=e218]:
    - generic [ref=e219]: ● Local only · WebGL · Balanced
    - generic [ref=e220]: © OpenStreetMap contributors · ODbL 1.0
    - generic [ref=e221]: dynamic-7c126486e52346bc
```

# Test source

```ts
  348 |   const pausedNavigation = await orbit(page);
  349 |   await page
  350 |     .getByRole("checkbox", {
  351 |       name: "Follow latest during computation",
  352 |       exact: true,
  353 |     })
  354 |     .uncheck();
  355 |   await page.waitForTimeout(1000);
  356 |   const idleStart = await page.evaluate(
  357 |     () => window.waveTwinCity!.snapshot().frames,
  358 |   );
  359 |   await page.waitForTimeout(1500);
  360 |   const idleFrames =
  361 |     (await page.evaluate(() => window.waveTwinCity!.snapshot().frames)) -
  362 |     idleStart;
  363 |   expect(idleFrames).toBeLessThanOrEqual(2);
  364 |   await page
  365 |     .getByRole("button", { name: "Resume computation", exact: true })
  366 |     .click();
  367 |   await expect
  368 |     .poll(
  369 |       async () =>
  370 |         ((await (await request.get(`${api}/runs/${id}`)).json()) as DynamicRun)
  371 |           .frames.length,
  372 |       { timeout: 15000 },
  373 |     )
  374 |     .toBeGreaterThan(paused.frames.length);
  375 |   await page
  376 |     .getByRole("button", { name: "Cancel computation", exact: true })
  377 |     .click();
  378 |   await expect
  379 |     .poll(
  380 |       async () =>
  381 |         ((await (await request.get(`${api}/runs/${id}`)).json()) as DynamicRun)
  382 |           .state,
  383 |       { timeout: 15000 },
  384 |     )
  385 |     .toBe("cancelled");
  386 |   const cancelled = (await (
  387 |     await request.get(`${api}/runs/${id}`)
  388 |   ).json()) as DynamicRun;
  389 |   expect(cancelled.frames.length).toBeGreaterThan(paused.frames.length);
  390 |   expect(cancelled.frames.length).toBeLessThan(cancelled.expected_frames);
  391 |   await expect(
  392 |     page.getByRole("button", { name: "Compute scenario", exact: false }),
  393 |   ).toBeVisible();
  394 |   await page.getByRole("checkbox", { name: "Loop", exact: true }).check();
  395 |   await page
  396 |     .getByRole("checkbox", { name: "Smooth visual motion", exact: true })
  397 |     .check();
  398 |   await seek(page, 0);
  399 |   await page
  400 |     .getByRole("button", { name: "Play recording", exact: true })
  401 |     .click();
  402 |   await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  403 |   await page.waitForTimeout(3000);
  404 |   const playback = stats(
  405 |     await page.evaluate(() => window.waveTwinCity!.snapshot()),
  406 |   );
  407 |   await page
  408 |     .getByRole("button", { name: "Pause playback", exact: true })
  409 |     .click();
  410 |   await page
  411 |     .getByRole("checkbox", { name: "Smooth visual motion", exact: true })
  412 |     .uncheck();
  413 |   await seek(page, 0);
  414 |   await page.waitForTimeout(300);
  415 |   const resourcesBefore = await page.evaluate(
  416 |     () => window.waveTwinCity!.snapshot().geometries,
  417 |   );
  418 |   for (let i = 0; i < 12; i++)
  419 |     await seek(page, i % Math.min(10, cancelled.frames.length));
  420 |   await seek(page, 0);
  421 |   await page.waitForTimeout(500);
  422 |   const resourcesAfter = await page.evaluate(
  423 |     () => window.waveTwinCity!.snapshot().geometries,
  424 |   );
  425 |   expect(resourcesAfter).toBeLessThanOrEqual(resourcesBefore + 3);
  426 |   const after = await orbit(page);
  427 |   // A new real solve proves lease/context release after cooperative cancellation.
  428 |   const scenarios = (await (await request.get(api + "/scenarios")).json())
  429 |     .scenarios;
  430 |   const short = scenarios.find(
  431 |     (s: { id: string }) => s.id === "free-space-motion",
  432 |   );
  433 |   short.clock = { duration_s: 0.05, step_s: 0.05 };
  434 |   short.id = "post-cancel-" + Date.now();
  435 |   const accepted = await request.post(api + "/runs", { data: short });
  436 |   expect(accepted.status()).toBe(202);
  437 |   const recovery = (await accepted.json()) as DynamicRun;
  438 |   await expect
  439 |     .poll(
  440 |       async () =>
  441 |         (
  442 |           (await (
  443 |             await request.get(`${api}/runs/${recovery.id}`)
  444 |           ).json()) as DynamicRun
  445 |         ).state,
  446 |       { timeout: 30000 },
  447 |     )
> 448 |     .toBe("completed");
      |      ^ Error: expect(received).toBe(expected) // Object.is equality
  449 |   await writeFile(
  450 |     path.join(root, `performance-${Date.now()}.json`),
  451 |     JSON.stringify(
  452 |       {
  453 |         captured_at: new Date().toISOString(),
  454 |         workload:
  455 |           "1440x1000 headless Chrome; separate actual rendering and full CUDA worker",
  456 |         before,
  457 |         during,
  458 |         pausedNavigation,
  459 |         playback,
  460 |         after,
  461 |         idle_frames_1500ms: idleFrames,
  462 |         resources_before: resourcesBefore,
  463 |         resources_after: resourcesAfter,
  464 |         cancelled_run: cancelled,
  465 |         recovery_run: recovery.id,
  466 |         cache: await page.evaluate(() => ({
  467 |           frames: window.waveTwinDynamic!().cacheFrames,
  468 |           bytes: window.waveTwinDynamic!().cacheBytes,
  469 |         })),
  470 |       },
  471 |       null,
  472 |       2,
  473 |     ),
  474 |   );
  475 | });
  476 | 
  477 | test("invalid scenario, backend failure and narrow layout are explicit", async ({
  478 |   page,
  479 | }) => {
  480 |   await ready(page);
  481 |   await page.getByRole("button", { name: "Scenario", exact: true }).click();
  482 |   await page
  483 |     .getByRole("spinbutton", { name: "Time step (s)", exact: true })
  484 |     .fill("0.3");
  485 |   await expect(page.getByRole("alert")).toBeVisible();
  486 |   await expect(
  487 |     page.getByRole("button", { name: "Compute scenario", exact: false }),
  488 |   ).toBeDisabled();
  489 |   await page
  490 |     .getByRole("spinbutton", { name: "Time step (s)", exact: true })
  491 |     .fill("0.25");
  492 |   await expect(
  493 |     page.getByRole("button", { name: "Compute scenario", exact: false }),
  494 |   ).toBeEnabled();
  495 |   await page.setViewportSize({ width: 760, height: 900 });
  496 |   expect(
  497 |     await page.evaluate(
  498 |       () => document.documentElement.scrollWidth <= innerWidth + 1,
  499 |     ),
  500 |   ).toBe(true);
  501 |   await page.screenshot({
  502 |     path: path.join(evidence, "19-narrow-workstation.png"),
  503 |     fullPage: true,
  504 |   });
  505 |   await page.route("**/api/dynamic/scenarios", (route) => route.abort());
  506 |   await page.reload();
  507 |   await expect(page.getByRole("alert")).toBeVisible();
  508 | });
  509 | 
```