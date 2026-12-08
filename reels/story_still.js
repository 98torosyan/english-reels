// A still Instagram Story (photo story): the whole picture, sharp and uncropped, melting softly into the page on every
// side, a large title and a large hook that are fully visible from the first moment, and a "Read and listen" button.
// Saved as a 2160×3840 JPEG (Instagram shows it at 1080×1920). Text stays inside the Story safe area (top 250 px and
// bottom 300 px stay free for Instagram's own header and reply bar).
// Usage: node reels/story_still.js <spec.json> <out.jpg>   spec: {picture, title, hook, style?: cream|night|peach}
// or, for a word set: {title, words: [[word, picture], ...12], style}
const { chromium } = require('playwright-core'); const fs = require('fs'); const path = require('path');
const root = path.resolve(__dirname, '..');
const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')); const out = process.argv[3];
const fnt = (pkg, file) => 'data:font/woff2;base64,' + fs.readFileSync(`${root}/node_modules/@fontsource-variable/${pkg}/files/${file}`).toString('base64');
const img64 = (f) => 'data:image/jpeg;base64,' + fs.readFileSync(f).toString('base64');
const pic = spec.picture ? img64(spec.picture) : '';
const esc = (s) => String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/(^|[\s(])'/g, '$1‘').replace(/'/g, '’');
// Word sets: all 12 pictures in a 3×4 grid, each with its English word under it.
const grid = (spec.words || []).map(([w, f]) => `<figure><img src="${img64(f)}"><figcaption>${esc(w)}</figcaption></figure>`).join('');
const play = (c) => `<svg width="30" height="34" viewBox="0 0 26 30"><path d="M3 3.5v23a1.5 1.5 0 0 0 2.3 1.3l18.4-11.5a1.5 1.5 0 0 0 0-2.6L5.3 2.2A1.5 1.5 0 0 0 3 3.5z" fill="${c}"/></svg>`;

