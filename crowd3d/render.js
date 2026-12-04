// node crowd3d/render.js [--stills t1,t2,... outdir]  -> out/crowd_video.mp4
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..'), FPS = 30;
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.ttf': 'font/ttf', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const f = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!f.startsWith(ROOT) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
}).listen(0);
const run = (cmd, args) => new Promise((ok, no) => spawn(cmd, args, { stdio: 'inherit', cwd: ROOT }).on('close', c => c ? no(new Error(cmd + ' ' + c)) : ok()));
(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  page.on('console', m => m.type() === 'error' && console.error('console:', m.text()));
  await page.goto(`http://127.0.0.1:${server.address().port}/crowd3d/index.html`);
  await page.waitForFunction(() => window.READY, null, { timeout: 120000 });
  await page.evaluate(() => document.fonts.ready);
  const total = await page.evaluate(() => window.TOTAL_DUR);
  const stage = await page.$('#stage');
  const si = process.argv.indexOf('--stills');
  if (si > 0) {
    const dir = path.resolve(process.argv[si + 2] || '.');
    for (const t of process.argv[si + 1].split(',').map(Number)) {
      const t0 = Date.now(); await page.evaluate(t => draw(t), t);
      await stage.screenshot({ path: path.join(dir, `still_${t}.png`) });
      console.log('still', t, Date.now() - t0, 'ms');
    }
    await browser.close(); server.close(); return;
  }
  const silent = path.join(ROOT, 'out/crowd_silent.mp4');
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', silent], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round(total * FPS), T0 = Date.now();
  for (let f = 0; f < n; f++) {
    await page.evaluate(t => draw(t), f / FPS);
    const buf = await stage.screenshot({ type: 'jpeg', quality: 94 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 60 === 0) console.log(`${f}/${n}  ${((Date.now() - T0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  await browser.close(); server.close();
  const off = await Promise.resolve(0.3);
  await run('python3', ['crowd3d/music.py', String(total)]);
  const ms = Math.round(off * 1000);
  await run('ffmpeg', ['-v', 'error', '-y', '-i', silent, '-i', 'assets/voice_crowd.mp3', '-i', 'out/crowd_music.wav',
    '-filter_complex', `[1:a]adelay=${ms}|${ms},apad,volume=1.0[v];[2:a]volume=1.25[m];[v][m]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.95[a]`,
    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', total.toFixed(2), '-movflags', '+faststart', 'out/crowd_video.mp4']);
  console.log('final out/crowd_video.mp4');
})();
