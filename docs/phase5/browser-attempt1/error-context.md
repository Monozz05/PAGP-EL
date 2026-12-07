# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: adaptive.spec.ts >> adaptive risk, allocation, fallback, paired measured charts and exact playback
- Location: e2e\adaptive.spec.ts:27:1

# Error details

```
Test timeout of 120000ms exceeded.
```

```
Error: locator.selectOption: Test timeout of 120000ms exceeded.
Call log:
  - waiting for getByLabel('Scheduler receiver')
    - locator resolved to <select aria-label="Scheduler receiver">…</select>
  - attempting select option action
    2 × waiting for element to be visible and enabled
      - element is not visible
    - retrying select option action
    - waiting 20ms
    2 × waiting for element to be visible and enabled
      - element is not visible
    - retrying select option action
      - waiting 100ms
    221 × waiting for element to be visible and enabled
        - element is not visible
      - retrying select option action
        - waiting 500ms
    - waiting for element to be visible and enabled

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
          - option "Indiranagar | near-link reflection development"
          - option "Indiranagar | frozen held-out near-link motion"
          - option "CONTROLLED | stationary supported links"
          - option "CONTROLLED | heterogeneous motion and finite boundary"
          - option "CONTROLLED | alternating motion" [selected]
          - option "Indiranagar | three receiver development routes"
          - option "CONTROLLED | held-out obstruction timing"
          - option "Indiranagar | NEW held-out trajectories, seed 19"
      - generic [ref=e16]:
        - text: Method
        - combobox "Research method" [ref=e17]:
          - option "ADAPT / risk-guided allocation" [selected]
          - option "ROUND_ROBIN / fixed fair allocation"
          - option "FULL / Sionna every frame"
          - option "REFIT / independent physics"
          - option "DISCOVER / validated candidate search"
          - option "DISTANCE / approximate"
      - generic [ref=e18]:
        - generic [ref=e19]:
          - text: Reflection candidate budget
          - spinbutton "Candidate budget" [ref=e20]: "6"
        - group [ref=e21]:
          - generic "Adaptive policy and advanced controls" [ref=e22] [cursor=pointer]
        - paragraph [ref=e23]: Global reflection-attempt budget. Current path validation, LOS and mandatory FULL remain independent.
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
        - option "p5-heldout-urban / ADAPT / off / 190810Z"
        - option "p5-heldout-urban / ROUND_ROBIN / off / 190810Z"
        - option "p5-heldout-urban / DISCOVER / off / 190810Z"
        - option "p5-heldout-urban / REFIT / 4 / 190810Z"
        - option "p5-heldout-urban / FULL / off / 190810Z"
        - option "p5-heldout-obstruction / FULL / off / 190810Z"
        - option "p5-heldout-obstruction / REFIT / 4 / 190810Z"
        - option "p5-heldout-obstruction / DISCOVER / off / 190810Z"
        - option "p5-heldout-obstruction / ROUND_ROBIN / off / 190810Z"
        - option "p5-heldout-obstruction / ADAPT / off / 190810Z"
        - option "p5-urban-multi / FULL / off / 190810Z"
        - option "p5-urban-multi / REFIT / 4 / 190810Z"
        - option "p5-urban-multi / DISCOVER / off / 190810Z"
        - option "p5-urban-multi / ROUND_ROBIN / off / 190810Z"
        - option "p5-urban-multi / ADAPT / off / 190810Z"
        - option "p5-urban-multi / DISTANCE / 4 / 190810Z"
        - option "p5-urban-multi / DISCOVER / off / 190810Z"
        - option "p5-urban-multi / DISCOVER / off / 190810Z"
        - option "p5-urban-multi / ADAPT / off / 190810Z"
        - option "p5-urban-multi / ADAPT / off / 190810Z"
        - option "p5-urban-multi / ADAPT / off / 190810Z"
        - option "p5-urban-multi / ADAPT / off / 190810Z"
        - option "p5-urban-multi / ADAPT / off / 190810Z"
        - option "p5-urban-multi / ROUND_ROBIN / off / 190810Z"
        - option "p5-urban-multi / ADAPT / off / 190810Z"
        - option "p5-urban-multi / ROUND_ROBIN / off / 190810Z"
        - option "p5-urban-multi / ADAPT / off / 190810Z"
        - option "p5-urban-multi / ROUND_ROBIN / off / 190810Z"
        - option "p5-urban-multi / DISCOVER / off / 190810Z"
        - option "p5-urban-multi / REFIT / 4 / 190810Z"
        - option "p5-urban-multi / FULL / off / 190810Z"
        - option "p3-urban-reflections / FULL / off / 190810Z"
        - option "p3-urban-reflections / REFIT / 4 / 190810Z"
        - option "p3-urban-reflections / DISCOVER / off / 190810Z"
        - option "p3-urban-reflections / ROUND_ROBIN / off / 190810Z"
        - option "p3-urban-reflections / ADAPT / off / 190810Z"
        - option "p5-controlled-alternating / ADAPT / off / 190810Z" [selected]
        - option "p5-controlled-alternating / ROUND_ROBIN / off / 190810Z"
        - option "p5-controlled-alternating / DISCOVER / off / 190810Z"
        - option "p5-controlled-alternating / REFIT / 4 / 190810Z"
        - option "p5-controlled-alternating / FULL / off / 190810Z"
        - option "p5-controlled-multi / ADAPT / off / 190810Z"
        - option "p5-controlled-multi / ROUND_ROBIN / off / 190810Z"
        - option "p5-controlled-multi / DISCOVER / off / 190810Z"
        - option "p5-controlled-multi / REFIT / 4 / 190810Z"
        - option "p5-controlled-multi / FULL / off / 190810Z"
        - option "p5-controlled-multi / FULL / off / 190810Z"
        - option "p5-controlled-multi / REFIT / 4 / 190810Z"
        - option "p5-controlled-multi / DISCOVER / off / 190810Z"
        - option "p5-controlled-multi / ROUND_ROBIN / off / 190810Z"
        - option "p5-controlled-multi / ADAPT / off / 190810Z"
        - option "p5-controlled-multi / ROUND_ROBIN / off / 190810Z"
        - option "p5-controlled-multi / ADAPT / off / 190810Z"
        - option "p5-controlled-multi / ROUND_ROBIN / off / 190810Z"
        - option "p5-controlled-multi / ADAPT / off / 190810Z"
        - option "p5-controlled-multi / ADAPT / off / 190810Z"
        - option "p5-controlled-multi / ADAPT / off / 190810Z"
        - option "p5-controlled-multi / ADAPT / off / 190810Z"
        - option "p5-controlled-multi / ADAPT / off / 190810Z"
        - option "p5-controlled-multi / DISCOVER / off / 190810Z"
        - option "p5-controlled-multi / DISCOVER / off / 190810Z"
        - option "p5-controlled-multi / DISTANCE / 4 / 190810Z"
        - option "p4-reflection-entry / ADAPT / off / 190810Z"
        - option "p4-reflection-entry / ROUND_ROBIN / off / 190810Z"
        - option "p4-reflection-entry / DISCOVER / off / 190810Z"
        - option "p4-reflection-entry / REFIT / 4 / 190810Z"
        - option "p4-reflection-entry / FULL / off / 190810Z"
        - option "p3-los-obstruction / FULL / off / 190810Z"
        - option "p3-los-obstruction / REFIT / 4 / 190810Z"
        - option "p3-los-obstruction / DISCOVER / off / 190810Z"
        - option "p3-los-obstruction / ROUND_ROBIN / off / 190810Z"
        - option "p3-los-obstruction / ADAPT / off / 190810Z"
        - option "p5-controlled-stable / ROUND_ROBIN / off / 190810Z"
        - option "p5-controlled-stable / ADAPT / off / 190810Z"
        - option "p5-controlled-stable / ADAPT / off / 190810Z"
        - option "p5-controlled-stable / ROUND_ROBIN / off / 190810Z"
        - option "p5-controlled-stable / DISCOVER / off / 190810Z"
        - option "p5-controlled-stable / REFIT / 4 / 190810Z"
        - option "p5-controlled-stable / FULL / off / 190810Z"
        - option "p5-urban-multi / ADAPT / off / 190702Z"
        - option "p5-controlled-multi / ADAPT / off / 190702Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 185519Z"
        - option "p4-urban-near-reflections / REFIT / off / 185519Z"
        - option "p4-urban-near-reflections / FULL / off / 185519Z"
        - option "p3-urban-reflections / DISCOVER / off / 185519Z"
        - option "p3-urban-reflections / REFIT / off / 185519Z"
        - option "p3-urban-reflections / FULL / off / 185519Z"
        - option "p4-reflection-entry / DISCOVER / off / 185519Z"
        - option "p4-reflection-entry / REFIT / off / 185519Z"
        - option "p4-reflection-entry / FULL / off / 185519Z"
        - option "p3-los-obstruction / DISCOVER / off / 185519Z"
        - option "p3-los-obstruction / REFIT / off / 185519Z"
        - option "p3-los-obstruction / FULL / off / 185519Z"
        - option "p4-urban-near-reflections / DISCOVER / off / 78b42b5"
        - option "p4-reflection-entry / DISCOVER / off / 184253Z"
        - option "p3-stationary-free / REFIT / 4 / d2a46ac"
        - option "p4-urban-near-reflections / DISCOVER / off / 5a940a2"
        - option "p3-stationary-free / REFIT / 4 / e8f4399"
        - option "p4-urban-near-reflections / DISCOVER / off / b8f4cae"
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
        - option "p3-urban-reflections / DISTANCE / 4 / 164652Z"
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
          - option "Provenance"
          - option "Validation"
          - option "Receiver risk" [selected]
      - generic [ref=e39]:
        - checkbox "Rejected candidate diagnostics" [ref=e40]
        - text: Rejected candidate diagnostics
      - generic [ref=e41]:
        - checkbox "Candidate search diagnostics" [ref=e42]
        - text: Candidate search diagnostics
      - generic [ref=e43]:
        - text: Follow entity
        - combobox "Follow entity" [ref=e44]:
          - option "Free camera" [selected]
          - option "tx-01"
          - option "rx-fast"
          - option "rx-stable"
          - option "rx-slow"
      - paragraph [ref=e45]: Controlled numerical fixtureANGLE (AMD, AMD Radeon(TM) Graphics (0x00001638) Direct3D11 vs_5_0 ps_5_0, D3D11)
    - generic [ref=e46]:
      - generic [ref=e47]:
        - strong [ref=e48]: CONTROLLED | alternating motion
        - generic [ref=e49]:
          - button "Perspective" [ref=e50] [cursor=pointer]
          - button "Top-down" [ref=e51] [cursor=pointer]
          - button "Street" [ref=e52] [cursor=pointer]
      - generic "Active path legend" [ref=e57]:
        - generic [ref=e58]: Heuristic scheduling risk / not RF power or confidence
        - generic [ref=e59]: Low <0.2
        - generic [ref=e60]: Moderate 0.2-0.4
        - generic [ref=e61]: High ≥0.4
        - generic [ref=e62]: "Grey: unavailable. Paths neutral."
      - generic [ref=e63]:
        - button "Play replay" [ref=e64] [cursor=pointer]
        - button "Reset" [ref=e65] [cursor=pointer]
        - slider "Research frame" [active] [ref=e66]: "9"
        - status [ref=e67]: Frame 9 / 2.25 s
        - combobox "Playback speed" [ref=e68]:
          - option "0.25x"
          - option "0.5x"
          - option "1x" [selected]
          - option "2x"
          - option "4x"
      - generic [ref=e69]:
        - text: "ADAPT: 5 reused / 0 fresh / 0 invalidated / 0 FULL calls / 1 discovered / 1 restored"
        - generic [ref=e70]: Supported static candidate search; not physical completeness
    - complementary [ref=e71]:
      - group [ref=e72]:
        - generic "Scheduler inspector" [ref=e73] [cursor=pointer]
        - option "rx-fast" [selected]
        - option "rx-slow"
        - option "rx-stable"
      - group [ref=e74]:
        - generic "Measured history and accuracy-cost charts" [ref=e75] [cursor=pointer]
      - heading "Path topology" [level=2] [ref=e76]
      - combobox "Inspect path" [ref=e77]:
        - option "Select a current path" [selected]
        - option "los / rx-fast / topo-d8a5c8c7ce445265e1e5ab9e"
        - option "los / rx-stable / topo-f4dc4c502a1cb9874d35f8f6"
        - option "specular / rx-stable / topo-d744352cd61d3908c1ffca96"
        - option "los / rx-slow / topo-cffd23230438a112cba9a614"
        - option "specular / rx-slow / topo-e2c034cc1e4a41bc40046132"
        - option "specular / rx-fast / topo-c680a51184f411729dc98582"
      - generic [ref=e78]:
        - heading "Discovery search" [level=2] [ref=e79]
        - paragraph [ref=e80]: bounded / executed
        - generic [ref=e81]:
          - term [ref=e82]: Surfaces considered / safely filtered
          - definition [ref=e83]: 3 / 0
          - term [ref=e84]: Reflection attempts / visibility checks
          - definition [ref=e85]: 3 / 6
          - term [ref=e86]: Accepted / duplicate / rejected
          - definition [ref=e87]: 1 / 5 / 0
          - term [ref=e88]: Budget
          - definition [ref=e89]: Not truncated; configured 6 reflection attempts in bounded mode
      - heading "Paired comparison" [level=2] [ref=e90]
      - generic [ref=e91]:
        - text: Matching comparison recording
        - combobox "Reference recording" [ref=e92]:
          - option "No overlay" [selected]
          - option "ROUND_ROBIN / p5-p5-controlled-alternating-round-b6-r0-20261206T190810Z"
          - option "DISCOVER / p5-p5-controlled-alternating-discover-b6-r0-20261206T190810Z"
          - option "REFIT / p5-p5-controlled-alternating-refit-k4-r0-20261206T190810Z"
          - option "FULL / p5-p5-controlled-alternating-full-r0-20261206T190810Z"
      - paragraph [ref=e93]: Identical physical configuration, clock and seed required. Numerical reference, not field validation.
      - group [ref=e94]:
        - generic "Measured component timings" [ref=e95]
```

