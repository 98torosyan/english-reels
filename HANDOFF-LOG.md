# Փոխանցման մատյան · 2026-11-09

## Կատարված

1. Անձնական կոդի պահոցը՝ `98torosyan/english-reels`, private է։ Փոփոխությունները պատրաստվում են `codex/instagram-access-check` ճյուղում՝ վերանայման PR-ի համար։
2. GitHub Secrets-ում առկա են `IG_TOKEN` և `IG_USER_ID` անունները։ Արժեքները պահոցում կամ մատյանում չկան։
3. Meta-ի ստուգումը ճանաչել է `@english.readingroom` հաշիվը։ Մեկ փորձնական media container-ը հասել է `FINISHED` վիճակին և չի հրապարակվել։
4. Պատրաստ են պատմության, տարածված սխալի, quiz-ի, օրվա բառի և 21 թեմայով carousel-ի գեներատորները։ Carousel-ը 7 սլայդ է՝ վերջին սլայդում `Save 📌` նշումով։
5. `queue.json`-ում կա 30 օրվա համար օրական մեկ reel և շաբաթական երեք carousel՝ 30 reel և 13 carousel։ Բոլորը նշված են որպես սևագիր և պահանջում են մարդու վերանայում։
6. `publish/publish.py`-ի `DRY_RUN=1`-ը լռելյայն է։ Հրապարակման գրաֆիկ կամ ինքնաշխատ workflow միացված չէ։ Ջնջման endpoint չկա։
7. Հանրային `98torosyan/english-reels-media` պահոցում `media` ճյուղից միացված է GitHub Pages-ը։ Ճյուղում միայն `.nojekyll` ֆայլն է. նմուշային բովանդակություն դեռ տեղադրված չէ։
8. Տեղային նմուշները՝ 3 reel և 7 carousel սլայդ, գտնվում են `outputs/english-reels-samples/` պանակում։

## Սպասվող քայլեր

- Հաստատել նմուշների հայերենը, անգլերեն օրինակները և ամբողջական queue-ի բովանդակությունը՝ հրապարակումից առաջ։
- Նմուշային ֆայլերը հանրային media պահոց տեղափոխել միայն սեփականատիրոջ հստակ հաստատումից հետո։
- Instagram-ում հրապարակումը և ժամանակացույցը միացնել միայն «yes publish» հաստատումից հետո։
- Այս ճյուղի PR-ը սպասում է վերանայման և միավորման։

## Մուտքի նշում

Գործածվում է անվերջ ժամկետով Meta System User token՝ `instagram_basic` և `instagram_content_publish` scope-երով։ `business_management` scope-ը հասանելի չէր։ Այս token-ը 60-օրյա Instagram Login token չէ, հետևաբար 60-օրյա փոխանակում կամ թարմացում կիրառելի չէ։ Token-ի արժեքը այստեղ չի պահվում։

## 2026-11-10
- Animated cards (kinetic headline, 5-second countdown ring, confetti, check draw), human pacing, brand-only colours, own music (8 loops) + sound effects.
- New list carousels (`carousels/data/lists.json`): dont-know, make-do, feelings, cafe. Slides are JPEG for Instagram.
- `publish/plan_launch.py` → queue.json (launch burst 10–14 Nov, then weekly rhythm). Items 10–14 Nov are staged in english-reels-media.
- Merged to `main`; `publish.yml` runs hourly at :07 and publishes for real because `publish/ENABLED` exists (delete it to pause).
- Open: stage items from 15 Nov on; more stories (only 3 have audio); Exam/UFAR and Kids series; new voices.

## 2026-11-10 (երեկո)
- Emoji և նկարազարդ հերոսներ ամբողջովին հանված են (պատմությունների reels-ից նույնպես). Zoo մաս 2/3-ը վերապատրաստված և փոխարինված են media պահոցում։
- Նոր սերիաներ.
  - **Sound it out** (`reels/render_sound.js`, `reels/templates/sound.html`, `reels/data/sounds.json`)՝ 10 բառազույգ հայերին բնորոշ դժվար հնչյուններով. լսել → բացատրություն → A/B թեստ → նախադասություն + «Your turn»։
  - **Everyday English** (`reels/render_dialogue.js`, `reels/templates/dialogue.html`, `reels/data/dialogues.json`)՝ 14 երկխոսություն. լսել, հետո դիտողը խաղում է B-ի դերը (B-ի ձայնը լռում է, ժամանակի գոտի)։
  - 8 նոր carousel՝ get, pay, catch, keep, break, word-pairs (collocations), polite, goodbye։
- Ձայները՝ `voices.yml` (`voice_sounds`, `voice_dialogues`), `apt-get update` ավելացված։ Libby ձայնը երկու նախադասության վրա ձախողվեց. փոխարինված է։
- Երաժշտություն՝ 16 track (`music/make_music2.py`-ով 8 նոր՝ դաշնամուր, lofi, մարիմբա, կիթառ, չելեստա, լարային)։ `stage_media.py`-ն ընտրում է track-ը հերթափոխով (`MUSIC_TRACK`), հարևան reels-ը նույն երաժշտությունը չունեն։
- `publish/plan_week.py`՝ նոյեմբերի 11–17. 12:00 carousel, 17:00 երկխոսություն, 20:00 հիմնական reel, 09:00/18:00 stories։
- Saturday Market մաս 2-ի չակերտները ուղղված են (յուրաքանչյուր նախադասություն՝ ամբողջական չակերտներով)։
- Բաց է. նոյեմբերի 18-ից հետո պլանը, keep/break/word-pairs/goodbye carousel-ները դեռ հերթում չեն, Sound it out 03–10, երկխոսություններ 09–14։
- Գիշեր (22:00–23:00).
  - GitHub-ի `schedule`-ը այս պահոցում ոչ մի անգամ չի աշխատել։ Հրապարակումը արթնացնում է ամենօրյա scheduled task-ը (Claude-ի կողմից), որը `publish/TRIGGER`-ը push է անում 11:33, 12:33, 18:33, 19:33, 21:33-ին (Երևան)։ Workflow-ի cron-ը (`7,37 7-18` UTC) մնացել է որպես պահուստ։
  - Բոլոր գրառումների ժամերը նոյեմբերի 11-ից համապատասխանեցված են :30 ժամերին՝ `publish/retime_slots.py`։
  - `publish.yml`-ի «Save published status»-ը հիմա կրկնակի փորձ է անում (`git pull --rebase` + push). 21:31-ին push-ի բախման պատճառով նշումը չէր պահպանվել և ձեռքով ուղղվեց։
  - Stories (օրվա բառ / արտահայտություն) հիմա տեսանյութ են՝ ձայնով և երաժշտությամբ (`stories/story_video.py`, ձայները՝ `voice_stories`)։ `publish.py`-ն ընդունում է STORIES `video_url`-ով։
  - «Գրե՛ք Direct-ով» կոչը՝ caption-ներում, carousel-ի վերջին սլայդում, reels-ի վերջաբանում, `dm-lessons` story (11, 13, 15, 17 նոյեմբերի, 21:30)։
  - `qc/system_check.py`՝ ամբողջական ստուգում (հերթ, մեդիա, emoji, ձայներ)։
  - Ստեղծված, բայց չօգտագործված fine-grained token `publish-ticker` (միայն english-reels, Actions RW). կարելի է ջնջել GitHub → Settings → Fine-grained tokens։
  - Երկխոսություն pizza/5 («Fifteen Green Street.») ձայնը չի ստեղծվել. ստուգել, մինչ pizza-ն պլան մտնի։

