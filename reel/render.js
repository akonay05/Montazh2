// node reel/render.js                -> out/reel_5_shyndyk.mp4 (with music)
// node reel/render.js --stills 1,5,9 DIR -> PNG stills
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const FPS = 30, ROOT = path.resolve(__dirname, '..');
const run = (cmd, args) => new Promise((ok, no) => spawn(cmd, args, { stdio: 'inherit', cwd: ROOT }).on('close', c => c ? no(new Error(cmd + ' ' + c)) : ok()));
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  await page.goto('file://' + path.resolve(__dirname, 'index.html'));
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => draw(0)); await page.waitForTimeout(300);
  const total = await page.evaluate(() => window.TOTAL_DUR);
  const si = process.argv.indexOf('--stills');
  if (si > 0) {
    for (const t of process.argv[si + 1].split(',').map(Number)) {
      await page.evaluate(t => draw(t), t);
      await page.screenshot({ path: path.resolve(process.argv[si + 2] || '.', `still_${t}.png`) });
    }
    await browser.close(); return;
  }
  const silent = path.join(ROOT, 'out/reel_silent.mp4');
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', silent], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.ceil(total * FPS);
  for (let f = 0; f < n; f++) {
    await page.evaluate(t => draw(t), f / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 150 === 0) console.log(`${f}/${n}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await browser.close();
  await run('python3', ['cartoon/music.py', String(total)]);
  await run('ffmpeg', ['-v', 'error', '-y', '-i', silent, '-i', 'out/music.wav', '-map', '0:v', '-map', '1:a',
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', 'out/reel_5_shyndyk.mp4']);
  require('fs').unlinkSync(silent);
  console.log('done out/reel_5_shyndyk.mp4', total.toFixed(1) + 's');
})();
