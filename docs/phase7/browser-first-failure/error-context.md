# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: coverage.spec.ts >> genuine coverage workspace, binary replay, cell inspection and profiler
- Location: e2e\coverage.spec.ts:5:1

# Error details

```
Test timeout of 120000ms exceeded.
```

```
Error: locator.selectOption: Test timeout of 120000ms exceeded.
Call log:
  - waiting for getByLabel('Saved map', { exact: true })

```

# Page snapshot

```yaml
- main [ref=e3]:
  - generic [ref=e4]:
    - link "WAVE TWIN Coverage Analysis" [ref=e5] [cursor=pointer]:
      - /url: /?workspace=coverage
      - generic [ref=e6]: WAVE TWIN
      - generic [ref=e7]: Coverage Analysis
    - navigation [ref=e8]:
      - link "Research lab" [ref=e9] [cursor=pointer]:
        - /url: /?workspace=research
      - link "Dynamic lab" [ref=e10] [cursor=pointer]:
        - /url: /?workspace=dynamic
      - link "Scene studio" [ref=e11] [cursor=pointer]:
        - /url: /?workspace=static
    - button "GPU Profiler" [ref=e12] [cursor=pointer]
    - button "Collapse panels" [ref=e13] [cursor=pointer]
  - complementary [ref=e14]:
    - text: SPATIAL RADIO MAPS
    - heading "Configure coverage" [level=2] [ref=e15]
    - paragraph [ref=e16]: Native Sionna ? 3.5 GHz
    - generic [ref=e17]:
      - text: Scene
      - combobox "Scene" [ref=e18]:
        - option "Indiranagar ? 332 ? 331 m" [selected]
        - option "Controlled free space"
        - option "Controlled planar reflection"
        - option "Controlled obstruction snapshot"
    - generic [ref=e19]:
      - text: Snapshot source
      - combobox "Snapshot source" [ref=e20]:
        - option "Static scene" [selected]
        - option "Recorded research frame"
        - option "Recorded dynamic frame"
    - generic [ref=e21]:
      - text: Resolution
      - combobox "Resolution" [ref=e22]:
        - option "Draft ? 10 m"
        - option "Preview ? 5 m" [selected]
        - option "Detailed ? 2 m"
        - option "High ? 1 m"
        - option "Ultra ? 0.5 m"
    - generic [ref=e23]:
      - text: Measurement height (m)
      - spinbutton "Measurement height (m)" [ref=e24]: "1.5"
    - generic [ref=e25]:
      - button "1 m" [ref=e26] [cursor=pointer]
      - button "1.5 m" [ref=e27] [cursor=pointer]
      - button "3 m" [ref=e28] [cursor=pointer]
      - button "5 m" [ref=e29] [cursor=pointer]
      - button "10 m" [ref=e30] [cursor=pointer]
    - generic [ref=e31]:
      - text: Samples per transmitter
      - combobox "Samples per transmitter" [ref=e32]:
        - option "10000"
        - option "100000" [selected]
        - option "500000"
        - option "1000000"
        - option "2000000"
    - generic [ref=e33]:
      - text: Reflection depth
      - combobox "Reflection depth" [ref=e34]:
        - option "0 ? direct only"
        - option "1 ? static specular" [selected]
    - group [ref=e35]:
      - generic "Advanced configuration" [ref=e36] [cursor=pointer]
    - paragraph [ref=e37]: "67 rows ? 67 columns. Limits: 2M transmitter-cells; 4M total samples. Resolution does not establish accuracy."
    - button "Generate coverage" [ref=e38] [cursor=pointer]
    - generic [ref=e39]:
      - text: Saved map
      - combobox "Saved map" [ref=e40]:
        - option "Choose a recording"
        - option "p7-snapshot-urban-16-20261206T214929Z ? completed"
        - option "p7-snapshot-urban-8-20261206T214929Z ? completed"
        - option "p7-snapshot-urban-0-20261206T214929Z ? completed"
        - option "p7-snapshot-controlled-16-20261206T214929Z ? completed"
        - option "p7-snapshot-controlled-8-20261206T214929Z ? completed"
        - option "p7-snapshot-controlled-0-20261206T214929Z ? completed"
        - option "p7-power-20261206T214929Z ? completed"
        - option "p7-multi-20261206T214929Z ? completed"
        - option "p7-urban-5-10-20261206T214929Z ? completed"
        - option "p7-urban-5-5-20261206T214929Z ? completed"
        - option "p7-urban-0-5-1-5-20261206T214929Z ? completed"
        - option "p7-urban-1-1-5-20261206T214929Z ? failed"
        - option "p7-urban-2-1-5-20261206T214929Z ? completed" [selected]
        - option "p7-urban-5-1-5-20261206T214929Z ? completed"
        - option "p7-urban-10-1-5-20261206T214929Z ? completed"
        - option "p7-reflection-1-20261206T214717Z ? completed"
        - option "p7-reflection-0-20261206T214717Z ? completed"
        - option "p7-free-500000-42-20261206T214717Z ? completed"
        - option "p7-free-500000-29-20261206T214717Z ? completed"
        - option "p7-free-500000-11-20261206T214717Z ? completed"
        - option "p7-free-100000-42-20261206T214717Z ? completed"
        - option "p7-free-100000-29-20261206T214717Z ? completed"
        - option "p7-free-100000-11-20261206T214717Z ? completed"
        - option "p7-free-10000-42-20261206T214717Z ? completed"
        - option "p7-free-10000-29-20261206T214717Z ? completed"
        - option "p7-free-10000-11-20261206T214717Z ? completed"
        - option "p7-urban-preview ? completed"
    - generic [ref=e41]: Saved immutable radio map
  - generic [ref=e42]:
    - generic [ref=e43]:
      - button "Perspective" [ref=e44] [cursor=pointer]
      - button "Top-down" [ref=e45] [cursor=pointer]
      - button "Street" [ref=e46] [cursor=pointer]
      - generic [ref=e47]:
        - checkbox "Coverage overlay" [checked] [ref=e48]
        - text: Coverage overlay
    - generic:
      - generic: Received signal strength ? dBm
      - generic:
        - generic: "-61.0"
        - generic: "-52.4"
        - generic: "-43.8"
        - generic: "-35.2"
        - generic: "-26.6"
      - generic: "Gray: zero / unavailable log value. Nearest cells; no interpolation.Measurement plane at 1.5 m ? 2 m cellsStatic scene"
  - complementary [ref=e52]:
    - text: MAP & CELL INSPECTOR
    - heading "Spatial measurements" [level=2] [ref=e53]
    - generic [ref=e54]:
      - text: Metric
      - combobox "Metric" [ref=e55]:
        - option "Received power" [selected]
        - option "Path gain"
        - option "Strongest transmitter power"
        - option "Strongest transmitter identity"
        - option "Total incoherent power"
    - generic [ref=e56]:
      - text: Transmitter
      - combobox "Transmitter" [ref=e57]:
        - option "tx-01 ? 30 dBm" [selected]
    - generic [ref=e58]:
      - text: Opacity
      - slider "Coverage opacity" [ref=e59]: "0.7"
    - generic [ref=e60]:
      - checkbox "Outdoor footprint exclusion" [checked] [ref=e61]
      - text: Outdoor footprint exclusion
    - generic [ref=e62]:
      - checkbox "Ground-projected presentation" [ref=e63]
      - text: Ground-projected presentation
    - generic [ref=e64]:
      - checkbox "Classic RF palette" [ref=e65]
      - text: Classic RF palette
    - generic [ref=e66]:
      - checkbox "Automatic colour range" [checked] [ref=e67]
      - text: Automatic colour range
    - generic [ref=e68]:
      - heading "Selected discrete cell" [level=3] [ref=e69]
      - paragraph [ref=e70]: Click the measurement plane to inspect raw data.
    - group [ref=e71]:
      - generic "Coverage statistics" [ref=e72] [cursor=pointer]
      - generic [ref=e73]:
        - text: Threshold (dBm)
        - spinbutton "Threshold (dBm)" [ref=e74]: "-90"
      - generic [ref=e75]:
        - generic [ref=e76]:
          - term [ref=e77]: eligible cells
          - definition [ref=e78]: "15120"
        - generic [ref=e79]:
          - term [ref=e80]: valid estimate cells
          - definition [ref=e81]: "15120"
        - generic [ref=e82]:
          - term [ref=e83]: positive cells
          - definition [ref=e84]: "3914.0"
        - generic [ref=e85]:
          - term [ref=e86]: zero estimate cells
          - definition [ref=e87]: "11206"
        - generic [ref=e88]:
          - term [ref=e89]: unavailable cells
          - definition [ref=e90]: "0.0000"
        - generic [ref=e91]:
          - term [ref=e92]: min dbm
          - definition [ref=e93]: "-61.017"
        - generic [ref=e94]:
          - term [ref=e95]: max dbm
          - definition [ref=e96]: "-26.580"
        - generic [ref=e97]:
          - term [ref=e98]: median positive dbm
          - definition [ref=e99]: "-47.816"
        - generic [ref=e100]:
          - term [ref=e101]: p10 positive dbm
          - definition [ref=e102]: "-53.635"
        - generic [ref=e103]:
          - term [ref=e104]: p90 positive dbm
          - definition [ref=e105]: "-39.855"
        - generic [ref=e106]:
          - term [ref=e107]: mean linear w
          - definition [ref=e108]: "1.3387e-8"
        - generic [ref=e109]:
          - term [ref=e110]: threshold dbm
          - definition [ref=e111]: "-90.000"
        - generic [ref=e112]:
          - term [ref=e113]: above threshold area m2
          - definition [ref=e114]: "15656"
        - generic [ref=e115]:
          - term [ref=e116]: eligible area m2
          - definition [ref=e117]: "60480"
        - generic [ref=e118]:
          - term [ref=e119]: percent eligible above
          - definition [ref=e120]: "25.886"
        - generic [ref=e121]:
          - term [ref=e122]: weak estimated area m2
          - definition [ref=e123]: "44824"
      - text: Full cells whose centers are inside requested bounds; optional outdoor mask excludes footprint-intersecting cells. Zero estimates included; unknown values excluded from numerical mean.
    - group [ref=e124]:
      - generic "Comparison & exports" [ref=e125] [cursor=pointer]
      - option "Choose comparison" [selected]
      - option "p7-snapshot-urban-16-20261206T214929Z"
      - option "p7-snapshot-urban-8-20261206T214929Z"
      - option "p7-snapshot-urban-0-20261206T214929Z"
      - option "p7-snapshot-controlled-16-20261206T214929Z"
      - option "p7-snapshot-controlled-8-20261206T214929Z"
      - option "p7-snapshot-controlled-0-20261206T214929Z"
      - option "p7-power-20261206T214929Z"
      - option "p7-multi-20261206T214929Z"
      - option "p7-urban-5-10-20261206T214929Z"
      - option "p7-urban-5-5-20261206T214929Z"
      - option "p7-urban-0-5-1-5-20261206T214929Z"
      - option "p7-urban-5-1-5-20261206T214929Z"
      - option "p7-urban-10-1-5-20261206T214929Z"
      - option "p7-reflection-1-20261206T214717Z"
      - option "p7-reflection-0-20261206T214717Z"
      - option "p7-free-500000-42-20261206T214717Z"
      - option "p7-free-500000-29-20261206T214717Z"
      - option "p7-free-500000-11-20261206T214717Z"
      - option "p7-free-100000-42-20261206T214717Z"
      - option "p7-free-100000-29-20261206T214717Z"
      - option "p7-free-100000-11-20261206T214717Z"
      - option "p7-free-10000-42-20261206T214717Z"
      - option "p7-free-10000-29-20261206T214717Z"
      - option "p7-free-10000-11-20261206T214717Z"
      - option "p7-urban-preview"
    - group [ref=e126]:
      - generic "Scientific assumptions & timing" [ref=e127] [cursor=pointer]
```

