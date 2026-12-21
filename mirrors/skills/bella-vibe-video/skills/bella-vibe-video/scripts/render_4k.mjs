// 4K Opaque (.mp4 H.264) & Transparent Alpha (.mov ProRes 4444) deterministic renderer for bella-vibe-video
import fs from 'fs';
import path from 'path';
import { spawn, execFileSync } from 'child_process';
import { pathToFileURL } from 'url';

const argv = process.argv.slice(2);
const hasFlag = k => argv.includes(k);
const getOpt = (k, d = '') => {
  const i = argv.indexOf(k);
  return i >= 0 && i + 1 < argv.length ? argv[i + 1] : d;
};

const engineDir = path.resolve(getOpt('--engine', ''));
const demoDir = path.resolve(getOpt('--demo', ''));
const sizeStr = getOpt('--size', '3840x2160');
const fps = Number(getOpt('--fps', '30'));
const workers = Number(getOpt('--workers', '3'));
const query = getOpt('--q', '');
const alpha = hasFlag('--alpha');
const ffmpegBin = getOpt('--ffmpeg', 'ffmpeg');
const stillsArg = getOpt('--stills', '');
const stillDir = getOpt('--still-dir', '');
const outPath = getOpt('--out', '');

const sizeMatch = /^(\d+)x(\d+)$/.exec(sizeStr);
if (!sizeMatch) {
  console.error(`Invalid --size "${sizeStr}", expected WxH`);
  process.exit(2);
}
const W = Number(sizeMatch[1]);
const H = Number(sizeMatch[2]);
if (W < 16 || H < 16 || W > 8192 || H > 8192 || W % 2 !== 0 || H % 2 !== 0) {
  console.error(`--size "${sizeStr}" must use even dimensions between 16 and 8192`);
  process.exit(2);
}

const pageModulePath = path.join(engineDir, 'core', 'render', 'page.mjs');
if (!fs.existsSync(pageModulePath)) {
  console.error(`Engine page.mjs not found at ${pageModulePath}`);
  process.exit(2);
}

const { openDemo, closeServer, requireDemo, glLost, GL_LOST_HELP } = await import(pathToFileURL(pageModulePath).href);
requireDemo(demoDir);

async function forceTransparentPage(page) {
  await page.evaluate(() => {
    document.documentElement.style.setProperty('background', 'transparent', 'important');
    document.documentElement.style.setProperty('background-color', 'transparent', 'important');
    if (document.body) {
      document.body.style.setProperty('background', 'transparent', 'important');
      document.body.style.setProperty('background-color', 'transparent', 'important');
    }
  });
}

// Mode 1: Fast 4K Stills Inspection
if (stillsArg) {
  const times = stillsArg.split(',').map(s => Number(s.trim())).filter(n => Number.isFinite(n) && n >= 0);
  const targetDir = path.resolve(stillDir || path.join(demoDir, 'out', 'stills'));
  fs.mkdirSync(targetDir, { recursive: true });
  const { browser, page } = await openDemo(demoDir, { w: W, h: H, q: query });
  if (alpha) await forceTransparentPage(page);
  const dur = await page.evaluate(() => window.DUR);
  const outputs = [];
  for (let i = 0; i < times.length; i++) {
    const t = Math.min(times[i], Math.max(0, Number(dur) - 0.001));
    await page.evaluate(sec => window.render(sec), t);
    const fname = `still_${String(i).padStart(2, '0')}_${t.toFixed(2)}s.png`;
    const fpath = path.join(targetDir, fname);
    await page.screenshot({ path: fpath, type: 'png', omitBackground: alpha });
    const lost = await glLost(page);
    if (lost) {
      await browser.close();
      closeServer();
      console.error(`WebGL context lost at t=${t}: ${GL_LOST_HELP}`);
      process.exit(1);
    }
    outputs.push(fpath);
  }
  await browser.close();
  closeServer();
  console.log(JSON.stringify({ mode: 'stills', alpha, width: W, height: H, duration: dur, files: outputs }));
  process.exit(0);
}

// Mode 2: Full Deterministic 4K Video Render
const defaultExt = alpha ? '.mov' : '.mp4';
const finalOut = path.resolve(outPath || path.join(demoDir, 'out', `video${defaultExt}`));
const outDir = path.dirname(finalOut);
const baseName = path.basename(finalOut, path.extname(finalOut));
fs.mkdirSync(outDir, { recursive: true });

const segExt = alpha ? 'mov' : 'mp4';
const segDir = fs.mkdtempSync(path.join(outDir, `.${baseName}_segs-`));
const procs = new Set();
let cleaned = false;

