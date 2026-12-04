// Short word reels for everyone learning English (about 8–10 s, made to loop):
//   say  — "Say it right": one picture, the common wrong way crossed out, then the right word, its pronunciation and a
//          one-line rule ("The K is silent."), said twice by the voice.
//   pair — "This or that?": two pictures side by side (hat / cap); each lights up in turn with one clear sentence.
//   pairs — the "This or that?" series (reels/data/pairs/*.json): an intro, then several pairs one after another, the two
//          pictures stacked; the question is said, then each picture lights up with its sentence.
// Usage: node reels/render_say.js <spec.json> <out-name>
//   say:  {mode:"say", word, ipa, hy, wrong, rule, picture, voice:{q, word, rule}}
//   pair: {mode:"pair", title, items:[{word, ipa, hy, line, picture, voice}, …2], voice:{q}}
//   pairs: {mode:"pairs", dir:"assets/pairs/<id>", pairs:[{q?, a:{word, line, line_html?}, b:{…}}, …]}
//          Files left out of the spec come from dir: pictures NN.jpg (01, 02 for the first pair, …), voices
//          voice/intro.mp3, voice/qN.mp3, voice/aN.mp3, voice/bN.mp3 (made by voices/make_voice.py from the same spec).
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { chromium } = require('playwright-core');
const utils = require('./render_utils');

const FPS = 30;
const r3 = (x) => Number(x.toFixed(3));
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const abs = (f) => path.resolve(utils.ROOT, f);
const rel = (f) => path.relative(utils.ROOT, abs(f)).split(path.sep).join('/');
function seconds(file) {
  const r = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', abs(file)], { encoding: 'utf8' });
  const s = Number((r.stdout || '').trim());
  if (!(s > 0)) throw new Error(`Cannot read the length of ${file}: ${r.stderr || r.error || 'no duration'}`);
  return s;
}

// The pairs series: fill the picture and voice paths the spec leaves out from its folder, then make sure every file is there,
// so a missing picture or voice stops the render with a clear message instead of making a broken video.
function complete(spec) {
  if (spec.mode !== 'pairs') return spec;
  if (!Array.isArray(spec.pairs) || !spec.pairs.length) throw new Error('pairs spec has no pairs');
  const d = spec.dir; const need = [];
  const get = (v, f) => { if (!v && !d) throw new Error(`pairs spec: no file and no "dir" for ${f}`); const x = v || `${d}/${f}`; need.push(x); return x; };
  spec.voice = { ...(spec.voice || {}) }; spec.voice.intro = get(spec.voice.intro, 'voice/intro.mp3');
  spec.pairs.forEach((pr, k) => {
    const n = k + 1;
    pr.voice = { ...(pr.voice || {}) }; pr.voice.q = get(pr.voice.q, `voice/q${n}.mp3`);
    ['a', 'b'].forEach((sd, j) => {
      const it = pr[sd];
      if (!it || !it.word || !(it.line || it.line_html)) throw new Error(`pairs spec: pair ${n} side ${sd} needs word and line`);
      it.picture = get(it.picture, `${String(2 * k + j + 1).padStart(2, '0')}.jpg`);
      it.voice = get(it.voice, `voice/${sd}${n}.mp3`);
    });
  });
  const gone = need.filter((f) => !fs.existsSync(abs(f)));
  if (gone.length) throw new Error(`pairs spec: missing files: ${gone.join(', ')}`);
  return spec;
}