# Test source

```ts
  1  | import {test,expect} from "@playwright/test";
  2  | import {mkdir,writeFile} from "node:fs/promises";
  3  | import path from "node:path";
  4  | const out=path.resolve("../docs/phase7/screenshots");
  5  | test("genuine coverage workspace, binary replay, cell inspection and profiler",async({page,request})=>{
  6  |  test.setTimeout(120000);await mkdir(out,{recursive:true});const errors:string[]=[];page.on("pageerror",e=>errors.push(e.message));
  7  |  const list=await (await request.get("/api/coverage")).json();const runs=list.runs.filter((r:{state:string})=>r.state==="completed");
> 8  |  await page.goto("/?workspace=coverage");await page.getByLabel("Saved map",{exact:true}).selectOption("p7-urban-preview");await expect(page.locator("canvas")).toBeVisible();await expect(page.locator(".coverage-legend")).toContainText("1.5 m");
     |                                                                                          ^ Error: locator.selectOption: Test timeout of 120000ms exceeded.
  9  |  const shot=async(name:string)=>{await page.waitForTimeout(250);await page.screenshot({path:path.join(out,name+".png")});};
  10 |  await shot("01-workspace");await shot("02-perspective");await page.getByRole("button",{name:"Top-down",exact:true}).click();await shot("03-top-down");
  11 |  await page.waitForFunction(()=>!!window.waveTwinCity);const p=await page.evaluate(()=>window.waveTwinCity!.project([2,2.5,1.5]));await page.mouse.click(p[0],p[1]);await expect(page.getByTestId("coverage-cell")).toBeVisible();await shot("05-cell-inspection");
  12 |  await page.getByRole("button",{name:"Street",exact:true}).click();await shot("04-street");await page.getByRole("button",{name:"Perspective",exact:true}).click();
  13 |  await page.getByLabel("Coverage opacity").fill("0.35");await shot("08-opacity");await page.getByLabel("Automatic colour range").uncheck();await shot("09-fixed-scale");
  14 |  for(const [match,name] of [["urban-5-5-","06-height"],["urban-2-1-5-","07-resolution"],["snapshot-controlled-0-","10-before"],["snapshot-controlled-8-","11-during"],["snapshot-controlled-16-","12-after"]]){
  15 |   const r=runs.find((r:{id:string})=>r.id.includes(match));if(r){await page.getByLabel("Saved map",{exact:true}).selectOption(r.id);await expect(page.locator(".coverage-job")).toContainText("Saved immutable");await page.waitForTimeout(1000);await shot(name);}
  16 |  }
  17 |  await page.getByLabel("Saved map",{exact:true}).selectOption("p7-urban-preview");await page.waitForTimeout(1000);await page.reload();await page.getByLabel("Saved map",{exact:true}).selectOption("p7-urban-preview");await expect(page.locator("canvas")).toBeVisible();await shot("13-retrieval");await shot("14-statistics");
  18 |  await page.getByRole("button",{name:"GPU Profiler",exact:true}).click();await expect(page.getByRole("dialog")).toContainText("Native Sionna coverage computation");await shot("15-profiler");await page.getByRole("button",{name:"Return to city"}).click();
  19 |  await page.getByRole("button",{name:"Collapse panels"}).click();await shot("16-clean-city");
  20 |  await page.evaluate(()=>window.waveTwinCity!.resetMetrics());await page.evaluate(()=>window.waveTwinCity!.orbit(2000));const metrics=await page.evaluate(()=>window.waveTwinCity!.snapshot());
  21 |  await writeFile(path.join(out,"renderer.json"),JSON.stringify({metrics,scope:"Render callbacks during controlled orbit, not visible FPS",errors},null,2));expect(errors).toEqual([]);
  22 | });
  23 | 
```