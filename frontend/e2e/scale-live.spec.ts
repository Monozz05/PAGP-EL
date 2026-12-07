import { test, expect } from '@playwright/test';
import { writeFile } from 'node:fs/promises';
test('B2 live coverage keeps city interactive and reuses numerical cache', async ({page,request}) => {
  test.setTimeout(180000);
  await page.goto('/?workspace=coverage');
  await page.getByLabel('Saved map',{exact:true}).selectOption('p8-coverage-cell-5-20261207T053548Z');
  await expect(page.getByRole('combobox',{name:'Scene',exact:true})).toHaveValue('bengaluru-indiranagar-1200');
  await page.waitForFunction(()=> (window.waveTwinCity?.snapshot().triangles ?? 0)>40000);
  await page.getByText('Advanced configuration',{exact:true}).click();
  await page.getByRole('spinbutton',{name:'Seed',exact:true}).fill(String(Date.now()%1000000000));
  await page.getByRole('button',{name:'Generate coverage',exact:true}).click();
  await expect(page.getByLabel('Saved map',{exact:true})).toHaveValue(/^coverage-/, {timeout:30000});
  const id=await page.getByLabel('Saved map',{exact:true}).inputValue();
  const before=await (await request.get(`/api/coverage/${id}`)).json();
  expect(['pending','initializing','running']).toContain(before.state);
  const start=performance.now();
  await page.getByRole('button',{name:'Top-down',exact:true}).click();
  const interactionMs=performance.now()-start;
  const sample=await page.evaluate(async()=>{window.waveTwinCity!.resetMetrics();await window.waveTwinCity!.orbit(1500);return window.waveTwinCity!.snapshot();});
  expect(sample.frameTimesMs.length).toBeGreaterThan(10);
  await expect.poll(async()=> (await (await request.get(`/api/coverage/${id}`)).json()).state,{timeout:120000}).toBe('completed');
  const result=await (await request.get(`/api/coverage/${id}/result`)).json();
  const cached=await (await request.post('/api/coverage',{data:result.config})).json();
  expect(cached.id).toBe(id);
  await writeFile('../docs/phase10/browser/regression/phase8/screenshots/live.json',JSON.stringify({id,before:before.state,interactionMs,sample,cachedId:cached.id,timings:result.timings_s},null,2));
});