// Speech clips come with silence at both ends; trim it so the reel keeps a brisk, even rhythm.
function trimmed(file) {
  const work = path.join(utils.ROOT, '.render-work', 'trim'); fs.mkdirSync(work, { recursive: true });
  // keyed by the whole path and the file's size and time: q1.mp3 of two different sets must never share a trimmed copy
  const st = fs.statSync(abs(file));
  const key = require('node:crypto').createHash('sha1').update(`${abs(file)}|${st.size}|${st.mtimeMs}`).digest('hex').slice(0, 12);
  const out = path.join(work, `${path.basename(file).replace(/\.\w+$/, '')}-${key}.wav`);
  if (!fs.existsSync(out)) {
    const f = 'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse';
    const r = spawnSync(utils.FFmpeg, ['-y', '-hide_banner', '-loglevel', 'error', '-i', abs(file), '-af', f, '-ar', '48000', out], { encoding: 'utf8' });
    if (r.status !== 0) throw new Error(`Trim failed: ${r.stderr}`);
  }
  return out;
}

function timeline(spec) {
  const plays = []; const m = {};
  const play = (file, at) => { const f = trimmed(file); plays.push({ file: f, at }); return at + seconds(f); };
  if (spec.mode === 'say') {
    let t = play(spec.voice.q, 0.25);
    m.wrong = r3(t + 0.15); m.right = r3(m.wrong + 1.1);
    t = play(spec.voice.word, m.right + 0.15);
    m.rule = r3(t + 0.45); t = play(spec.voice.rule, m.rule + 0.1);
    m.again = r3(t + 0.5); t = play(spec.voice.word, m.again);
    m.total = r3(t + 1.3);
  } else if (spec.mode === 'pairs') {
    let t = play(spec.voice.intro, 0.15); m.pairs = [];   // the first pair is already on screen while the intro is said
    spec.pairs.forEach((pr, k) => {
      const p = { at: r3(k ? t + 0.1 : 0.45) };
      t = play(pr.voice.q, Math.max(t + 0.2, p.at + 0.3));
      p.a = r3(t + 0.2); t = play(pr.a.voice, p.a + 0.1);
      p.b = r3(t + 0.3); t = play(pr.b.voice, p.b + 0.1);
      p.end = r3(t + 0.75); t = p.end; m.pairs.push(p);
    });
    m.total = r3(t + 0.2);
  } else {
    let t = play(spec.voice.q, 0.25);
    m.a = r3(t + 0.35); t = play(spec.items[0].voice, m.a + 0.25);
    m.b = r3(t + 0.6); t = play(spec.items[1].voice, m.b + 0.25);
    m.both = r3(t + 0.5); m.total = r3(m.both + 2.2);
  }
  return { m, plays };
}

function voiceTrack(T, out) {
  const args = ['-y', '-hide_banner', '-loglevel', 'error'];
  T.plays.forEach((p) => args.push('-i', p.file));
  const chains = T.plays.map((p, i) => { const ms = Math.round(p.at * 1000); return `[${i}:a]aresample=48000,adelay=${ms}|${ms}[v${i}]`; });
  args.push('-filter_complex', `${chains.join(';')};${T.plays.map((_, i) => `[v${i}]`).join('')}amix=inputs=${T.plays.length}:normalize=0,apad=whole_dur=${T.m.total}[a]`,
    '-map', '[a]', '-ac', '2', '-c:a', 'pcm_s16le', out);
  const r = spawnSync(utils.FFmpeg, args, { encoding: 'utf8' });
  if (r.status !== 0) throw new Error(`Voice track failed: ${r.stderr}`);
}

