// node render.js FRAMES_DIR OUT.mp4            -> silent video + out/sfx.json
// node render.js FRAMES_DIR --stills 1.5,4,... DIR -> PNG stills
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path'), fs = require('fs');
const FPS = 30;
(async () => {
  const frames = path.resolve(process.argv[2]);
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('CONSOLE', m.text()); });
  await page.goto('file://' + path.resolve(__dirname, 'index.html') + '?frames=' + encodeURIComponent(frames));
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => draw(0)); await page.waitForTimeout(300);
  const total = await page.evaluate(() => window.TOTAL_DUR);
  const si = process.argv.indexOf('--stills');
  if (si > 0) {
    const dir = path.resolve(process.argv[si + 2] || '.'); fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, 'sfx.json'), JSON.stringify(await page.evaluate(() => SFX)));
    for (const t of process.argv[si + 1].split(',').map(Number)) {
      await page.evaluate(t => draw(t), t);
      await page.screenshot({ path: path.join(dir, `s_${t.toFixed(2)}.jpg`), type: 'jpeg', quality: 85 });
    }
    await browser.close(); return;
  }
  const out = path.resolve(process.argv[3]);
  fs.writeFileSync(out.replace(/\.mp4$/, '_sfx.json'), JSON.stringify(await page.evaluate(() => SFX)));
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round(total * FPS);
  const t0 = Date.now();
  for (let f = 0; f < n; f++) {
    await page.evaluate(t => draw(t), f / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 94 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 60 === 0) console.log(`${f}/${n}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  console.log('done', out);
  await browser.close();
})();