## 2026-11-11 (գիշեր)
- Նոր դիզայն՝ «բառարանի էջ». թղթի ֆոն, ամեն հմտություն իր գույնով (`reels/render_utils.js` → `SKILL`, `paperTheme`, `reels/templates/paper.css`). Մուգ տարբերակը՝ `THEME=dark`։
- Ամեն սերիա ունի իր շապիկի կոմպոզիցիան (`covers/cover.html`, `covers/specs.py`, `covers/render_covers.js`)։ Reels-ը հրապարակվում են `cover_url`-ով (`publish.py`), carousel-ների 01 սլայդը շապիկն է (`covers/attach_covers.py`)։
- Նոյեմբերի 11–18-ի բոլոր նյութերը (29 + stories) վերապատրաստված են նոր ոճով։

## 2026-11-12 (night)
Done:
- Highlights: 21 stories published (GitHub Actions outage delayed them; republished at 01:00–01:20). Owner created highlights; English names.
- New series, all staged in queue.json:
  - 10 words (reels/render_words10.js): reel 20:30 + story 14:30 daily, Nov 12–25 (14 themes). Colour rotates per day.
  - Phrasal verbs (reels/render_phrasal.js): animated word-by-word captions, reel 13:30 + story 17:30 every other day, Nov 14–28 (8 verbs).
  - Weekly review (reels/render_review.js): Sundays 12:00, Nov 15/22/29, reuses 10-words audio.
  - Weekly PDF word books (books/render_book.js) → english-reels-media/books/english-reading-room-week-{1,2}.pdf.