function css(f) {
  return `@font-face{font-family:L;src:url(${f}/literata/files/literata-latin-wght-normal.woff2)}
@font-face{font-family:L;font-style:italic;src:url(${f}/literata/files/literata-latin-wght-italic.woff2)}
@font-face{font-family:I;src:url(${f}/inter/files/inter-latin-wght-normal.woff2)}
@font-face{font-family:I;src:url(${f}/inter/files/inter-latin-ext-wght-normal.woff2);unicode-range:U+0100-02AF,U+1D00-1DBF}
@font-face{font-family:A;src:url(${f}/noto-sans-armenian/files/noto-sans-armenian-armenian-wght-normal.woff2)}
*{margin:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden}
body{background:radial-gradient(ellipse 90% 70% at 50% 45%,#FBF6EC 0%,#F3EADB 70%,#EADFCB 100%);font-family:I;color:#17183A;position:relative}
.head{position:absolute;left:0;right:0;top:230px;text-align:center}
.head h1{font:600 84px/1.05 L}.head h1 i{font-style:italic;color:#6A49E2}
.orn{display:flex;align-items:center;justify-content:center;gap:14px;margin:22px auto 0;width:300px}.orn i{flex:1;height:2px;background:linear-gradient(90deg,transparent,#E9C46A,transparent)}.orn b{width:12px;height:12px;background:#E9C46A;transform:rotate(45deg)}
.mark{display:inline-flex;align-items:center;justify-content:center;width:74px;height:74px;border-radius:50%;color:#fff;font:700 46px I;vertical-align:middle}
.no{background:#D64545}.yes{background:#2E9E6A}`;
}

function pageSay(baseUrl, spec, T) {
  const f = `${baseUrl}/node_modules/@fontsource-variable`;
  return `<!doctype html><html><head><meta charset="utf-8"><style>${css(f)}
.card{position:absolute;left:150px;top:420px;width:780px;height:780px;border-radius:52px;overflow:hidden;background:#FFFDF8;box-shadow:0 40px 90px rgba(23,24,58,.2),0 8px 22px rgba(23,24,58,.08)}
.card img{width:100%;height:100%;object-fit:cover}
.wrong{position:absolute;left:0;right:0;top:1250px;text-align:center;font:500 92px/1 L;color:#9A8F86}
.wrong span{position:relative;display:inline-block}
.wrong span:after{content:'';position:absolute;left:-12px;right:-12px;top:52%;height:8px;border-radius:8px;background:#D64545;transform-origin:0 50%;transform:scaleX(var(--s,0))}
.wrong .mark{margin-left:26px}
.right{position:absolute;left:0;right:0;top:1250px;text-align:center}
.right .w{font:600 150px/1 L;color:#17183A;display:inline-block}
.right .mark{margin-left:24px;transform:translateY(-22px)}
.right .ipa{margin-top:24px;font:500 58px I;color:#6A49E2}
.rule{position:absolute;left:90px;right:90px;top:1580px;text-align:center;font:500 62px/1.25 L;color:#17183A}
.rule b{color:#D64545;font-weight:700}
.hy{position:absolute;left:0;right:0;top:1700px;text-align:center;font:500 46px A;color:#5A3B8C}
</style></head><body>
<div class="head" id="head"><h1>Say it <i>right</i></h1><div class="orn"><i></i><b></b><i></i></div></div>
<div class="card" id="card"><img src="${baseUrl}/${rel(spec.picture)}"></div>
<div class="wrong" id="wrong"><span id="ws">${esc(spec.wrong)}</span><span class="mark no">✕</span></div>
<div class="right" id="right"><div><span class="w" id="w">${esc(spec.word)}</span><span class="mark yes">✓</span></div><div class="ipa">${esc(spec.ipa)}</div></div>
<div class="rule" id="rule">${spec.rule_html || esc(spec.rule)}</div>
<div class="hy" id="hy">${esc(spec.hy)}</div>
<script>
const M=${JSON.stringify(T.m)};
const cl=(x)=>Math.max(0,Math.min(1,x)); const ease=(x)=>{x=cl(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;}; const back=(x)=>{x=cl(x);const c=1.5;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2);};
const $=(id)=>document.getElementById(id);
window.seek=(t)=>{
  const out=1-ease((t-(M.total-0.45))/0.45);   // a soft fade at the end, so the loop starts calmly
  $('head').style.opacity=ease(t/0.4)*out;
  const c=back(t/0.6); $('card').style.transform='scale('+(0.7+0.3*c)+')'; $('card').style.opacity=cl(t/0.25)*out;
  const wIn=ease((t-M.wrong)/0.35), wOut=ease((t-M.right+0.25)/0.3);
  $('wrong').style.opacity=wIn*(1-wOut); $('wrong').style.transform='translateY('+(1-wIn)*30+'px)';
  $('ws').style.setProperty('--s',ease((t-M.wrong-0.35)/0.35));
  const r=back((t-M.right)/0.55); $('right').style.opacity=cl((t-M.right)/0.2)*out; $('right').style.transform='scale('+(0.75+0.25*r)+')';
  $('w').style.transform='scale('+(1+0.07*Math.sin(Math.PI*cl((t-M.again)/0.5)))+')';
  const ru=ease((t-M.rule)/0.45); $('rule').style.opacity=ru*out; $('rule').style.transform='translateY('+(1-ru)*26+'px)';
  $('hy').style.opacity=ease((t-M.again)/0.5)*out;
};
window.seek(0);
</script></body></html>`;
}

