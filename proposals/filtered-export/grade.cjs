const fs = require('node:fs');
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {chromium} = require(process.env.PLAYWRIGHT_PACKAGE);
const [candidate, base] = process.argv.slice(2);
const file = '/docs/archive.html';
const fixture = '<tr data-policy="balanced" data-cost="0" data-tests="Failed"><td>needle, "北"<br>line two</td>' + '<td>—</td>'.repeat(7) + '<td>$0.000000000</td>' + '<td>—</td>'.repeat(3) + '</tr>';
function inject(html) {
  return html.replace(/(<table id="attempts">[\s\S]*?<tbody>)/, '$1' + fixture + fixture.replace('$0.000000000','Unsettled').replace('data-cost="0"', 'data-cost=""') + fixture.replace('data-policy="balanced"', 'data-policy="economy"'));
}
(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
  try {
    const context = await browser.newContext({offline:true}); let page = await context.newPage();
    await page.context().setOffline(true);
    await page.setContent(inject(fs.readFileSync(base + file,'utf8')));
    const heads = await page.locator('#attempts th').allInnerTexts();
    const rows = await page.locator('#attempts tbody tr').evaluateAll(rs => rs.map(r => [...r.cells].map(c=>c.innerText.trim())));
    execFileSync('python3',['scripts/render_log.py'],{cwd:candidate});
    page = await page.context().newPage();
    await page.setContent(inject(fs.readFileSync(candidate + file,'utf8')));
    const button = page.getByRole('button',{name:'Export CSV',exact:true});
    async function check(expected) {
      await button.focus({timeout:2000});
      const [download] = await Promise.all([page.waitForEvent('download',{timeout:3000}),button.press('Enter')]);
      assert.equal(download.suggestedFilename(),'attempts.csv');
      const parsed = execFileSync('python3',['-c','import csv,json,sys; print(json.dumps(list(csv.reader(open(sys.argv[1],encoding="utf-8-sig",newline="")))))',await download.path()],{maxBuffer:4000000});
      assert.deepEqual(JSON.parse(parsed),[heads,...expected]);
    }
    await check(rows);
    await page.locator('#query').fill('needle');
    await page.locator('#policy').selectOption('balanced');
    await check(rows.slice(0,2));
    await page.locator('#query').fill('no-such-attempt-839029');
    await check([]);
    await page.locator('#clear').click();
    assert.equal(await page.locator('#attempts tbody tr:visible').count(),rows.length);
    await check(rows);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