# Test source

```ts
  1   | import { test, expect, type Page } from '@playwright/test';
  2   | import { mkdir,writeFile } from 'node:fs/promises';
  3   | import path from 'node:path';
  4   | const evidence=path.resolve('../docs/phase5/screenshots');
  5   | const stamp='20261206T190810Z';
  6   | const id=(scenario:string,label='adapt-b6')=>`p5-${scenario}-${label}-r0-${stamp}`;
  7   | async function open(page:Page,scenario:string,label='adapt-b6') {
  8   |   const identity=id(scenario,label),select=page.getByLabel('Research recording',{exact:true});
  9   |   for(let n=0;n<20;n++){
  10  |     if(await select.locator('option').evaluateAll((a,id)=>a.some(o=>(o as HTMLOptionElement).value===id),identity))break;
  11  |     const count=await select.locator('option').count();
  12  |     await page.getByRole('button',{name:'Load older recordings'}).click();
  13  |     await expect.poll(()=>select.locator('option').count()).toBeGreaterThan(count);
  14  |   }
  15  |   await select.selectOption(identity);
  16  |   await expect(page.locator('.research-accounting')).toContainText('ADAPT:');
  17  |   await expect(page.locator('.research-viewport canvas')).toBeVisible();
  18  | }
  19  | async function seek(page:Page,index:number){
  20  |   const slider=page.getByRole('slider',{name:'Research frame'});await slider.focus();await slider.press('Home');
  21  |   for(let i=0;i<index;i++)await slider.press('ArrowRight');
  22  |   await expect(page.locator('output')).toContainText(`Frame ${index} /`);
  23  |   await expect(page.locator('.research-accounting')).toContainText('ADAPT:');
  24  |   await page.waitForTimeout(200);
  25  | }
  26  | async function shot(page:Page,name:string){await page.waitForTimeout(200);await page.screenshot({path:path.join(evidence,name+'.png')});}
  27  | test('adaptive risk, allocation, fallback, paired measured charts and exact playback',async({page,request})=>{
  28  |   test.setTimeout(120000);await mkdir(evidence,{recursive:true});
  29  |   const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
  30  |   await page.goto('/?workspace=research');await open(page,'p5-urban-multi');
  31  |   await expect(page.getByLabel('Research method',{exact:true})).toHaveValue('ADAPT');
  32  |   await shot(page,'01-adapt-selection');
  33  |   await page.getByText('Adaptive policy and advanced controls',{exact:true}).click();
  34  |   await expect(page.getByLabel('max_refresh_age',{exact:true})).toHaveValue('12');
  35  |   await shot(page,'02-policy-configuration');
  36  |   await page.getByText('Adaptive policy and advanced controls',{exact:true}).click();
  37  |   await seek(page,8);await page.getByLabel('Path colour').selectOption('Receiver risk');
  38  |   await expect(page.getByLabel('Active path legend')).toContainText('not RF power or confidence');
  39  |   await expect(page.getByLabel('Active path legend')).toHaveCount(1);
  40  |   await page.getByText('Scheduler inspector',{exact:true}).click();
  41  |   await page.getByLabel('Scheduler receiver').selectOption('rx-fast');
  42  |   await shot(page,'03-receiver-risk');
  43  |   await page.getByLabel('Scheduler receiver').selectOption('rx-stable');
  44  |   await expect(page.locator('.risk-score')).toContainText('Low heuristic risk');
  45  |   await shot(page,'04-low-risk-receiver');
  46  |   await page.getByLabel('Scheduler receiver').selectOption('rx-fast');
  47  |   await shot(page,'06-feature-contributions');
  48  |   await page.getByText('Allocation by receiver',{exact:true}).scrollIntoViewIfNeeded();
  49  |   await shot(page,'07-budget-allocation');
  50  |   await open(page,'p5-urban-multi','adapt-b1');await seek(page,8);
  51  |   await expect(page.getByTestId('scheduler-inspector')).toContainText('Insufficient budget');
  52  |   await page.getByText('Current candidates deferred / cycle remaining',{exact:true}).scrollIntoViewIfNeeded();
  53  |   await shot(page,'08-search-backlog');
  54  |   await open(page,'p5-controlled-alternating');await seek(page,9);
> 55  |   await page.getByLabel('Scheduler receiver').selectOption('rx-fast');
      |                                               ^ Error: locator.selectOption: Test timeout of 120000ms exceeded.
  56  |   await expect(page.locator('.risk-score')).toContainText('High heuristic risk');
  57  |   await page.locator('.risk-score').scrollIntoViewIfNeeded();await shot(page,'05-high-risk-receiver');
  58  |   await open(page,'p4-reflection-entry');await seek(page,7);
  59  |   await page.getByLabel('Path colour').selectOption('Provenance');
  60  |   const reflection=(await page.getByLabel('Inspect path').locator('option').allTextContents()).find(t=>t.startsWith('specular'))!;
  61  |   await page.getByLabel('Inspect path').selectOption({label:reflection});
  62  |   await expect(page.locator('.research-inspector')).toContainText('new_reflection at frame 7');
  63  |   await page.getByLabel('Inspect path').scrollIntoViewIfNeeded();await shot(page,'09-independent-discovery');
  64  |   await open(page,'p3-urban-reflections');await seek(page,1);
  65  |   await expect(page.getByTestId('scheduler-inspector')).toContainText('near_grazing_outside_verified_reuse_domain');
  66  |   await page.getByTestId('scheduler-inspector').locator('summary').first().scrollIntoViewIfNeeded();
  67  |   await shot(page,'10-mandatory-fallback');
  68  |   await open(page,'p5-urban-multi');await seek(page,8);
  69  |   await page.getByText('Scheduler inspector',{exact:true}).click();
  70  |   await page.getByLabel('Reference recording').selectOption(id('p5-urban-multi','full'));
  71  |   await expect(page.getByTestId('research-comparison')).toContainText('FULL / ADAPT');
  72  |   await page.getByTestId('research-comparison').scrollIntoViewIfNeeded();await shot(page,'11-full-versus-adapt');
  73  |   for(const label of ['refit-k4','discover-b6','round-b6']){
  74  |     await page.getByLabel('Reference recording').selectOption(id('p5-urban-multi',label));
  75  |     await expect(page.getByTestId('research-comparison')).toContainText('not ground truth');
  76  |   }
  77  |   await expect(page.getByTestId('research-comparison')).toContainText('ROUND_ROBIN / ADAPT');
  78  |   await shot(page,'12-fixed-versus-adapt');
  79  |   await page.getByLabel('Reference recording').selectOption(id('p5-urban-multi','full'));
  80  |   await page.getByText('Measured history and accuracy-cost charts',{exact:true}).click();
  81  |   await page.getByRole('button',{name:'Load recorded charts'}).click();
  82  |   await expect(page.getByTestId('adaptive-charts')).toBeVisible();
  83  |   await page.getByTestId('accuracy-cost').scrollIntoViewIfNeeded();await shot(page,'13-accuracy-cost');
  84  |   const history=await (await request.get(`http://127.0.0.1:8017/api/research/runs/${id('p5-urban-multi')}/scheduler-history?reference=${id('p5-urban-multi','full')}`)).json();
  85  |   expect(history.points).toHaveLength(17);
  86  |   await page.getByText('Measured history and accuracy-cost charts',{exact:true}).click();
  87  |   await page.getByLabel('Reference recording').selectOption('');
  88  |   await page.getByLabel('Path colour').selectOption('Receiver risk');
  89  |   await page.getByRole('button',{name:'Perspective',exact:true}).click();await seek(page,0);
  90  |   const video=page.evaluate(async()=>{
  91  |     const canvas=document.querySelector('.research-viewport canvas') as HTMLCanvasElement;
  92  |     const stream=canvas.captureStream(30),recorder=new MediaRecorder(stream,{mimeType:'video/webm;codecs=vp8'}),chunks:Blob[]=[];
  93  |     recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};
  94  |     const done=new Promise<number[]>(resolve=>{recorder.onstop=async()=>{stream.getTracks().forEach(t=>t.stop());resolve(Array.from(new Uint8Array(await new Blob(chunks).arrayBuffer())));};});
  95  |     recorder.start();setTimeout(()=>recorder.stop(),4500);return done;
  96  |   });
  97  |   await page.getByRole('button',{name:'Play replay',exact:true}).click();await page.waitForTimeout(2500);
  98  |   await page.getByRole('button',{name:'Pause replay',exact:true}).click();await shot(page,'14-urban-playback');
  99  |   const bytes=await video;expect(bytes.length).toBeGreaterThan(10000);
  100 |   await writeFile(path.join(evidence,'urban-adaptive-playback.webm'),Buffer.from(bytes));
  101 |   await page.getByRole('button',{name:'Collapse controls',exact:true}).click();
  102 |   await shot(page,'15-clean-city');expect(errors).toEqual([]);
  103 |   await page.setContent('<video muted controls style="width:100%;max-height:95vh"></video>');
  104 |   await page.locator('video').evaluate((v,src)=>{(v as HTMLVideoElement).src=src;},'data:video/webm;base64,'+Buffer.from(bytes).toString('base64'));
  105 |   await expect.poll(()=>page.locator('video').evaluate(v=>(v as HTMLVideoElement).videoWidth)).toBeGreaterThan(0);
  106 |   await page.locator('video').evaluate(v=>(v as HTMLVideoElement).play());await page.waitForTimeout(1000);
  107 |   await page.locator('video').screenshot({path:path.join(evidence,'video-inspection.png')});
  108 | });
  109 | 
  110 | test('genuine adaptive urban worker preserves responsive renderer and persisted policy',async({page,request})=>{
  111 |   test.setTimeout(120000);await mkdir(evidence,{recursive:true});
  112 |   await page.goto('/?workspace=research');await open(page,'p5-urban-multi');
  113 |   const posted=page.waitForResponse(r=>r.url().endsWith('/api/research/runs')&&r.request().method()==='POST');
  114 |   await page.getByRole('button',{name:'Compute recording',exact:true}).click();const run=await (await posted).json();
  115 |   expect(run.method.id).toBe('ADAPT');expect(run.method.policy.name).toBe('p5-interpretable-v1');
  116 |   await page.evaluate(()=>window.waveTwinCity!.resetMetrics());const orbit=page.evaluate(()=>window.waveTwinCity!.orbit(90000));
  117 |   const start=performance.now();await page.getByLabel('Path colour').selectOption('Receiver risk');
  118 |   await expect(page.getByLabel('Path colour')).toHaveValue('Receiver risk');const interactionMs=performance.now()-start;
  119 |   await expect(page.locator('.research-config')).toContainText('completed / 17 of 17 frames',{timeout:90000});
  120 |   await page.evaluate(()=>window.waveTwinCity!.stopOrbit());await orbit;
  121 |   const metrics=await page.evaluate(()=>window.waveTwinCity!.snapshot());const times=metrics.frameTimesMs;
  122 |   const mean=times.reduce((a,b)=>a+b,0)/times.length;
  123 |   await writeFile(path.join(evidence,'adaptive-renderer.json'),JSON.stringify({run:run.id,interactionMs,mean_camera_fps:1000/mean,scope:'Actual render callbacks during owned ADAPT worker including initialization; renderer FPS independent of solver rate',...metrics},null,2));
  124 |   expect(times.length).toBeGreaterThan(30);expect(1000/mean).toBeGreaterThanOrEqual(30);
  125 |   await seek(page,1);await page.getByText('Scheduler inspector',{exact:true}).click();
  126 |   await expect(page.getByTestId('scheduler-inspector')).toContainText('Budget 6 / 6');
  127 |   const f=await (await request.get(`http://127.0.0.1:8017/api/research/runs/${run.id}/frames/1`)).json();
  128 |   expect(f.schema_version).toBe('5.0');expect(f.scheduler.used_budget).toBe(6);expect(f.accounting.validated_reused_paths).toBeGreaterThan(0);
  129 | });
  130 | 
```