- Dialogue template: pop animation on the spoken word.
- QC: LanguageTool now self-hosted in CI (qc.yml) over all on-screen English (found sweater → jumper); IPA checked against Britfone (qc/check_ipa.py, allow-list hand-checked against Oxford).
- Voices: character-level alignment (fixed pizza/5). Kokoro voice test samples in assets/voice-test (owner to choose).
- Analytics (analytics/insights.py, analytics.yml): daily snapshot, Monday report as a GitHub issue. Post insights need instagram_manage_insights on IG_TOKEN (currently only likes/comments/followers).
- Cross-posting (publish/crosspost.py): YouTube Shorts and Facebook Page, active only when YT_* / FB_* secrets are set.
- Plan scripts re-read the queue before writing (no more overwriting published marks).
- system_check: 0 fail, 0 warn.
Open:
- Owner: token with instagram_manage_insights; YouTube OAuth secrets; FB page token; PDF link in bio; choose Kokoro voice; mother to review Armenian of words10/phrasal.
- Content after Nov 18 for dialogues/stories/carousels still draft; plan next week.
- (05:00–06:00) Emma (Kokoro bf_emma) now the female voice of 10 words / phrasal / review; all staged items re-rendered. Nov 18–26 filled: one dialogue a day at 18:30 (remaining 9 dialogues) + prepared drafts staged with covers. Mistake covers no longer reveal the answer. stage_media saves the queue after each item. system_check: 0 fail, 0 warn, 161 items.
- (07:30) Daily reading / Did you know (reels/render_reading.js): 10 illustrated stories, 10:30 daily Nov 13–22, Kokoro voices George/Emma/Isabella, slow pace with sentence pauses. Voice polish + loudness (-14 LUFS) in render_utils.encodeVideo for all new renders. Ticker and publish cron now start at 10:00. Captions: keyword first line, comment question, 5 hashtags (#learnenglish #անգլերեն #անգլերենիդասեր <series> #Yerevan) via publish/fix_captions.py (run after any plan_*). English check allow-list in qc/data/english_allow.json. Final: system_check 0 fail / 0 warn / 171 items; CI checks green; both repos pushed.

## 2026-11-13 (night)
- Panels: tools/upscale_panels.py + .github/workflows/panels.yml — storyboard (2x3 or 3x3) cut and sharpened in CI with Real-ESRGAN via spandrel; anime-6B weights for illustrations, x4plus blended with a plain resize for photorealistic folders (marker file `photo`).
- Carousels (picstory): new words highlighted in the sentences + word card; story teaser at 16:50; alt text for every slide (publish.py falls back to no alt text if refused).
- Motion: GSAP + SplitText (reels/templates/kinetic.js) in all reel templates; publish/rerender.py re-renders scheduled reels in place (same URLs, same music; --kinds, --from-date).
- Quality: verifyVideo checks loudness (-18…-11 LUFS), clipping and black frames; encodeVideo levels loudness in a second pass. 41 older videos (dialogues/stories/quiz/mistake) were quiet (-19…-24 LUFS) and were levelled in place. All 89 upcoming videos pass.
- Checks: watchdog.yml (late posts + Instagram token validity → issue/e-mail), voice-qc.yml (faster-whisper listens to every clip; report only, never blocks publishing), qc/check_level.py (wordfreq; report only).
- Voices: 13 British voices rotate (Kokoro emma/isabella/alice/lily/george/daniel/lewis/fable + Microsoft Sonia/Libby/Ryan/Thomas/Maisie). Catalogue: assets/voice-test/catalogue. voices.yml runs one at a time.
- New series "Everyday English" (reels/render_routine.js, reels/data/routine.json, publish/plan_routine.py): 11 stories from 3x3 storyboards, Nov 14–24 at 19:00. ALL HELD as draft — the owner will say when to publish (set review_status to "staged").
- Open: owner's go-ahead for Everyday English; mother to review the Armenian of routine.json; next storyboards should ideally be 9:16 panels.
- (morning) Title mask no longer clips descenders (kinetic.js K.roomy, words10); story videos: next sentence appears only after the previous one has gone. All 94 upcoming videos re-rendered and verified (loudness, clipping, black frames). Loudness levelling limiter at 0.7. Story videos paper-boat/picnic/concert/bottle approved by the owner: Nov 14–17 at 21:00. Held (draft, waiting for the owner): 12 Everyday English incl. restaurant dialogue, 4 real-life story videos (english-life, london-day, wallet, interview). Owner keeps the high daily volume while the page is new.

## 2026-11-17
- Feelstory (reels/render_feelstory.js, reels/data/feelstory.json, publish/plan_feelstory.py): emotional stories, picture melting into paper, every word lights up as spoken, Microsoft voices, felt-piano bed, designed grid covers. Dog-window published 14:12; teacher / old-coat / lunchbox / grandma daily 22:00 Nov 18–21.
- A Day in Opposites (carousels/render_opposites.js stills, carousels/render_opposites_video.js animated 4:5 video slides, carousels/data/opposites.json). Day 1 published 14:46 as a carousel of 6 videos + quiz still. publish.py now creates VIDEO carousel items and retries a failed one once.
- Speed: compact Real-ESRGAN models (panels in ~2 min); renderFrames renders on several identical pages (RENDER_WORKERS), output identical (PSNR 52 dB).
- Voice: tools/voice_finish.py in voices.yml — Pedalboard polish + ctc-forced-aligner word times, clamped to the end of speech. 718 clips done; start error 0.095 s → 0.043 s.
- Safety: run_due waits until every media link answers; watchdog warns when the plan runs dry (< 4 days); tools/check_code.py + code-check.yml on every push (Python, JS incl. template scripts, data, queue validation) and the full system check every night (opens an issue on failure).
- Covers: tools/make_covers.js (classic and story reels, one warm paper); 19 older reels restaged in the clean design (no "No." labels) with fresh covers.
- QC: English check covers feelstory/opposites (caught Mom → Mum); voice check ignores quotes/spacing. Armenian Hunspell check tried and removed (dictionary misses too many correct forms).
- Control panel: tools/build_panel.py → private page with alerts, next 7 days, grid preview, queue by series.
- Open: token with instagram_manage_insights; held Everyday English clips flagged by voice QC (stir/keys/Hyde Park) need re-voicing before release; British vs American and school words10 pictures awaited.

## 2026-11-17 (evening) — 4K reels, Story in a minute with 6 pictures
- All reels now render at 1872x3328 (9:16) / 1872x2340 (4:5): RENDER_SCALE=26/15 in reels/render_utils.js (RENDER_SCALE=1 = old 1080p). Max Instagram API width is 1920.
- feelstory template: picture feathered on all 4 sides + eased melt into the paper.
- upscale_panels.py: `single` marker = one full picture (kept at 2160 px wide), optional `boxes` crop. NEVER run it locally without --sharp (it overwrites sharpened panels).
- Story in a minute: 6 pictures per story, assets/minute/sNN-K/ (tools/ingest_minute.py <folder with sNN-K.jpg>); renderer spreads pictures over the speech, changes snap to spoken words.
- Done: minute-the-happy-prince (6 pics). Others still use old 1-picture sheets; scenes for all 50 in the session scratchpad (six.py) — to redo: 6 Gemini images per story, same chat, full rules in every message (no collage, calm lower quarter fading to cream).
- Owner: continue the other 49 later; there is enough stock of reels now. All 50 remain held.

## 2026-11-18 — owner review of the queue
- Owner reviewed every prepared post (artifact "Հերթի ստուգում"): 38 removed, then ALL words (words10, word) and ALL dialogues removed.
- TODO (owner wants it): rebuild the Words and Dialogues sections from scratch in better quality, then queue them again.
- New music candidates in music/new (12 tracks, real instruments via FluidSynth) wait for the owner's pick.

## 2026-11-18 (evening) — moving painted stories
- New format: 6 short motion clips (owner animates the six cut scenes of one 6-panel sheet) → `assets/motion/<id>/in1..6.mp4`.
  The "Sharpen motion clips" workflow (motion.yml) upscales them with Real-ESRGAN and keeps them on the `motion-clips` branch.
  `python reels/render_motion.py <id>` builds the 4K reel: picture melting into warm paper, each sentence under it while the narrator speaks, soft music.
  Text and voice live in reels/data/talk.json (kind "story", person "Narrator"); voices.yml makes the clips.
- First one: "The Gift of the Magi" (magi). Finished reel stored on `motion-clips` branch under finished/. NOT queued: the owner wants to collect several and publish later on his word.
- LumiTap tag 4 → lumitap.github.io/reading/ (English Reading Room page with Instagram button).
- Open: readings for Nov 23–29 still need plan_reading.py; talk-cafe bubble overlap fix is in the template (re-render pending).

## 2026-11-18 (late) — story reels on autopilot
- GitHub Actions minutes for this private repo ran out at 20:35 (job annotation: spending limit). Nothing runs until the
  repo is public (owner chose this; history scanned: no secrets, the one "EAA…" hit is base64 inside assets/logo-ig.svg).
- New, all free: Telegram helper (telegram.yml every 5 min + tools/telegram_bot.py): owner sends the story JSON,
  then the 6-scene sheet (cut and sent back as 6 files), then six clips → tools/story_pack.py adds it →
  story.yml: narration (tools/story_voice.py) + six clips smoothed to 48 fps and sharpened to 1872 px in parallel →
  reels/render_motion.py (vertical clips fill the screen, dark or light page from the mood) → tools/check_reel.py →
  kept on the motion-clips branch, listed in reels/data/stories_ready.json, phone copy sent on Telegram.
  Needs secrets TG_BOT_TOKEN and TG_CHAT_ID (the bot tells the chat id on /start while TG_CHAT_ID is empty).
- The Last Leaf (leaf): text in talk.json, clips in assets/motion/leaf. Once public: run story.yml with story=leaf.

## 2026-11-19 (night) — Lady, Stories, storyteller voice, voice fixes
- Lady (lady): 5 still pictures (no Grok) → 4K camera moves made once (assets/motion/lady/still marks it, story.yml skips
  sharpening). Held. story_pack accepts 4–6 scenes.
- The Last Leaf reel published 21:05; its Story (picture + gold book frame + hook + music) published by the system.
  tools/story_card.py + reels/story_card.js make such Stories; plan_stories.py now queues one at 21:30 after every
  story reel (render spec {"story_card": …}, picture "motion:<id>:<scene>"); hooks/author in talk.json.
- Narrator voice for story reels: Chatterbox (Resemble AI, MIT) "chatterbox:builtin" — owner chose it (sample 3).
  story.yml voice job installs it; story_listen checks every sentence. reuse_clips input re-renders without sharpening.
  Lady, Magi, Red Mitten re-voiced. Readings keep their own per-reading voices (owner's earlier wish).
- Morning Telegram note (analytics/daily_tg.py, in analytics.yml): followers, yesterday's posts, best series.
  Followers 74 → 228 on Nov 19. Insights (views/saves) still need the token's instagram_manage_insights permission.
- Voice fixes: tools/fix_voice.py + fix-voices.yml (best of several paces, heard by faster-whisper). 7 of 10 flagged
  city clips fixed; London (Nov 20) and Paris re-rendered. Still unclear to the listener: prague v1/v7, dubai v7, venice v6.
- Cleanup: removed motion.yml (it re-sharpened clips on every story commit), voice-test, voice-catalogue,
  test-meta-access workflows and samples. Owner did NOT like the unified page redesign proposal — do not apply it.

## 2026-11-20 / 21 — Stories for every post, new heroes, storyteller voice for readings
- Every reel and carousel gets its own Story 30 min later (publish/plan_story_cards.py, run by render-ahead.yml before
  rendering; tools/story_card.py + reels/story_card.js: picture full screen, gold book frame, darker surround, hook, music).
- Followers: 74 (Nov 19) → 496 (Nov 20). Readings earn ~6× the likes of other kinds. Morning Telegram note works
  (analytics/daily_tg.py), but GitHub runs the schedule late.
- Goharik (13, a student of the owner's mother; parents agreed): feelstory "A letter from London", 3D animated style,
  published Nov 21 21:00. Grandma moved to Nov 29.
- Lady published Nov 21 18:00 (owner said so); Jack and the Beanstalk moved to Dec 14 18:00.
- Five Ani winter readings from the owner's sheets: winterwalk Dec 1, snowman Dec 5, cookies Dec 9, skating Dec 14,
  tree Dec 27 (owner wants similar-looking ones on separate days). reading_panels.py keeps wide panels wide (2×3 or 3×2).
- Briefs waiting for sheets: docs/ani-winter-readings.md (toy shop, snow day, Grandpa Frost, gift, New Year's Eve) and
  docs/pip-forest-library.md (new hero Pip the fox, 5 stories). Marianna (estate agent, friend; she agreed): prompt and
  text given in chat, waiting for the owner's sheet.
- Owner said kokoro reading voices sound bad: ALL upcoming readings (Nov 22 → Dec 27) now use "chatterbox:builtin"
  (voices.yml installs it in a second step; setuptools<81 needed on Python 3.12). OWNER MUST LISTEN FIRST: those
  readings are review_status "draft" with "hold": "new voice: owner listens first". Set them back to "staged" only
  after his "yes". tools/listen_report.py (fix-voices.yml report_only) checks clarity.
- Owner rejected: unified page redesign. Logo proposal (3 options) sent, no choice yet.
- Owner wants a new series in the style of a screen recording he sent (simple animation, simple characters) for
  "our Armenian series" — the upload failed (disk full); waiting for it again.
- Disk in the work machine filled up (repo .git 4–7 GB): clean caches and run git gc when space is low.
- Mila & Leo: owner fixed the slot — 15:00 every day is Mila & Leo, mornings (10:30) are Ani. Lessons 2–4 (mila-mitten,
  mila-dinosaur, mila-chocolate) added: sheets → reading-sheets.yml (branch-only cutter), voice chatterbox:sonia, queue
  Nov 24/25/26 15:00 + stories 15:30. Mitten rendered locally and pushed to media; the other two by render-ahead.
  Lesson 5 (night sky) sheet still to come; lessons 6–10 need sheets.

## 2026-11-24 (evening) — ONE FORMAT (owner's decision)
- The page publishes only "Daily reading" reels + their story 30 min later:
  10:30 Ani (story 11:00), 15:00 Mila & Leo (story 15:30). Planned next: 20:30 mixed stories with new heroes
  (21 picture prompts given to the owner on Nov 24; he sends sheets; write texts that match the panels).
- One voice for every reading: chatterbox:sonia. The 6 Ani readings that were en-GB-SoniaNeural were re-voiced.
- queue.json: removed 74 staged/draft items (feelstory, classics reels + carousels, cities, routine, picstory,
  story-image and their stories). Mila lessons moved to Nov 25 – Dec 4 at 15:00 (mitten media copied in the media repo).
- Unused renderers and plan scripts moved to archive/ (see archive/README.md). Data files stay (checks read them).
- Paused workflows (Actions → Disable): Sharpen panels, Voice trial, Voice comparison, Fix voices,
  Render in the cloud, Make a story reel, Say it right voices.
- reading-sheets.yml now runs on main too and starts "Make voices" itself; render-ahead also runs after a merge
  that changes queue.json and no longer stops at the first broken post.
- English check ignores EN_UNPAIRED_QUOTES and RUDE_SARCASTIC (false positives on dialogue lines).
- PRs #24/#25 are replaced by the one-format PR. Branches classics-feel, sayit-sample, red-mitten-voice: not used.

## 2026-11-24 (night) — purge: only Ani and Mila & Leo remain
- Owner: delete everything that is not the Ani / Mila & Leo reading format. No archive.
- Deleted: all other series' renderers, templates, data, assets (feelstory, storyvideo, classics, cities, words10,
  dialogues, phrasal, routine, talk, cards, sounds, lessons, opposites, picstory, motion, minute, emoji…), carousels/,
  stories/, books/, covers/, archive/, unused tools and publish scripts, and the workflows Fix voices, Sharpen panels,
  Render in the cloud, Make a story reel, Telegram helper, Voice comparison, Voice trial. Git history still has them.
- make_voice.py, voice_finish.py, check_voice.py, check_english.py, check_level.py, system_check.py and check_code.py
  now look at reels/data/reading.json / assets/reading only. IPA check removed (readings have no IPA).
- Times (PR #27): Ani 10:30 weekdays, 11:00 weekend; Mila 20:30; stories +30 min.
- Story cards: new 'ani' and 'mila' styles in reels/story_card.js (picked from the picture path). The owner is
  choosing between 3 more design directions.

## 2026-11-24 (late) — voices
- All 16 British voices compared on the same text (faster-whisper medium.en: same word error for all; edge voices
  clearest, chatterbox most natural). Kept 4 voices only: chatterbox:sonia (the page's voice for every reading),
  en-GB-SoniaNeural, en-GB-LibbyNeural, en-GB-RyanNeural (backups). Kokoro and the other voices removed from
  voices/make_voice.py; make_voice and check_code refuse any other voice.
- Story cards: Ani = 'ani-b' (film still), Mila = 'mila-c' (gold), chosen by the owner (PR #29).

## 2026-11-26 — YouTube
- Site https://98torosyan.github.io/ (repo 98torosyan.github.io): home, privacy.html, terms.html; verified in Search
  Console (googlebffce0bc30020fe7.html — keep it). Google Cloud project err-uploader-515806, app "ERR Uploader" in
  production, OAuth web client (redirect: OAuth Playground). Secrets YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
  Uploads come out public (no audit needed so far). Scope is youtube.upload only: titles/descriptions cannot be
  changed by API afterwards, playlists cannot be filled by API.
- publish/crosspost.py: every published reading reel also goes to YouTube Shorts (youtube_meta: story title + level,
  full English text, Armenian translation, question, links, 5 hashtags, search tags, Armenian localized title,
  synthetic-media flag, not made for kids). Other kinds are not sent to YouTube.
- youtube-backfill.yml: older published readings listed in publish/YOUTUBE_BACKFILL go up two a day (18:17); each upload
  costs 1,600 of the 10,000 daily API units. rainy, market, lesson have no media left, so they are not in the list.
- caption_reach: the English first line is never added twice (dinosaur and mitten captions had it twice on Instagram).
- plan_story_cards.py reads only reading.json (render-ahead failed on the deleted feelstory.json).
- Channel profile: description, links (lessons, Instagram) and contact email filled. Still to do by hand: banner.

## 2026-11-26 — reliability
- watchdog.py now also reports (Telegram + issue): readings on Instagram but not on YouTube after 2 h, staged posts
  due within 48 h whose media files are not in the media repo (read from the GitHub tree, not a local checkout),
  and a failed latest run of Render ahead / Publish due post / YouTube backfill in the last 24 h.
- check_code.py step 5: every file named in code or workflows must exist, including data sets loaded by name
  (data("x"), data(k) for k in (...)). It would have caught the deleted feelstory.json bug.
- render_ahead.py refuses unknown render kinds loudly; system_check.py accepts files that are committed but not on
  disk (sparse checkouts); upscale_panels.py only looks at assets/reading; stale comments about removed series cleaned.
## 2026-11-26 — YouTube listening lessons (ready, not switched on)
- reels/render_lesson.js: a 16:9 lesson (3840x2160 by default; RENDER_SCALE=1 gives a 1920x1080 preview) from 3-4
  readings listed in reels/data/lessons.json: title card, story title over its picture, "Words to know" with Armenian,
  then the story read with the spoken word lit (same voices and timings as the reels), outro. STILLS=3,26 saves
  single frames for a quick look. Writes lesson-<id>.json with YouTube chapters next to the video.
- publish/youtube_lesson.py: title, description (how to use, chapters, words per story, links), tags, Armenian
  title; resumable upload. `python publish/youtube_lesson.py meta <id>` prints it without uploading.
- .github/workflows/youtube-lesson.yml: renders in 4K and uploads only the ids written in publish/LESSONS (empty now);
  the YouTube id is saved in lessons.json so a lesson never goes up twice.
- The Armenian words in lessons.json ("words") should be checked by the teacher.

## 2026-11-26 (noon) — weekly YouTube lessons on
- reels/data/lessons.json: 6 lessons (ani-week-1, mila-week-1, ani-week-2, mila-week-2, ani-winter, mila-week-3) with
  5 words + Armenian per story (to be checked by the teacher).
- youtube-lesson.yml now also runs Wed and Sat 09:07 Yerevan: `youtube_lesson.py next` picks the first lesson not on
  YouTube whose stories are all published on Instagram. publish/LESSONS still forces a lesson at once.

## 2026-11-28 — word reels (12 words, IPA, Armenian)
- reels/data/words.json: 21 sets; pictures for 19 (assets/words/<id>/sheet.png → 01–12.jpg in words.yml), Sonia voices.
  Words fixed to match pictures: pancakes, goal (sports), trowel (garden), mug (kitchen).
- publish/plan_words.py: Wed and Sat 13:00 from 2026-12-02 to 2027-02-03 (19 reels), Story card 13:30.
- render_ahead.py kind "words"; crosspost uploads word reels to YouTube (words_meta); caption hashtags fixed set.
- Open: pictures for transport and bedroom (then `python publish/plan_words.py --start <date>`); the teacher checks Armenian words.

## 2026-11-29 — audit and safety
- Word reels: Mon/Wed/Fri 18:30 (first 29.11 14:00, on IG + YouTube); captions keyword-first, rotating learner hashtags, fixed #անգլերեն.
- CI: timeouts on all jobs; transient IG errors do not use attempts; per-series runway warning (6 days); words Shorts watched for YouTube.
- Media repo: unused folders pruned; weekly clean-up (Sat 03:40 Yerevan) replaces history with one commit; ticker logs refused wake-ups.
- New GPT chats: docs/ani-gpt-chat-2.txt, mila-gpt-chat-2.txt, storytime-gpt-chat.txt (+ storytime-new-texts.md for new texts).
- Open: content ends ~Dec 9 per series; check PUBLISH_TOKEN expiry; consider re-minting YouTube refresh token; main repo ~3.7 GB.

## 2026-11-30 — still Story pictures
- Stories are now one still, sharp picture (reels/story_still.js, 2160x3840 JPEG, style "peach" chosen by the owner)
  instead of the 12 s video card: readings show the whole picture (no side crop) melting into the page, a big title and
  hook visible at once; word sets show all 12 pictures with their words. plan_story_cards.py turned the 55 waiting
  Stories into image_url story.jpg; render_ahead.py renders them. tools/story_card.py and reels/story_card.js are unused now.

## 2026-11-30 — runs on its own
- publish/autoplan.py (nightly, in Render ahead): ready readings (1.jpg + p.json + p.mp3) go to the days with the fewest
  readings (max 2 a day, 10:30/20:30/16:00), ready word sets to 18:30 (never two days in a row); "season": "newyear"
  content only until 10 January; days with no post get a Story of an older reading (13:00, "quiet": true).
- 10 new New Year Story-time texts (st-star … st-globe) in reading.json and 2 word sets (winter-fun, nuts-dried-fruit);
  Armenian to be checked by Gayane. Picture chats: docs/newyear-storytime-gpt-chat.txt (1–20), docs/newyear-word-pictures-for-gpt.txt (1–4).
- The owner only adds the pictures (assets/reading/<id>/sheet.png, assets/words/<id>/sheet.png); the rest is automatic.
- Watchdog warns at 10 days of runway (was 6).

## 2026-12-01 — reliability audit (unattended weeks)
- queue.json is now saved by tools/save_queue.sh (publish, YouTube backfill, Render ahead): it merges this run's item
  changes into the newest queue (tools/queue_merge.py) instead of a text rebase, and the run turns red if it could not
  save. Before, a rebase conflict could silently drop a "published" mark (a Story could then be posted twice).
- run_due.py saves the "published" mark before the YouTube upload; one 4-minute wait budget for media links per run.
- Render ahead: one broken post no longer stops saving and pruning the others (media is saved, the run is red at the end);
  never commits when the media repo was not checked out; leftover .card folders are not published.
- prune_media.py: also removes old shared folders (11-10…11-17 "-stories", old morning/breakfast, ~50 MB); reels
  waiting for YouTube stay at most 14 days. YouTube backfill retries failed new Shorts by itself (14 days).
- system_check.py (nightly Code check, red every night): 2160x3840 Stories, word-reel emoji captions and not yet
  planned stories without pictures are no longer failures (unplanned ones are warnings).
- plan_reading.py: music by date and slot (every autoplanned reel had calm-study.m4a).
- youtube-lesson.yml: a lesson id that cannot be saved turns the run red (else the lesson would go up twice).
- Open: still Story picture shows a visible line at its top edge (st-pancakes) — owner to look; repo is public;
  GitHub cron is late by hours (Watchdog ran ~1×/day); PUBLISH_TOKEN expiry date unknown.

## 2026-12-01 — polish after the audit
- Watchdog: the publisher window starts at 09:50 (first post 10:00); it also watches Code check, YouTube listening
  lesson, Make voices, Word sets and Reading sheets (main branch only).
- Voices, Voice check, Word sets and Analytics now fail loudly when their commit cannot be pushed (was silent).
- Story pictures melt on all four sides (two nested masks; the single composite mask did not apply).

## 2026-12-04 — "This or that?" test reel
- New renderer reels/render_say.js (modes: say / pair / pairs) and render kind {"say": "<spec json>"} in render_ahead.
- First test post 2026-12-05 13:00: 5 pairs (cup/mug, hat/cap, plate/bowl, pen/pencil, shoes/boots), pictures
  assets/pairs/tt1, voices assets/pairs/tt1/voice (edge-tts Sonia, made once on a work branch).

## 2026-12-04 — data check and tidy
- queue.json: no duplicate ids, no two posts in one slot, every Story follows its post on the same day, no past
  "staged" items, every staged post has its pictures/voices/spec; media for the next 3 days is on the media site.
- Plan: 3–4 posts a day until 14.12; the 20:30 slot is empty after 14.12 (except 30.12); from 28.12 days are thin and 2.1, 3.1, 5.1, 7.1 and
  9.1–15.1 have no post — they fill as soon as pictures for the waiting stories and word sets arrive.
- Waiting: 56 readings need their picture sheet; ruben-morning and ruben-school have pictures but no voice (the
  Make voices run of 3.12 failed on a rebase: run "Make voices" again); 17 word sets need their picture sheet
  (prompts: docs/newyear-word-pictures-for-gpt.txt).
- .gitignore: media checkout, queue-unsaved.json, analytics/report.md, voice part files, .card.
- Not deleted (only listed): reels/story_card.js and tools/story_card.py are unused since 30.11.
## 2026-12-04 — code audit (since 1 Dec)
- caption_reach.py: the "This or that?" reel would have gone out with the first line "Learn English: ☕ cup — …" and its
  own hashtags (#thisorthat …) replaced by random ones; now "Learn English: This or that? 5 pairs" and its own tags kept.
- render_say.js: trimmed voice copies were cached by file name only (q1.mp3 of two sets shared one copy → wrong voice
  in the second reel); pairs specs are checked (missing picture/voice stops the render), "dir" fills left-out paths,
  fonts/pictures checked and the finished video verified like the other reels.
- autoplan.py: "not_before" compared only inside one month ("12-24" would have blocked 1–10 January); now season order.
- voices: make_voice.py also voices reels/data/pairs/*.json (intro, qN, aN, bN; Sonia) when a clip is missing or its
  text changed (record in voice/voices.json; hand-made clips kept); voices.yml runs on pairs specs and saves assets/pairs.
- check_english.py also checks the pairs sentences.
- Checked: check_code, dry runs of autoplan / run_due, renders of reading, words, say and both Story kinds; last 50 runs green on main.
- Open: edge-tts for pairs not run locally (no network here) — first CI run of "Make voices" should be watched.

## 2026-12-04 — evening slot moved
- Analytics: 20:30 reels fell to 12–17 likes (median 18.5) while 13:00–16:00 had a median of 74. From 6 Dec the
  20:30 slot is gone: Mila / gap-filling stories post at 13:30 (Story 14:00); autoplan SERIES_AT mila = 13:30.
- Day plan now: 10:00 story reel, 13:30 Mila or other story, 17:00 12-word reel (+ each Story 30 min later).
- Open: insights permission (instagram_manage_insights) for the token; on-screen hooks; trial reels; carousels.

## 2026-12-06 — trial reels
- Queue items with "trial": true are posted as Instagram trial reels (trial_params graduation_strategy SS_PERFORMANCE,
  no share_to_feed): shown to non-followers first. They get no Story; autoplan ignores them for the words slot.
- First run: 7–12 Dec at 20:00, the six published word sets re-rendered with the new hook; captions start with
  "Can you name them all in English? 👀" so the duplicate-caption guard does not mistake them for the originals.
- Check the first one (7 Dec 20:00): if the API refuses trial_params, the item fails and the watchdog alerts.

## 2026-12-06 — first comment
- After a fresh publish, publish.py posts one first comment (run_due.FIRST_COMMENTS by kind, or item "first_comment").
  It needs the token permission instagram_manage_comments; without it the post still goes out and a warning is logged.

## 2026-12-06 — Facebook Reels
- crosspost.facebook() now posts a Facebook Reel (video_reels start → rupload file_url → finish PUBLISHED), falling
  back to a page video. Needs secret FB_PAGE_ID; FB_PAGE_TOKEN is optional when IG_TOKEN (system user) may manage the
  Page (the Page token is fetched from it). Trial reels are not cross-posted.

## 2026-12-08 — Reading reel covers fit the profile grid
- Owner: reading covers looked cut in the profile grid (faces and pictures half hidden).
- New cover for every reading reel: `reels/story_still.js` cover mode (`"cover": true`): first picture large and whole, title under it, both inside the middle 1080×1440 the grid shows; no button.
- `tools/render_ahead.py`: `reading_cover()` makes it; staged posts rendered earlier get the new cover once (marker `.cover2` in the media folder).
- Already published reels keep their old cover (Instagram does not allow changing it through the API).

## 2026-12-08 — New series: Sona & Tigran, Nara & Bubu (kids only), 5 word sets
- reading.json: sona-snowday, sona-skating, sona-library, sona-pancakes, sona-mitten (series SONA & TIGRAN); lilit-morning, lilit-shop, lilit-cafe, lilit-dinner, lilit-dilijan (series LILIT, everyday English for adults). A1, voice chatterbox:sonia.
- words.json: feelings, daily-routine, people, cafe, supermarket.
- Picture chats for the owner: docs/1-Sona-Tigran-erexaner.txt, docs/2-Lilit-mecer.txt, docs/3-Barer-5-xumb.txt (number = one picture). Panels follow each story's sentences in order.
- Autoplan picks them up as "other" readings (13:30 gaps) once assets/reading/<id>/sheet.png arrives.

- Owner: no adults, small cute children, very easy A1. Lilit series and people/cafe/supermarket sets replaced by NARA & BUBU (nara-ball, nara-bubbles, nara-tower, nara-teddy, nara-snow) and sets feelings, daily-routine, colours, baby-animals, party (children only). Picture chats: docs/1-Sona-Tigran-erexaner.txt, docs/2-Nara-Bubu-poqrikner.txt, docs/3-Barer-5-xumb.txt.

## 2026-12-08 — Sheets: Nara & Bubu 1–5, Eva 3; Eva & Pupush series
- assets/reading/{nara-ball,nara-bubbles,nara-tower,nara-teddy,nara-snow,eva-wool,eva-milk,eva-flower}/sheet.png (2x3, cut by reading-sheets.yml).
- reading.json: EVA & PUPUSH (10). eva-wool/milk/flower texts written to match the pictures received; the other 7 come from the owner's GPT file (eva-stories.json), lightly simplified; Armenian names fixed (Էվա, Պուպուշ). Those 7 have no pictures yet.
- docs/5-Eva-ev-enkerner-10-GPT.txt: next picture chat, a different main character each story (Aro, Mane, Bobik, Kiki, Pshik, Lusik, Eva, Pupush); "start" gives eva-friends.json.
- Owner: English names only. Sona/Tigran → Sophie/Tom, Nara/Bubu → Rosie/Bobby, Pupush → Pip, Aro/Mane/Lusik/Bobik/Pshik → Oliver/Molly/Lucy/Buddy/Spike, Tiko → Toby (docs/1-Sophie-Tom.txt, 2-Rosie-Bobby.txt, 5-Eva-and-friends-10-GPT.txt, 6-Toby-10-GPT.txt). Series SOPHIE & TOM, ROSIE & BOBBY, EVA & PIP.

## 2026-12-08 — Maple Street: 11 stories with pictures
- New series MAPLE STREET (Toby, Eva, Pip, Oliver, Molly, Lucy, Buddy, Kiki, Spike), Starter/A1: toby-apple, toby-ducks, toby-boots, pip-buddy, lucy-dance, oliver-dino, lucy-spike, kiki-hello, molly-shoes, oliver-sandwich, eva-snow. Texts written to match the received pictures and checked by a second reviewer against every panel (English and Armenian).
- pip-buddy, toby-boots, lucy-dance, oliver-dino came as one combined image (four sheets in one), split into four; their panels are small (~250 px) before upscaling.
- molly-shoes and oliver-dino have cuts.json (gutters not straight). eva-snow is a 2 × 3 sheet of wide panels (cut automatically).
- Buddy is Բադդի in Armenian (Բադի reads as "the duck").
- Removed pip-buddy, toby-boots, lucy-dance, oliver-dino (low-resolution combined sheet); the owner will redo them.

## 2026-12-08 — Reading covers: poster layout (owner's choice, 3 of 3)
- reels/story_still.js cover layouts: 'top', 'wide', 'poster'. Reading covers now use 'poster': the first picture fills the whole tile, the title sits over a soft peach band at the bottom of the grid zone.
- tools/render_ahead.py: marker .cover3, so every staged reading gets the new cover once.
- 8 Dec: reading-sheets.yml ran on a work branch, so the 15 new voices were committed there; copied to main. reading-sheets now runs on main only and always starts voices on main.

## 2026-12-13 — Nothing is lost when the clock stops
- 11 Dec: the media repo's ticker stopped for 19 hours (one failed curl ended the step, the next run was never started); the 17:00 New Year words, its Story and the 20:00 trial reel were never posted, and the watchdog (woken by the same ticker) stayed silent.
- ticker.yml (english-reels-media): a network error no longer ends the loop; "Start the next run" also runs after a failed step (not after a run that failed within 30 min, to avoid a restart loop); backup cron hourly.
- run_due.py `recover_missed`: a staged post more than MAX_LATE late moves with its Story (same offset) to the first day where both times are free, never out of its New Year season; a Story whose post already went out is marked "skipped". Items get `moved_from` / `moved_at`; the watchdog lists moves of the last 24 h.
- The 3 lost posts: New Year words → 24 Dec 17:00 (+ Story 17:30), trial kitchen → 13 Dec 20:00.
- watchdog: late posts reported for 14 days (was 2); urgent problems (late posts, missing media, stale publisher, dead token) get their own issue per problem and day, matched exactly; "telegram sent" logged.
- Owner: mornings belong to the new heroes. 15–29 Dec: Rosie & Bobby / Eva & Pip / Maple Street moved to 10:00, the older series to 13:30 (Stories with them). autoplan: NEW_SERIES at 10:00, older Ani-slot series and Mila take turns at 13:30, never two stories of one series a day; a morning gets an older story only when no new one is ready.
- Summer word sets (garden, seaside, summer-clothes) taken out of January; `not_before: 04-01` brings them back in spring.
- Open: the token lacks instagram_manage_comments and instagram_manage_insights; Facebook crosspost never ran (FB_PAGE_ID); runway: full 2 readings + 1 words a day only to 23 Dec, pictures needed.

## 2026-12-13 — Hardening for running alone to the end of January
- YouTube backfill skips trial reels (they were uploaded again as duplicate Shorts: bedroom, breakfast, fruit); prune does not hold trial media for YouTube; prune keeps reels without YouTube 7 days (was 14, Pages 1 GB limit).
- Render ahead checks MEDIA_TOKEN's expiry and turns red 14 days before (the watchdog then warns); everything still renders, the extra red step is last. The ticker prints PUBLISH_TOKEN's expiry (an annotation in the media repo only: the owner must check that date himself).
- reading-sheets: the push is checked (it could end green with the pictures unsaved); words: a failed voice step no longer loses the pictures.
- watchdog: for posts due within 6 h it also asks the live site (a failed Pages deploy was invisible).
- weekly clean-up (media repo) never runs during posting hours; YouTube lesson is woken by the ticker on Wednesday and Saturday 09:07 with input next=true (its own schedule fired once in 7 days), the schedule removed so it cannot run twice; backfill retries 7 days.
- Owner to check: expiry dates of PUBLISH_TOKEN and MEDIA_TOKEN (fine-grained, made 10 Nov); the content runway (pictures).

## 2026-12-16 — No look-alikes on neighbouring days; picture files to 15 January
- Owner's rule: no similar-looking posts (same children) on consecutive days. The plan had Rosie & Bobby 15–19 Dec in a row, Hayk & Lia 16–19 Dec, Arev 22–26 Dec, Eva 20–22, Toby 23–24, animal word sets four days running.
- queue.json: staged posts 17–31 Dec reordered (each Story moves with its post, same slot times); mila-market ("the last day of the year") moved to 31 Dec 17:00, Story 17:30 (that day has three readings, no word set); seasonal dates kept (new-year words 24 Dec, nye and pomegranate 31 Dec, 1–2 Jan posts).
- autoplan.py: `look_of()` (main hero of a story, "animals" for animal word sets); when the earliest free day has the same look on a neighbouring day, a post may go up to LOOK_WINDOW (4) days later to a day with no such neighbour (or fewer of them); without a conflict the earliest day is used, as before. A slot skipped this way can stay empty if nothing else fits it.
- Runway: everything that has pictures is planned up to 2 Jan. Missing word posts on 26, 27, 29, 31 Dec and 2 Jan; nothing after 2 Jan. All texts and voices are ready, only pictures are missing.
- docs/pictures-dec/: 8 picture chats for the owner (he types 1–5): 1–4 word sets (20 sets), 5–6 Eva & Pip (7), 7 Sophie & Tom (5), 8 Hayk & Lia (5). manifest.json maps each file and number to its content id.
- Checked: publishing, schedules (cron fires in this repo), tokens (IG system user, MEDIA_TOKEN, PUBLISH_TOKEN never expire). Open: token still lacks instagram_manage_insights (views/saves read 0).

## 2026-12-23 — Two posts a day from 24 December
- Owner's plan: from 24 Dec one reading reel a day at 13:30 (Story 14:00), new heroes and older series taking turns, and the words reel every evening at 20:00 (Story 20:30). No posts at 10:00 or 17:00 any more. 23 Dec stays as it was.
- queue.json: the staged readings from 24 Dec moved to one a day at 13:30, the words to 20:00; each Story moves with its post (30 min later); ids kept (media folders), the old slot in `rescheduled_from` (not `moved_at`, so the watchdog does not report them as missed posts). No two posts with the same children on neighbouring days. Seasonal: nye 31 Dec 13:30, mila-market ("the last day of the year") 31 Dec 20:00 (that day has no word set), hayk-snowboy 1 Jan, st-star and nare-anushapur by 10 Jan. st-pomegranate (a third "last day of the year" story) is held as draft, dated 31 Dec 2027.
- autoplan.py: one reading slot (13:30) for every series, MAX_READINGS_A_DAY 1, WORDS_AT 20:00; waiting readings are interleaved new hero / older series, going on from the last planned one. plan_reading.py default 13:30, plan_words.py default 20:00.
- Runway: readings to 10 Feb, words to 14 Jan. New word sets (PR #172) are planned at 20:00 by autoplan once their pictures and voices are in main.

## 2026-12-23 — Running alone: safer publishing and clearer alerts
- publish.py: a Story is checked against the account's live Stories before posting (a run that posted but could not save the queue no longer repeats it); the first comment is never retried (no double comment).
- run_due.py: a Story waits until its own post is live; network outages count as temporary (no used-up attempts); missed posts look 120 days ahead.
- publish.yml: only main publishes; the publish step stops at 24 min so the save step always runs; an unsaved queue is kept as an artifact.
- plan_story_cards.py: a published or failed Story keeps its status.
- watchdog: queue runway per slot (13:30 readings, 20:00 words), warned 14 days ahead, holes included; every problem has its own issue key and Telegram goes once per issue; a crashed watchdog alerts; earlier days' watchdog issues close themselves; Analytics, Voice check, English check and Watchdog are watched.
- autoplan: look-alike word sets (more-opposites/opposites, the action sets, more-toys/toys …) are never on neighbouring days.
- Review fixes: the live-Story check only matches the same kind (picture or video) inside the Story's own window, and a Story counted that way is listed by the watchdog for a look (one shared by hand looks the same); a Story found live after an error keeps its media id; a post that keeps failing on a second day is marked failed instead of moving again; queue.json is written in one step; a failed merge still keeps the unsaved queue; the watchdog says when the token cannot read live Stories (needs pages_read_engagement), reports the runway all day under one key, and its housekeeping step never turns it red; publish runs queue per branch.
- Second review round: a Story found live after its own earlier attempt raises no "maybe by hand" note; a Story that went live without its id keeps the moment it went live, so later Stories never match it; "failed after two bad days" counts only days with repeated errors; a failed post is no longer shown as "moved"; the watchdog writes the names of today's problems into its issue and sends nothing when today's open issue already names them all, and the Stories permission note comes on Mondays only; the YouTube backfill has its own run line.
- Third review round: a Story that went live without its id keeps the span of that attempt (from its first try to the end of the run), so a later Story is never taken for it; "maybe shared by hand" is only skipped when the earlier container really says published; the watchdog's problem names carry their kind; a missed reel moved to 24 Dec or later takes its kind's time (readings 13:30, words 20:00) and its Story keeps its gap (normally 30 minutes).

## 2026-12-23 — Word sets 5: fifteen new sets in full quality
- 15 new word sets (reels/data/words.json, assets/words/*): 13 go out at 20:00 from 15 Jan 2027, flowers-and-plants from March and on-holiday from April (`not_before`).
- tools/words_assets.py: pictures are enlarged with the full Real-ESRGAN anime model (RealESRGAN_x4plus_anime_6B), sets drawn in another style get a gentle colour lift (`colour`), and `keep_size` keeps the opposites' sizes as drawn; words.yml downloads the model and allows 90 minutes.
- Picture sheets are saved without any embedded metadata.
- where-is-it uses "Prepositions of place" as its search line in the caption.

## 2026-12-23 — Running alone, fourth review: nothing posted twice, nothing stuck, no quiet failures
- publish.py: the publish call is never sent twice (an unclear answer is settled by asking the container); the new container is saved in the queue before publishing, so a stopped run still knows it; when an earlier container cannot be read because of a network or rate-limit hiccup, nothing is posted that run; dropped connections and garbled answers count as network trouble; rate-limit codes 613 and 341, and Instagram's unknown error (code 1), are temporary; errors keep Instagram's subcode and message; a missing first comment is kept and reported.
- run_due.py: a missed post that was already tried is first checked on Instagram (its container, then its caption): a live one is marked published and never moved; when it cannot be told, it waits. Every failed try of the day (errors, files not ready) counts, so a post that also fails on the day it moved to is marked failed instead of moving forever. A post with no free day left in its season is marked failed and reported; a broken season rule keeps it in place.
- reading.json: nye and mila-market are New Year stories (season newyear), so a missed one never moves into February.
- publish.yml: the schedule runs until 23:37 Yerevan, so a late 20:00 reel still gets its Story.
- Render ahead: one stuck render stops after an hour instead of holding the whole night's job; it and the YouTube backfill run only on main.
- Watchdog: runs every hour on GitHub's schedule as well as from the ticker; a run woken by the schedule reports a stopped ticker; only the ticker's own publisher runs count; any failed publisher run of the last 3 hours is reported, even after a green one; Render ahead without a good run for 30 hours is reported; a broken queue line is named instead of blinding the check; a missing IG secret, the last 2 days of content and a crash before the report are urgent; a rate limit is no longer taken for a dead token; the late list says why a post failed; a Telegram message that failed is sent again by the next run; an ongoing problem is not sent again at midnight; when all is clear today's issue closes, so a problem that comes back is announced again.

## 2026-12-23 — Running alone, fifth review: a stricter second look
- publish.py: whether an error is temporary is read only from its own head (HTTP status and code), never from Instagram's message text; a Story whose earlier container cannot be read is never posted again unless that container is over a day old (it has expired).
- run_due.py: every missed post is checked on Instagram before it moves, tried or not (a run whose record was lost leaves no mark of having tried); a post found live has its late Story skipped; a post that cannot be checked, or whose season rule cannot be read, waits three days at most, then is marked failed for a person to look at; one short hiccup a day no longer fails a post (two errors, four waits for its files, or a long outage do); checks stop after two minutes of an outage, so that run's own posts still go out.
- Watchdog: a check that could not run makes the run "not clear", so today's open issue stays and nothing is sent twice; a test message is never taken as all clear; a message that failed just before midnight is sent after it; a broken queue line can no longer stop the whole check; a crash before the report sends Telegram too; a ticker that stopped waking the watchdog is named as such; GitHub calls wait 25 seconds at most; when GitHub cannot be asked about open issues, the message waits in the issue for the next run instead of being sent twice; plural wording for two missing secrets.
- Render ahead: a render stopped by its time limit stops Chrome and ffmpeg with it.
- Third look, same day: a post waits a full week of "cannot tell" answers (counted from the first one) before it is marked failed, and a run that has used up its two minutes for checks gives no answer at all, so a restart after a long stop or a few days of expired token no longer fails posts; a Story whose old container cannot be read goes out when the live Stories were read and showed nothing; at night a dead ticker is counted from its last evening run, and its message names Publish due post, so it is told once, not two or three times; a waiting copy of an issue never resends what an older one already sent; when the open issues cannot be read, that run opens and closes nothing; posts found live get their own line in the report.

## 2026-12-25 — Running alone, quieter alerts
- First check of the live system after the switch to two posts a day: the four posts of 24 Dec went out once each, no duplicates on the page.
- The token has no right to comment, so every first comment failed with code 10 and the watchdog sent the same alert four times. Permission errors (codes 10 and 200) are no longer reported; the publisher keeps trying, so comments start by themselves if the right is ever added. Each caption already ends with a question.
- Analytics runs twice a day (the ticker in the morning, GitHub's own schedule hours later). The morning Telegram note and the Monday report now go out only on the first run of the day, and the Monday report is never opened twice; last week's report closes when the new one opens.
- The nightly code check now closes its old problem issues once the full check passes again.
- The weekly report hides the views, reach, saves and shares columns while the token cannot read them, instead of showing zeros.
- Second look, same day: the Monday report is built on every Monday run and opened once by its exact title, so a failed first try is made good by the late run; "already ran today" looks at main as it is now, not at the run's own checkout; the code check finds its open issue by exact title.

## 2026-12-26 — Word sets 6: thirteen sets get pictures (seven of them new)
- assets/words/<id>/sheet.png for playground, wild-animals-2, colours, baby-animals, party (pictures/16-Barer-7-Gemini.txt) and clothes-3, rooms, more-kitchen, more-food, animal-parts, cold-animals, wild-animals-3, more-sports (pictures/17-Barer-8.txt). Pictures made with the style picture; every panel checked against the word order. Saved without embedded metadata.
- reels/data/words.json: all thirteen get their panel descriptions (`picture`) and the gentle colour lift (`colour` 1.15) like the other recent sets; animal-parts keeps its panels as drawn (`keep_size`: the close-ups touch the panel edges); seven new sets with British IPA and Armenian. baby-animals "cub" is shown as a lion cub, so its Armenian is now "առյուծի ձագ". "cup" is also in sports (the prize cup); in more-kitchen it is a teacup, on purpose.
- publish/autoplan.py: the three new animal sets count as "animals"; new look groups keep look-alikes off neighbouring days (food: breakfast, dinner, snacks-and-drinks, more-food; clothes: winter, summer, clothes-3; house: rooms, living-room; colours with party, whose pictures are balloons too; more-kitchen, more-sports).
- publish/plan_words.py ORDER: the January sets listed so the animal sets fall every other day with no empty evening.
- Word sets CI cuts and enlarges the pictures and makes the voices; dry run: autoplan puts the thirteen at 20:00 from 28 Jan to 9 Feb 2027, no gaps (13:30 runs to 10 Feb).
- instruments-2 and containers were later dropped (see the next entry).

## 2026-12-26 — Word sets 7: two new sets wait for their pictures
- Pictures 9 and 10 of 17-Barer-8 (instruments-2, containers) are dropped for good: they were never in words.json, so nothing waits on them.
- reels/data/words.json: two new sets with words, British IPA, Armenian and panel descriptions: home-things and at-the-doctors (pictures/18-Barer-9.txt). Word sets CI makes their voices now; autoplan plans them only once their sheet.png comes, so nothing is planned or alerted early.
- publish/plan_words.py ORDER: both after more-sports; publish/autoplan.py: home-things shares the "house" look with rooms and living-room.

## 2026-12-27 — Whole-system check: fixes
- assets/words/daily-routine/08.mp3 said "Cook." (a voice made on 8 Dec from an older word list); it is now the "Read." clip, the same one the actions set uses.
- tools/words_assets.py: each set keeps voices.json with the text every clip says; when a word changes, its clip is made again (before, an existing mp3 was never redone).
- British English in the stories: Mom → Mum, tub → bath, sled → sledge (titles too), flashlight → torch, pajamas → pyjamas, truck → lorry, couch → sofa, yard → garden, school yard → playground, take a nap → have a nap. The `"lang": "en-US"` marks are gone, so every story is checked as British English. The changed stories get new voices and word times on merge (Make voices); their queued captions and Story cards are updated too. None of them was rendered yet (the first, zoe-dishes, posts 2 Jan).
- Reading captions: one question for comments (English + Armenian, no emoji; it turns by day, so two posts in a row never ask the same), in publish/plan_reading.py and in the 48 queued readings. The first comment that was meant to ask it fails without the comments permission.
- publish/watchdog.py: a publish run stopped by its time limit (cancelled after more than 20 minutes) now alerts like a failed one (25 Dec: a checkout hung for 30 minutes and nobody heard). publish.yml: time limits on checkout (6 min) and the queue pull (2 min), job limit 35 min, so a slow checkout can no longer cut the save step.
- tools/check_code.py: two feed posts at the same date and time fail the check. qc/system_check.py: captions are also checked as they really go out (any case, more tool names, 3-5 hashtags, a question in readings).
- .github/workflows/voice-qc.yml: the voice warning issue closes by itself when every clip passes.

## 2026-12-27 — File 10 of pictures: five word sets and five stories, kept in balance
- The owner keeps words (20:00) and readings (13:30) running out on the same day. Readings need pictures too, so the next ten pictures are five word sets and five stories (pictures/19-Barer-10.txt, all for Gemini: word pictures with reference-style.png, story pictures with reference-story.png, the farm-kittens sheet).
- reels/data/words.json: five new sets with words, British IPA, Armenian and panel descriptions: seasons-and-sky, more-bathroom, fruit-3, more-jobs, on-the-desk (no word repeats any earlier set; picture lines have no semicolons, which the prompt uses between panels). Word sets CI makes their voices; autoplan plans them only once their sheet.png comes.
- The five stories already have text and voice and wait only for a sheet.png: st-boot, st-violin, st-teacher, st-scarf, st-fruitshop (scenes as in docs/storytime-gpt-chat.txt, matching their pic_words).
- publish/plan_words.py ORDER: the five after at-the-doctors; publish/autoplan.py looks: seasons-and-sky with weather, more-bathroom with bathroom, more-jobs with jobs, fruit-3 with fruit, on-the-desk with school.
- Dry run with all pictures in (file 9's two sets too): readings at 13:30 from 11 to 15 Feb, words at 20:00 to 16 Feb 2027, no gaps. Without file 9: words to 14 Feb, readings to 15 Feb.
- The story prompts keep the scenes of docs/storytime-gpt-chat.txt with small changes after review: no oven for the child (st-fruitshop), winter or end-of-winter places (they post in February), and extra no-writing guards for the birthday, the shop, the watch and the bus stop.

## 2026-12-28 — Pictures for the five file-19 word sets

- Added sheet.png for seasons-and-sky, more-bathroom, fruit-3, more-jobs and on-the-desk (Gemini, 864x1152, 3x4, saved as PNG without metadata). Every panel was checked against the word order in words.json; all 60 match.
- The Word sets workflow cuts the panels and keeps the existing voices.
- Still waiting: home-things and at-the-doctors (file 18) and the five story pictures of file 19 (st-boot, st-violin, st-teacher, st-scarf, st-fruitshop).
- Cropped the dark frame that the generator drew around seasons-and-sky panel 12 (full moon), so the night scene fills the panel.
