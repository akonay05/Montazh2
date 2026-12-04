// node cartoon/render.js [--stills t1,t2,...] -> frames piped to ffmpeg (out/cartoon_silent.mp4)
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const FPS = 30;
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
    console.log('total', total); await browser.close(); return;
  }
  const out = path.resolve(__dirname, '../out/cartoon_silent.mp4');
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.ceil(total * FPS);
  for (let f = 0; f < n; f++) {
    await page.evaluate(t => draw(t), f / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 150 === 0) console.log(`${f}/${n}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  console.log('done', out, total.toFixed(2) + 's');
  const fs = require('fs');
  const voice = path.resolve(__dirname, '../assets/voice_short.mp3');
  if (fs.existsSync(voice)) {
    await new Promise(r => spawn('python3', [path.resolve(__dirname, 'music.py'), String(total)], { stdio: 'inherit', cwd: path.resolve(__dirname, '..') }).on('close', r));
    const ms = Math.round(1000 * (await page.evaluate(() => VOICE.offset)));
    await new Promise(r => spawn('ffmpeg', ['-v', 'error', '-y', '-i', out, '-i', voice, '-i', path.resolve(__dirname, '../out/music.wav'),
      '-filter_complex', `[1:a]adelay=${ms}|${ms},apad[v];[2:a]volume=0.16[m];[v][m]amix=inputs=2:duration=shortest:normalize=0[a]`,
      '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', total.toFixed(2), '-movflags', '+faststart',
      path.resolve(__dirname, '../out/cartoon_video.mp4')], { stdio: 'inherit' }).on('close', r));
    console.log('final out/cartoon_video.mp4');
  }
  await browser.close();
})();