function pagePair(baseUrl, spec, T) {
  const f = `${baseUrl}/node_modules/@fontsource-variable`;
  const [a, b] = spec.items;
  const card = (it, k) => `<div class="pc" id="c${k}" style="left:${k ? 556 : 64}px"><div class="ph"><img src="${baseUrl}/${rel(it.picture)}"></div>
<div class="w">${esc(it.word)}</div><div class="ipa">${esc(it.ipa)}</div><div class="hy">${esc(it.hy)}</div></div>`;
  return `<!doctype html><html><head><meta charset="utf-8"><style>${css(f)}
.pc{position:absolute;top:470px;width:460px;border-radius:44px;background:#FFFDF8;box-shadow:0 30px 70px rgba(23,24,58,.18),0 6px 18px rgba(23,24,58,.08);padding:0 0 30px;text-align:center;transform-origin:50% 40%}
.pc .ph{width:460px;height:460px;border-radius:44px 44px 0 0;overflow:hidden}.pc img{width:100%;height:100%;object-fit:cover}
.pc .w{margin-top:20px;font:600 96px/1 L}.pc .ipa{margin-top:12px;font:500 44px I;color:#6A49E2}.pc .hy{margin-top:10px;font:500 40px A;color:#5A3B8C}
.vs{position:absolute;left:490px;top:780px;width:100px;height:100px;border-radius:50%;background:#E9C46A;color:#17183A;font:italic 600 44px/100px L;text-align:center;box-shadow:0 10px 24px rgba(23,24,58,.18)}
.line{position:absolute;left:80px;right:80px;top:1380px;text-align:center;font:500 64px/1.28 L;color:#17183A}
.line i{font-style:italic;color:#6A49E2}
</style></head><body>
<div class="head" id="head"><h1>${esc(spec.title).replace(/(\S+)\?$/, '<i>$1</i>?')}</h1><div class="orn"><i></i><b></b><i></i></div></div>
${card(a, 0)}${card(b, 1)}<div class="vs" id="vs">or</div>
<div class="line" id="l0">${a.line_html || esc(a.line)}</div><div class="line" id="l1">${b.line_html || esc(b.line)}</div>
<script>
const M=${JSON.stringify(T.m)};
const cl=(x)=>Math.max(0,Math.min(1,x)); const ease=(x)=>{x=cl(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;}; const back=(x)=>{x=cl(x);const c=1.5;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2);};
const $=(id)=>document.getElementById(id);
window.seek=(t)=>{
  const out=1-ease((t-(M.total-0.45))/0.45);
  $('head').style.opacity=ease(t/0.4)*out;
  const both=ease((t-M.both)/0.5);
  [0,1].forEach((k)=>{ const at=k?M.b:M.a, nxt=k?M.both:M.b; const s=back((t-0.1-k*0.12)/0.6);
    const on=ease((t-at)/0.4)*(1-ease((t-nxt)/0.4)); const dim=(t>=M.a&&t<M.both)?(1-on):0;
    $('c'+k).style.opacity=cl((t-k*0.12)/0.25)*out*(1-0.55*dim*(1-both));
    $('c'+k).style.transform='scale('+((0.7+0.3*s)*(1+0.05*on))+')';
    $('l'+k).style.opacity=on*out; $('l'+k).style.transform='translateY('+(1-ease((t-at)/0.4))*26+'px)'; });
  const v=back((t-0.5)/0.5); $('vs').style.opacity=cl((t-0.5)/0.2)*out; $('vs').style.transform='scale('+v+')';
};
window.seek(0);
</script></body></html>`;
}


