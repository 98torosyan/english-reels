"""Makes listening samples of British voices for one story, so the owner can compare them before any voice changes.
Each engine is tried on its own; one that fails is listed and skipped. Every sample is read sentence by sentence at a
learner's pace with the same pause as the reels, then set to the same loudness, so only the voice differs.
Usage: python tools/voice_samples.py <engine> (edge | kokoro | piper | turbo | current)"""
import asyncio, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "samples"
STORY = "eva-wool"
PAUSE = 0.65
TEXT = next(s for s in json.loads((ROOT / "reels/data/reading.json").read_text(encoding="utf-8"))["stories"] if s["id"] == STORY)["en"]
SENTS = re.split(r"(?<=[.!?'’])\s+(?=[A-Z'‘])", TEXT)


def finish(name, wavs, tempo=1.0):
    """Joins sentence clips with the reel pause, slows to a learner's pace and sets the loudness (-16 LUFS)."""
    OUT.mkdir(exist_ok=True)
    inputs, chains = [], []
    for k, w in enumerate(wavs):
        inputs += ["-i", str(w)]
        chains.append(f"[{k}:a]aresample=24000,aformat=channel_layouts=mono,apad=pad_dur={PAUSE},asetpts=PTS-STARTPTS[a{k}]")
    af = "".join(f"[a{k}]" for k in range(len(wavs))) + f"concat=n={len(wavs)}:v=0:a=1,atempo={tempo},loudnorm=I=-16:TP=-1.5:LRA=11[o]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chains) + ";" + af, "-map", "[o]",
                    "-ar", "24000", "-b:a", "192k", str(OUT / f"{name}.mp3")], check=True)
    print("made", name)


def edge():
    import edge_tts
    voices = asyncio.run(edge_tts.list_voices())
    for v in sorted(x["ShortName"] for x in voices if x["Locale"] == "en-GB"):
        try:
            with tempfile.TemporaryDirectory() as d:
                wavs = []
                for k, s in enumerate(SENTS):
                    p = Path(d) / f"{k}.mp3"
                    asyncio.run(edge_tts.Communicate(s, v, rate="-18%").save(str(p))); wavs.append(p)
                finish(f"edge-{v.replace('en-GB-', '').replace('Neural', '')}", wavs)
        except Exception as error:
            print("skip", v, error)


def kokoro():
    import soundfile as sf
    from kokoro import KPipeline
    pipe = KPipeline(lang_code="b", repo_id="hexgrad/Kokoro-82M")
    for v in ("bf_emma", "bf_isabella", "bf_alice", "bf_lily", "bm_george", "bm_fable", "bm_lewis", "bm_daniel"):
        try:
            with tempfile.TemporaryDirectory() as d:
                wavs = []
                for k, s in enumerate(SENTS):
                    import numpy as np
                    audio = np.concatenate([a.numpy() if hasattr(a, "numpy") else a for _, _, a in pipe(s, voice=v, speed=0.85)])
                    p = Path(d) / f"{k}.wav"; sf.write(p, audio, 24000); wavs.append(p)
                finish(f"kokoro-{v}", wavs)
        except Exception as error:
            print("skip", v, error)


def piper():
    data = Path(tempfile.mkdtemp())
    for v in ("en_GB-cori-high", "en_GB-jenny_dioco-medium", "en_GB-alba-medium", "en_GB-northern_english_male-medium"):
        try:
            subprocess.run([sys.executable, "-m", "piper.download_voices", "--data-dir", str(data), v], check=True)
            from piper import PiperVoice
            import wave
            voice = PiperVoice.load(str(data / f"{v}.onnx"))
            with tempfile.TemporaryDirectory() as d:
                wavs = []
                for k, s in enumerate(SENTS):
                    p = Path(d) / f"{k}.wav"
                    with wave.open(str(p), "wb") as w: voice.synthesize_wav(s, w)
                    wavs.append(p)
                finish(f"piper-{v.split('-')[1]}", wavs, tempo=0.9)
        except Exception as error:
            print("skip", v, error)


def turbo():
    import numpy as np, soundfile as sf, torch
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    torch.set_num_threads(4)
    try:
        model = ChatterboxTurboTTS.from_pretrained(device="cpu")
    except ValueError:   # newer huggingface_hub wants a revision: fetch the files first, then load them
        from huggingface_hub import snapshot_download
        model = ChatterboxTurboTTS.from_local(snapshot_download("ResembleAI/chatterbox-turbo", revision="main"), device="cpu")
    ref = ROOT / "assets/voice-ref/sonia.mp3"
    with tempfile.TemporaryDirectory() as d:
        wavs = []
        for k, s in enumerate(SENTS):
            w = model.generate(s, audio_prompt_path=str(ref)).squeeze().cpu().numpy()
            p = Path(d) / f"{k}.wav"; sf.write(p, w.astype(np.float32), model.sr); wavs.append(p)
        finish("chatterbox-turbo-sonia", wavs, tempo=0.91)


def check():
    """Hears every sample (faster-whisper) and lists how many of the story's words it caught, so a voice that slurs or
    drops words shows up before anyone listens."""
    from faster_whisper import WhisperModel
    model = WhisperModel("small.en", device="cpu", compute_type="int8")
    norm = lambda t: re.sub(r"[^a-z ]", "", t.lower().replace("’", "'").replace("'", "")).split()
    want = norm(TEXT); rows = []
    for f in sorted(OUT.glob("*.mp3")):
        import numpy as np   # decoded with ffmpeg: faster-whisper's own decoder breaks with some PyAV versions
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], check=True, capture_output=True).stdout
        heard = norm(" ".join(x.text for x in model.transcribe(np.frombuffer(raw, np.float32), language="en", beam_size=5)[0]))
        got = sum(1 for w in set(want) if w in heard)
        rows.append(f"{f.stem}\t{got}/{len(set(want))} words heard\t{' '.join(heard)}")
    (OUT / "check.txt").write_text("\n".join(rows) + "\n", encoding="utf-8"); print("\n".join(rows))


def current():
    OUT.mkdir(exist_ok=True)
    shutil.copy(ROOT / f"assets/reading/{STORY}/p.mp3", OUT / "00-current-chatterbox-sonia.mp3")
    print("made current")


if __name__ == "__main__":
    {"edge": edge, "kokoro": kokoro, "piper": piper, "turbo": turbo, "current": current, "check": check}[sys.argv[1]]()