const styles = {
  // Cream page: daylight paper, navy Literata, violet button.
  cream: { bg: 'radial-gradient(900px 700px at 0% 100%,#A891F733,transparent 70%),radial-gradient(800px 600px at 100% 0%,#F2C86B33,transparent 70%),#FBF7F0',
    font: 'L', title: 'color:#17183A;font-style:italic;font-weight:650', hook: 'color:#2A2A40', rule: '#6A49E2', btn: 'background:#6A49E2;color:#fff', icon: '#fff' },
  // Night: deep navy, gold title, light hook, gold button.
  night: { bg: 'radial-gradient(1000px 900px at 50% 40%,#2A1E4D,transparent 75%),#17183A',
    font: 'L', title: 'font-style:italic;font-weight:650;background:linear-gradient(#FBE3A0,#F2C86B 55%,#E9A84A);-webkit-background-clip:text;color:transparent',
    hook: 'color:#F3EEFF', rule: '#F2C86B', btn: 'background:linear-gradient(#F7D581,#E9C46A);color:#17183A', icon: '#17183A' },
  // Warm peach: the picture-book page, soft Fraunces, terracotta button.
  peach: { bg: 'radial-gradient(1000px 800px at 20% 0%,#FFF4E4,transparent 70%),radial-gradient(900px 800px at 100% 100%,#F4C99A,transparent 70%),#F9E4CC',
    font: 'F', title: 'color:#7A2E12;font-style:italic;font-weight:700;font-variation-settings:"SOFT" 100,"WONK" 1', hook: 'color:#4A2A1A', rule: '#D9572B',
    btn: 'background:#D9572B;color:#FFF6E6', icon: '#FFF6E6' },
};
const s = styles[spec.style] || styles.peach;
// cover: a reel cover. The profile grid shows only the middle 1080×1440 of it, so picture and title sit inside that
// zone (240 px kept free top and bottom), the picture is as large as possible, and there is no button.
const cover = !!spec.cover;
// cover layouts (spec.cover): true = picture whole in the middle; 'top' = picture fills the top of the grid tile edge to edge,
// title under it; 'wide' = the whole picture edge to edge from the top of the tile; 'poster' = picture fills the tile, title over a soft band
const cv = typeof spec.cover === 'string' ? spec.cover : '';
const soft = cv === 'top' ? [0, 84, 0] : cv === 'wide' ? [0, 80, 0] : cv === 'poster' ? [0, 100, 0] : spec.cover ? [9, 80, 12] : spec.style === 'night' ? [24, 70, 18] : [24, 78, 13];   // a dark page needs a wider melt around a light picture
// two nested masks (one per direction) melt the picture on all four sides; a single composite mask is not reliable
const meltV = `linear-gradient(transparent 0,#000 ${soft[0]}%,#000 ${soft[1]}%,transparent 100%)`;
const meltH = `linear-gradient(90deg,transparent 0,#000 ${soft[2]}%,#000 ${100 - soft[2]}%,transparent 100%)`;
const html = `<!doctype html><html><head><style>
@font-face{font-family:L;src:url(${fnt('literata', 'literata-latin-wght-normal.woff2')})}
@font-face{font-family:L;font-style:italic;src:url(${fnt('literata', 'literata-latin-wght-italic.woff2')})}
@font-face{font-family:F;src:url(${fnt('fraunces', 'fraunces-latin-full-normal.woff2')})}
@font-face{font-family:F;font-style:italic;src:url(${fnt('fraunces', 'fraunces-latin-full-italic.woff2')})}
@font-face{font-family:I;src:url(${fnt('inter', 'inter-latin-wght-normal.woff2')})}
*{margin:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;background:${s.bg}}
.all{position:absolute;left:0;right:0;top:200px;bottom:290px;display:flex;flex-direction:column;align-items:center;justify-content:center}
.pic{position:relative;width:1180px;margin:0 -50px;flex:none;-webkit-mask-image:${meltH};mask-image:${meltH}}
.pic img{display:block;width:100%;max-height:1080px;object-fit:cover;-webkit-mask-image:${meltV};mask-image:${meltV}}
.txt{width:100%;padding:0 80px;display:flex;flex-direction:column;align-items:center;text-align:center;margin-top:-30px;flex:none}
h1{font-family:${s.font};${s.title};font-size:140px;line-height:1.02;letter-spacing:-1.5px;padding:0 4px .08em}
.rule{width:110px;height:6px;border-radius:6px;background:${s.rule};margin:34px 0 32px}
p{font-family:${s.font};${s.hook};font-size:62px;line-height:1.3;font-weight:450}
.btn{margin-top:54px;display:flex;align-items:center;gap:20px;padding:28px 56px 28px 46px;border-radius:999px;${s.btn};font:650 40px I;white-space:nowrap;box-shadow:0 18px 40px rgba(0,0,0,.18)}
.grid{display:grid;grid-template-columns:repeat(3,300px);gap:12px 22px;margin-top:28px}
figure{display:flex;flex-direction:column;align-items:center}
figure img{width:300px;height:212px;object-fit:cover;border-radius:28px;box-shadow:0 10px 26px rgba(122,46,18,.16)}
figcaption{margin-top:8px;font:600 44px/1.05 ${s.font};${s.hook}}
.cover{top:250px;bottom:250px}.cover .pic img{max-height:1040px}.cover h1{font-size:118px}.cover p{font-size:52px}
.cv-top{top:0;bottom:250px;justify-content:flex-start}.cv-top .pic,.cv-wide .pic{width:1080px;margin:0}.cv-top .pic img{height:1290px;max-height:none!important;object-fit:cover;object-position:50% 45%}.cv-top .txt{margin-top:-60px}.cv-top h1{font-size:124px}
.cv-wide{top:240px;bottom:250px;justify-content:flex-start}.cv-wide .pic img{max-height:1080px}.cv-wide .txt{margin-top:10px}.cv-wide h1{font-size:132px}
.cv-poster{top:0;bottom:0}.cv-poster .pic{position:absolute;inset:0;width:1080px;margin:0;-webkit-mask-image:none;mask-image:none}.cv-poster .pic img{width:1080px;height:1920px;max-height:none!important;object-fit:cover;-webkit-mask-image:none;mask-image:none}
.cv-poster .pic:after{content:'';position:absolute;left:0;right:0;bottom:0;height:900px;background:linear-gradient(transparent,rgba(249,228,204,.92) 45%,#F9E4CC 70%)}
.cv-poster .txt{position:absolute;left:0;right:0;bottom:300px;margin:0}.cv-poster h1{font-size:132px}
.words h1{font-size:120px}.words .btn{margin-top:34px}
</style></head><body>
${grid ? `<div class="all words${cover ? ' cover' : ''}"><div class=txt><h1>${esc(spec.title)}</h1><div class=grid>${grid}</div>` : `<div class="all${cover ? ' cover' : ''}${cv ? ' cv-' + cv : ''}"><div class=pic><img src="${pic}"></div>
<div class=txt><h1 data-fit>${esc(spec.title)}</h1><div class=rule></div>${spec.hook ? `<p data-fit>${esc(spec.hook).replace(/\n/g, ' ')}</p>` : ''}`}
${cover ? '' : `<div class=btn>${play(s.icon)}Read and listen</div>`}</div></div>
<script>
// Shrink the picture first, then the text, until everything fits above the reply bar.
const all=document.querySelector('.all'),img=document.querySelector('.pic img')||{style:{}},h1=document.querySelector('h1'),p=document.querySelector('p')||{style:{}};
const over=()=>all.scrollHeight>all.clientHeight+1||h1.scrollWidth>h1.clientWidth+1;
if(!document.querySelector('.cv-top,.cv-poster')){let mh=(img instanceof Element && parseInt(getComputedStyle(img).maxHeight))||1080;while(over()&&mh>700){mh-=20;img.style.maxHeight=mh+'px'}}
// start from the sizes the page really uses (covers and word sets have a smaller title than 140), so shrinking never grows it first
h1.style.fontSize='';p.style.fontSize='';   // the second run (fonts loaded) starts again from the CSS sizes
let t=parseFloat(getComputedStyle(h1).fontSize),q=p instanceof Element?parseFloat(getComputedStyle(p).fontSize):62;const t0=t;while(over()&&t>t0-32){t-=4;q-=2;h1.style.fontSize=t+'px';p.style.fontSize=q+'px'}
</script></body></html>`;

(async () => {
  const exe = [process.env.CHROME_PATH, '/usr/bin/google-chrome', '/usr/bin/chromium'].find((p) => p && fs.existsSync(p));
  const b = await chromium.launch(exe ? { executablePath: exe } : {});
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 2 });
  await p.setContent(html); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
  await p.evaluate(() => { /* run the fit again once fonts are in */ const s = document.querySelector('script'); eval(s.textContent); });
  await p.screenshot({ path: out, type: 'jpeg', quality: 95 }); await b.close();
})();