function pagePairs(baseUrl, spec, T) {
  const f = `${baseUrl}/node_modules/@fontsource-variable`;
  const card = (it, k, side) => `<div class="pc ${side}" id="c${k}${side}"><div class="ph"><img src="${baseUrl}/${rel(it.picture)}"></div><div class="w">${esc(it.word)}</div></div>`;
  return `<!doctype html><html><head><meta charset="utf-8"><style>${css(f)}
.pc{position:absolute;left:110px;width:860px;border-radius:48px;background:#FFFDF8;box-shadow:0 30px 70px rgba(23,24,58,.16),0 6px 18px rgba(23,24,58,.07);overflow:hidden;transform-origin:50% 50%}
.pc.a{top:430px}.pc.b{top:1000px}
.pc .ph{width:860px;height:440px;background:#FBF6EC}.pc img{width:100%;height:100%;object-fit:contain}
.pc .w{position:absolute;right:34px;bottom:26px;padding:6px 26px 12px;border-radius:26px;background:rgba(255,253,248,.95);box-shadow:0 6px 16px rgba(23,24,58,.12);font:600 84px/1 L;color:#17183A}
.vs{position:absolute;left:490px;top:905px;width:100px;height:100px;border-radius:50%;background:#E9C46A;color:#17183A;font:italic 600 44px/100px L;text-align:center;box-shadow:0 10px 24px rgba(23,24,58,.18);z-index:5}
.line{position:absolute;left:70px;right:70px;top:1500px;text-align:center;font:500 66px/1.25 L;color:#17183A}
.line i{font-style:italic;color:#6A49E2}
</style></head><body>
<div class="head" id="head"><h1>This or <i>that</i>?</h1><div class="orn"><i></i><b></b><i></i></div></div>
${spec.pairs.map((pr, k) => card(pr.a, k, 'a') + card(pr.b, k, 'b') + `<div class="line" id="la${k}">${pr.a.line_html || esc(pr.a.line)}</div><div class="line" id="lb${k}">${pr.b.line_html || esc(pr.b.line)}</div>`).join('')}
<div class="vs" id="vs">or</div>
<script>
const M=${JSON.stringify(T.m)};
const cl=(x)=>Math.max(0,Math.min(1,x)); const ease=(x)=>{x=cl(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;}; const back=(x)=>{x=cl(x);const c=1.5;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2);};
const $=(id)=>document.getElementById(id);
window.seek=(t)=>{
  const out=1-ease((t-(M.total-0.35))/0.35);
  $('head').style.opacity=ease(t/0.4)*out;
  M.pairs.forEach((p,k)=>{
    const inn=ease((t-p.at)/0.45), gone=ease((t-(p.end-0.35))/0.35); const vis=inn*(1-gone);
    ['a','b'].forEach((sd,j)=>{ const el=$('c'+k+sd); const s=back((t-p.at-j*0.08)/0.55);
      const lit=sd==='a'?ease((t-p.a)/0.3)*(1-ease((t-p.b)/0.3)):ease((t-p.b)/0.3);
      const dim=(t>=p.a)?(1-lit):0;
      el.style.opacity=vis*cl((t-p.at-j*0.08)/0.2)*(1-0.5*dim);
      el.style.transform='translateX('+((1-inn)*(j?160:-160)+gone*(j?-140:140))+'px) scale('+((0.85+0.15*s)*(1+0.04*lit))+')';
      const ll=sd==='a'?ease((t-p.a)/0.3)*(1-ease((t-(p.b-0.25))/0.2)):ease((t-p.b-0.05)/0.3); const l=$('l'+sd+k); l.style.opacity=ll*vis; l.style.transform='translateY('+(1-ease((t-(sd==='a'?p.a:p.b))/0.35))*22+'px)'; });
  });
  const f=M.pairs[0]; const v=back((t-f.at-0.2)/0.5); $('vs').style.opacity=cl((t-f.at-0.2)/0.2)*out; $('vs').style.transform='scale('+v+')';
};
window.seek(0);
</script></body></html>`;
}