const cleanup = () => {
  if (cleaned) return;
  cleaned = true;
  for (const p of procs) {
    try { p.kill('SIGKILL'); } catch {}
  }
  try { fs.rmSync(segDir, { recursive: true, force: true, maxRetries: 8, retryDelay: 100 }); } catch {}
};
process.on('exit', cleanup);
for (const sig of ['SIGINT', 'SIGTERM']) {
  process.on(sig, () => { cleanup(); process.exit(130); });
}
const fail = msg => {
  console.error(msg);
  cleanup();
  closeServer();
  process.exit(1);
};

const probe = await openDemo(demoDir, { w: W, h: H, q: query });
const DUR = await probe.page.evaluate(() => window.DUR);
await probe.browser.close();
if (!(DUR > 0)) fail(`window.DUR must be > 0, got ${DUR}`);

const TOTAL = Math.max(1, Math.round(DUR * fps));
const wkCount = Math.max(1, Math.min(workers, TOTAL));
const per = Math.ceil(TOTAL / wkCount);
const t0 = Date.now();
let abort = null;

try {
  await Promise.all([...Array(wkCount)].map(async (_, w) => {
    const a = w * per;
    const b = Math.min(TOTAL, a + per);
    if (a >= b) return;

    const { browser, page } = await openDemo(demoDir, { w: W, h: H, q: query });
    if (alpha) await forceTransparentPage(page);

    const ffArgs = alpha
      ? [
          '-y', '-loglevel', 'error',
          '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
          '-c:v', 'prores_ks', '-profile:v', '4444', '-vendor', 'apl0', '-pix_fmt', 'yuva444p10le',
          `seg_${w}.${segExt}`
        ]
      : [
          '-y', '-loglevel', 'error',
          '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
          '-c:v', 'libx264', '-preset', 'fast', '-crf', '15', '-pix_fmt', 'yuv420p',
          `seg_${w}.${segExt}`
        ];

    const ff = spawn(ffmpegBin, ffArgs, { cwd: segDir, stdio: ['pipe', 'inherit', 'inherit'] });
    procs.add(ff);
    ff.on('close', () => procs.delete(ff));

    let dead = null;
    let resolveClose;
    const closed = new Promise(r => { resolveClose = r; });
    ff.on('close', code => resolveClose(code));
    ff.on('error', e => { dead = e.message; resolveClose(-1); });
    ff.stdin.on('error', () => { dead ??= 'ffmpeg closed stdin early'; });

    for (let f = a; f < b && !dead && !abort; f++) {
      await page.evaluate(t => window.render(t), f / fps);
      const buf = alpha
        ? await page.screenshot({ type: 'png', omitBackground: true })
        : await page.screenshot({ type: 'jpeg', quality: 96 });
      if (dead) break;
      if (!ff.stdin.write(buf)) {
        await Promise.race([new Promise(r => ff.stdin.once('drain', r)), closed]);
      }
      if ((f - a) % 45 === 44 || f === b - 1) {
        const lost = await glLost(page);
        if (lost) {
          abort ??= `WebGL context lost in worker ${w}: ${GL_LOST_HELP}`;
          break;
        }
      }
    }

    ff.stdin.end();
    const code = await closed;
    await browser.close();
    if (abort) return;
    if (dead || code !== 0) {
      fail(`ffmpeg failed in worker ${w}: ${dead || 'exit ' + code}`);
    }
  }));
} catch (err) {
  fail(`Render error: ${String(err.message || err)}`);
}

if (abort) fail(abort);

const listFile = path.join(segDir, 'segs.txt');
const segLines = [...Array(wkCount)]
  .map((_, w) => (w * per < TOTAL ? `file 'seg_${w}.${segExt}'` : null))
  .filter(Boolean)
  .join('\n');
fs.writeFileSync(listFile, segLines);

try {
  execFileSync(
    ffmpegBin,
    ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', 'segs.txt', '-c', 'copy', `merged.${segExt}`],
    { cwd: segDir, stdio: ['ignore', 'inherit', 'inherit'] }
  );
} catch {
  fail('ffmpeg concat failed');
}

fs.renameSync(path.join(segDir, `merged.${segExt}`), finalOut);
cleanup();
closeServer();
console.log(JSON.stringify({
  status: 'ok',
  output: finalOut,
  alpha,
  width: W,
  height: H,
  fps,
  frames: TOTAL,
  duration: Number((TOTAL / fps).toFixed(3)),
  elapsed_sec: Number(((Date.now() - t0) / 1000).toFixed(2)),
}));
