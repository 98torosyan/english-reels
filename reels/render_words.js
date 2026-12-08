// Word set reel: 12 painted pictures in a grid; one by one each picture comes forward as a big card with the word,
// its British pronunciation and the Armenian, while the voice says the word twice. At the end the whole grid
// with every word, to pause and repeat.
// Usage: node reels/render_words.js <set-id>        (STILLS=2,7.4,30 saves a few moments as pictures instead)
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { chromium } = require('playwright-core');
const utils = require('./render_utils');

const DATA = JSON.parse(fs.readFileSync(path.join(utils.ROOT, 'reels/data/words.json'), 'utf8'));
const FPS = 30;
const r3 = (x) => Number(x.toFixed(3));
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const curly = (s) => s.replace(/(^|[\s(])'/g, '$1‘').replace(/'/g, '’');

function seconds(file) {
  const r = spawnSync(utils.FFprobe || 'ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file], { encoding: 'utf8' });
  return Number(r.stdout.trim());
}

// Every moment of the reel, in seconds.
function timeline(set) {
  const dir = path.join(utils.ROOT, 'assets/words', set.id);
  const clip = (name) => { const file = path.join(dir, `${name}.mp3`); if (!fs.existsSync(file)) throw new Error(`${set.id}: no voice ${name}.mp3`); return { file, len: seconds(file) }; };
  const plays = [];
  const intro = clip('intro');
  plays.push({ ...intro, at: 0.15 });   // the voice starts at once: the first second decides if a viewer stays
  const INTRO = Math.max(2.6, 0.15 + intro.len + 0.35);
  const cards = [];
  let t = INTRO;
  set.words.forEach((_, k) => {
    const c = clip(String(k + 1).padStart(2, '0'));
    const sayAt = t + 0.7; const again = sayAt + c.len + 0.75;   // a calm pause to repeat the word
    plays.push({ ...c, at: sayAt }, { ...c, at: again });
    const len = Math.max(3.4, again + c.len + 0.75 - t);
    cards.push({ at: r3(t), len: r3(len), again: r3(again - t) }); t += len - (k < set.words.length - 1 ? 0.25 : 0);   // the next picture starts while this one goes back
  });
  const outro = clip('outro');
  plays.push({ ...outro, at: t + 0.4 });
  const OUTRO = Math.max(3.2, 0.4 + outro.len + 0.7);   // a short ending, so the reel loops back to the title and grid
  return { intro: r3(INTRO), cards, outroAt: r3(t), total: r3(t + OUTRO), plays };
}

function voiceTrack(T, out) {
  const args = ['-y', '-hide_banner', '-loglevel', 'error'];
  T.plays.forEach((p) => args.push('-i', p.file));
  const chains = T.plays.map((p, i) => { const ms = Math.round(p.at * 1000); return `[${i}:a]aresample=48000,adelay=${ms}|${ms}[v${i}]`; });
  args.push('-filter_complex', `${chains.join(';')};${T.plays.map((_, i) => `[v${i}]`).join('')}amix=inputs=${T.plays.length}:normalize=0,apad=whole_dur=${T.total}[a]`,
    '-map', '[a]', '-ac', '2', '-c:a', 'pcm_s16le', out);
  const r = spawnSync(utils.FFmpeg, args, { encoding: 'utf8' });
  if (r.status !== 0) throw new Error(`Voice track failed: ${r.stderr}`);
}

function page(baseUrl, set, T) {
  const f = `${baseUrl}/node_modules/@fontsource-variable`;
  const pics = set.words.map((_, k) => `${baseUrl}/assets/words/${set.id}/${String(k + 1).padStart(2, '0')}.jpg`);
  const tiles = set.words.map((w, k) => `<div class="tile" id="t${k}"><div class="ph"><img src="${pics[k]}"></div><div class="lab">${esc(w[0])}</div></div>`).join('');
  return `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:L;src:url(${f}/literata/files/literata-latin-wght-normal.woff2)}
@font-face{font-family:L;font-style:italic;src:url(${f}/literata/files/literata-latin-wght-italic.woff2)}
@font-face{font-family:I;src:url(${f}/inter/files/inter-latin-wght-normal.woff2)}
@font-face{font-family:I;src:url(${f}/inter/files/inter-latin-ext-wght-normal.woff2);unicode-range:U+0100-02AF,U+1D00-1DBF}
@font-face{font-family:A;src:url(${f}/noto-sans-armenian/files/noto-sans-armenian-armenian-wght-normal.woff2)}
*{margin:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden}
body{background:radial-gradient(ellipse 90% 70% at 50% 45%,#FBF6EC 0%,#F3EADB 70%,#EADFCB 100%);font-family:I;color:#17183A;position:relative}
.head{position:absolute;left:0;right:0;top:222px;text-align:center;z-index:2}
.head h1{font:600 80px/1.05 L;letter-spacing:.5px}
.head h1 i{font-style:italic;color:#6A49E2}
.head .hy{margin-top:14px;font:500 40px A;color:#5A3B8C}
.orn{display:flex;align-items:center;justify-content:center;gap:14px;margin:22px auto 0;width:300px}.orn i{flex:1;height:2px;background:linear-gradient(90deg,transparent,#E9C46A,transparent)}.orn b{width:12px;height:12px;background:#E9C46A;transform:rotate(45deg)}
.grid{position:absolute;left:78px;top:424px;width:924px}
.tile{position:absolute;width:250px;height:250px;transform-origin:50% 50%}
.ph{width:250px;height:250px;border-radius:30px;background:#FFFDF8;box-shadow:0 10px 26px rgba(23,24,58,.12),0 2px 6px rgba(23,24,58,.06);overflow:hidden;display:flex;align-items:center;justify-content:center}
.ph img{width:100%;height:100%;object-fit:cover}
.lab{position:absolute;left:10px;right:10px;bottom:10px;padding:5px 4px 7px;border-radius:18px;background:rgba(255,253,248,.93);box-shadow:0 4px 12px rgba(23,24,58,.12);text-align:center;font:600 42px/1.1 L;color:#17183A;white-space:nowrap;opacity:0}
.dim{position:absolute;inset:0;z-index:1;background:rgba(246,239,227,.9);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);opacity:0}
.card{position:absolute;z-index:3;left:120px;top:250px;width:840px;border-radius:52px;background:#FFFDF8;box-shadow:0 40px 90px rgba(23,24,58,.22),0 8px 22px rgba(23,24,58,.1);overflow:hidden;opacity:0;transform-origin:50% 390px;will-change:transform}
.card .big{width:840px;height:780px;display:block;object-fit:cover}
.card .tx{padding:26px 40px 40px;text-align:center}
.card .w{font:600 128px/1.0 L;color:#17183A;transform-origin:50% 60%}
.card .ipa{margin-top:18px;font:500 50px I;color:#6A49E2;letter-spacing:.5px}
.card .hy{margin-top:16px;font:500 56px A;color:#5A3B8C}
.hook{position:absolute;left:40px;right:40px;top:322px;text-align:center;font:600 50px/1.15 L;white-space:nowrap;color:#17183A;z-index:2}.hook i{font-style:italic;color:#6A49E2}
.end{position:absolute;left:0;right:0;top:222px;text-align:center;opacity:0}
.end .en{font:600 80px/1.05 L}.end .en i{font-style:italic;color:#6A49E2}
.end .hy{margin-top:14px;font:500 40px A;color:#5A3B8C}
</style></head><body>
<div class="head" id="head"><h1>${esc(set.title).replace(/(\S+)$/, '<i>$1</i>')}</h1><div class="hy">${esc(set.title_hy)}</div><div class="orn"><i></i><b></b><i></i></div></div>
<div class="grid" id="grid">${tiles}</div>
<div class="hook" id="hook">Can you name <i>them all</i> in English?</div>
<div class="dim" id="dim"></div>
${set.words.map((w,k)=>`<div class="card" id="card${k}"><img class="big" src="${pics[k]}"><div class="tx"><div class="w">${esc(curly(w[0]))}</div><div class="ipa">${esc(w[1])}</div><div class="hy">${esc(w[2])}</div></div></div>`).join('')}
<div class="end" id="end"><div class="en">Say them <i>again!</i></div><div class="hy">Պահի՛ր ու կրկնի՛ր</div></div>
<script>
const T=${JSON.stringify({ intro: T.intro, cards: T.cards, outroAt: T.outroAt, total: T.total })};
const W=${JSON.stringify(set.words.map((w) => [curly(w[0]), w[1], w[2]]))};
const P=${JSON.stringify(pics)};
const cl=(x)=>Math.max(0,Math.min(1,x)); const ease=(x)=>{x=cl(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;}; const back=(x)=>{x=cl(x);const c=1.5;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2);};
const tiles=[...document.querySelectorAll('.tile')];
const pos=(k)=>({x:37+(k%3)*300,y:Math.floor(k/3)*292});
// at the end every picture shows its word on a soft label
// measured, not guessed: long words ("vacuum cleaner") must stay inside their label; run again once the fonts are in
window.fitLabels=()=>tiles.forEach((el)=>{const l=el.querySelector('.lab');let f=42;l.style.fontSize=f+'px';while(l.scrollWidth>l.clientWidth&&f>22){f-=1;l.style.fontSize=f+'px';}});
window.fitLabels();
const cardsEl=T.cards.map((_,i)=>document.getElementById('card'+i));
window.seek=(t)=>{
  const vs=T.cards.map((c,i)=>{const u=t-c.at; if(u<0||u>=c.len) return 0; return back(u/0.6)*(1-ease((u-(c.len-0.5))/0.5));});
  const vmax=Math.max(0,...vs.map(v=>Math.min(1,v)));
  // the grid stays softly dimmed through the whole lesson, so there is no flash of the full grid between words
  const L=T.cards[T.cards.length-1]; const hold=(t>=T.cards[0].at+0.45&&t<L.at+L.len-0.4)?1:0; const dimv=Math.max(Math.min(1,vmax),hold);
  const head=document.getElementById('head'); head.style.opacity=(1-ease((t-T.outroAt)/0.5))*(1-cl(dimv*1.5));
  const open=ease((t-T.outroAt)/0.7);
  tiles.forEach((el,k)=>{const p=pos(k); const ap=k*0.05; const s=back((t-ap)/0.45);
    el.style.left=p.x+'px'; el.style.top=p.y+'px'; el.style.opacity=cl((t-ap)/0.2)*(1-cl(vs[k]*4));
    el.style.transform='scale('+(0.6+0.4*s)+')'; el.querySelector('.lab').style.opacity=open; });
  document.getElementById('dim').style.opacity=dimv;
  const hk=document.getElementById('hook'); const hin=back(t/0.5); hk.style.opacity=cl(t/0.2)*(1-ease((t-T.cards[0].at+0.2)/0.3)); hk.style.transform='scale('+(0.8+0.2*hin)+')'; const hyl=document.querySelector('#head .hy'); if(hyl) hyl.style.opacity=1-cl(parseFloat(hk.style.opacity)*1.5);   // the first-second hook, gone when the first word comes
  T.cards.forEach((c,i)=>{ const card=cardsEl[i]; const v=vs[i]; const u=t-c.at;
    if(v<=0){card.style.opacity=0; return;}
    const p=pos(i); const gx=78+p.x+125, gy=424+p.y+125; const cx=540, cy=250+390;
    const x=gx+(cx-gx)*v, y=gy+(cy-gy)*v; const s0=250/840; const s=s0+(1-s0)*v;
    card.style.opacity=u<c.len-0.5?cl(v*4):cl(v*2.5); card.style.zIndex=u<c.len-0.5?4:3;   // the arriving picture is in front
    card.style.transform='translate('+(x-cx)+'px,'+(y-cy)+'px) scale('+s+')';
    const r=ease((u-0.3)/0.4)*(1-ease((u-(c.len-0.68))/0.18)); card.style.clipPath='inset(0 0 '+((1-r)*(card.offsetHeight-780))+'px 0 round 52px)';
    card.querySelector('.tx').style.opacity=r;
    card.querySelector('.w').style.transform='scale('+(1+0.06*Math.sin(Math.PI*cl((u-c.again)/0.45)))+')'; });
  const end=document.getElementById('end'); end.style.opacity=ease((t-T.outroAt-0.4)/0.5); end.style.transform='translateY('+(1-ease((t-T.outroAt-0.4)/0.5))*24+'px)';
};
window.seek(0);
</script></body></html>`;
}

async function main() {
  const id = process.argv[2];
  const set = DATA.sets.find((s) => s.id === id);
  if (!set) throw new Error(`Unknown word set: ${id}`);
  const T = timeline(set);
  const { server, baseUrl } = await utils.startStaticServer();
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH, args: ['--allow-file-access-from-files'] });
  try {
    const name = `words-${set.id}`;
    const work = path.join(utils.ROOT, '.render-work'); utils.ensureDirectory(work); utils.ensureDirectory(utils.OUTPUT);
    const htmlPath = path.join(work, `${name}.html`);
    fs.writeFileSync(htmlPath, page(baseUrl, set, T), 'utf8');
    const pg = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: utils.DPR });
    const errors = await utils.preparePage(pg, `${baseUrl}${utils.renderHtmlPath(htmlPath)}`, 1080, 1920);
    await pg.evaluate(() => Promise.all([document.fonts.load('600 80px L', 'Ab'), document.fonts.load('italic 80px L', 'Ab'), document.fonts.load('40px A', 'Հայ'),
      document.fonts.load('500 50px I', 'Abæʌ')]).then(() => document.fonts.ready).then(() => window.fitLabels()));
    await pg.evaluate(() => Promise.all([...document.images].map((i) => (i.complete ? 0 : new Promise((r) => { i.onload = r; i.onerror = r; })))));
    const check = await pg.evaluate(() => ({ armenian: document.fonts.check('40px A', 'Հայ'), broken: [...document.images].filter((i) => i.src && !i.naturalWidth).length }));
    console.log(`${name}: ${JSON.stringify(check)} total ${T.total}s`);
    if (!check.armenian || check.broken) throw new Error(`${name}: fonts or pictures missing`);
    if (process.env.STILLS) {
      for (const at of process.env.STILLS.split(',').map(Number)) {
        await pg.evaluate((x) => window.seek(x), at);
        await pg.screenshot({ path: path.join(utils.OUTPUT, `${name}-at-${at}.jpg`), type: 'jpeg', quality: 88 });
      }
      return;
    }
    const frames = path.join(utils.OUTPUT, `.frames-${name}`);
    const videoPath = path.join(utils.OUTPUT, `${name}.mp4`);
    await utils.renderFrames(pg, T.total, frames, path.join(utils.OUTPUT, `${name}.png`), T.cards[0].at + 1.2, FPS);
    const real = errors.filter((e) => !/404/.test(e));   // the browser asks for a favicon; pictures are checked above
    if (real.length) throw new Error(`Template errors: ${real.join(' | ')}`);
    const voice = path.join(work, `${name}.wav`);
    voiceTrack(T, voice);
    // short words with pauses: a steadier, slightly louder bed and gentle ducking, so the music does not pump on every word
    process.env.MUSIC_GAIN = process.env.MUSIC_GAIN || '0.4'; process.env.DUCK = process.env.DUCK || 'soft';
    if (set.music && !process.env.MUSIC_TRACK) process.env.MUSIC_TRACK = path.join(utils.ROOT, 'music', set.music);
    utils.encodeVideo(frames, voice, 0, T.total, videoPath, FPS, T.cards.map((c) => ({ file: 'sfx-pop.wav', at: c.at + 0.08, gain: 0.18 })));
    const info = utils.verifyVideo(videoPath);
    fs.rmSync(frames, { recursive: true, force: true });
    console.log(`Rendered ${videoPath}: ${JSON.stringify(info)}`);
  } finally { await browser.close(); server.close(); }
}

if (require.main === module) main().catch((e) => { console.error(e); process.exit(1); });
module.exports = { timeline };