async function main() {
  const spec = complete(JSON.parse(fs.readFileSync(process.argv[2], 'utf8')));
  const name = process.argv[3] || 'say';
  const T = timeline(spec);
  const { server, baseUrl } = await utils.startStaticServer();
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH, args: ['--allow-file-access-from-files'] });
  try {
    const work = path.join(utils.ROOT, '.render-work'); utils.ensureDirectory(work); utils.ensureDirectory(utils.OUTPUT);
    const htmlPath = path.join(work, `${name}.html`);
    fs.writeFileSync(htmlPath, spec.mode === 'say' ? pageSay(baseUrl, spec, T) : spec.mode === 'pairs' ? pagePairs(baseUrl, spec, T) : pagePair(baseUrl, spec, T));
    const pg = await browser.newPage({ deviceScaleFactor: Number(process.env.RENDER_SCALE || 26 / 15) });
    await utils.preparePage(pg, `${baseUrl}/${path.relative(utils.ROOT, htmlPath).split(path.sep).join('/')}`, 1080, 1920);
    await pg.evaluate(() => Promise.all([document.fonts.load('600 80px L', 'Ab'), document.fonts.load('italic 600 80px L', 'Ab'), document.fonts.load('500 50px I', 'Abæʌ')]).then(() => document.fonts.ready));
    await pg.evaluate(() => Promise.all([...document.images].map((i) => (i.complete ? 0 : new Promise((r) => { i.onload = r; i.onerror = r; })))));
    const broken = await pg.evaluate(() => [...document.images].filter((i) => !i.naturalWidth).map((i) => i.src)
      .concat(document.fonts.check('600 80px L', 'Ab') && document.fonts.check('500 50px I', 'Ab') ? [] : ['fonts']));
    if (broken.length) throw new Error(`${name}: pictures or fonts missing: ${broken.join(', ')}`);
    const frames = path.join(utils.OUTPUT, `${name}-frames`); fs.rmSync(frames, { recursive: true, force: true });
    await utils.renderFrames(pg, T.m.total, frames, path.join(utils.OUTPUT, `${name}.png`), spec.mode === 'say' ? T.m.rule + 0.8 : spec.mode === 'pairs' ? T.m.pairs[0].b + 0.8 : T.m.both + 0.8, FPS);
    const voice = path.join(work, `${name}-voice.wav`); voiceTrack(T, voice);
    if (spec.music && !process.env.MUSIC_TRACK) process.env.MUSIC_TRACK = path.join(utils.ROOT, 'music', spec.music);
    const videoPath = path.join(utils.OUTPUT, `${name}.mp4`);
    utils.encodeVideo(frames, voice, 0, T.m.total, videoPath, FPS, [{ file: 'sfx-pop.wav', at: 0.1, gain: 0.16 }]);
    fs.rmSync(frames, { recursive: true, force: true });
    utils.verifyVideo(videoPath);   // size, audio, loudness, no black frames
    console.log(`Saved ${videoPath} (${T.m.total}s)`);
  } finally { await browser.close(); server.close(); }
}
main().catch((e) => { console.error(e); process.exit(1); });
