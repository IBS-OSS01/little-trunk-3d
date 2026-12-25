"""Voice trial: invent original cartoon voices from a description, then let two open speech models say the same scene.

python voices/trial.py design|qwen|chatterbox|check OUT
"""
import json
import os
import sys
import time

MODE, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
CAST = {
    "gapu": ("A cute, warm five-year-old child cartoon voice, bright and full of wonder, speaking very naturally with lively ups and "
             "downs, a smile in the voice, clear American English.",
             "Wow, look at that! I was walking in the garden, and then, oh no, I dropped my big yellow ball! Hee hee. Can you help me find it?"),
    "moti": ("An energetic, playful seven-year-old boy cartoon voice, slightly husky, giggly and bouncy, talking to his best friend, "
             "natural and expressive, clear American English.",
             "Hey, wait for me! I can jump so high, watch this! One, two, three! Ha ha, that was so much fun. Let's do it again!"),
    "dadi": ("A loving old grandmother telling a story to small children, soft, slow and warm, gentle chuckles, very natural and "
             "expressive, clear English.",
             "Oh, my little ones, come and sit with me. It is getting late, isn't it? Let me tell you a story about the moon and the stars."),
}
SCENE = [("gapu", "Whoa! Where is my mango going?", .8), ("gapu", "Uh-oh... My mango is gone.", .55),
         ("moti", "Oops! That is a boot! Ha ha!", .8), ("gapu", "Look, look, look! I found it!", .9),
         ("dadi", "Well done, my dear. Will you share it with us?", .45), ("gapu", "Yes! Here is some mango for you, Dah-dee.", .6),
         ("moti", "Thank you, Gah-poo! You are the best!", .8), ("gapu", "Can you count with me? One... two... three!", .7),
         ("gapu", "Good night, my friends. Sleep well.", .35)]
log = {}


def save(name, wav, sr, t0):
    import numpy as np
    import soundfile as sf
    wav = np.asarray(wav, dtype="float32").squeeze()
    sf.write(os.path.join(OUT, name + ".wav"), wav, sr)
    log[name] = {"seconds": round(len(wav) / sr, 2), "took": round(time.time() - t0, 1)}
    print(name, log[name], flush=True)


if MODE in ("design", "qwen"):
    import torch
    from qwen_tts import Qwen3TTSModel

    def load(which):
        t = time.time()
        m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-" + which, device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
        print("loaded", which, round(time.time() - t), "s", flush=True)
        return m
    if MODE == "design":
        m = load("1.7B-VoiceDesign")
        for who, (how, words) in CAST.items():
            for take in range(3 if who == "gapu" else 2):
                torch.manual_seed(100 + take)
                t0 = time.time()
                w, sr = m.generate_voice_design(text=words, language="English", instruct=how)
                save(f"ref_{who}_{take}", w[0], sr, t0)
    else:
        for which in ("0.6B-Base", "1.7B-Base"):
            m = load(which)
            ref = {w: m.create_voice_clone_prompt(ref_audio=os.path.join(OUT, f"ref_{w}_0.wav"), ref_text=CAST[w][1]) for w in CAST}
            for i, (who, text, _) in enumerate(SCENE):
                torch.manual_seed(7)
                t0 = time.time()
                w, sr = m.generate_voice_clone(text=text, language="English", voice_clone_prompt=ref[who])
                save(f"qwen{which[:3]}_{i}_{who}", w[0], sr, t0)
            del m
elif MODE == "chatterbox":
    import torch
    from chatterbox.tts import ChatterboxTTS
    m = ChatterboxTTS.from_pretrained(device="cpu")
    for i, (who, text, feel) in enumerate(SCENE):
        torch.manual_seed(7)
        t0 = time.time()
        w = m.generate(text, audio_prompt_path=os.path.join(OUT, f"ref_{who}_0.wav"), exaggeration=feel, cfg_weight=.4)
        save(f"chatterbox_{i}_{who}", w.numpy(), m.sr, t0)
elif MODE == "edge":  # the voices of today's videos, for comparison
    import asyncio
    import edge_tts
    V = {"gapu": ("en-US-AnaNeural", "-5%", "+0Hz"), "moti": ("en-US-AnaNeural", "+3%", "-6Hz"), "dadi": ("en-GB-MaisieNeural", "-15%", "-6Hz")}
    for i, (who, text, _) in enumerate(SCENE):
        v, rate, pitch = V[who]
        asyncio.run(edge_tts.Communicate(text, v, rate=rate, pitch=pitch).save(os.path.join(OUT, f"today_{i}_{who}.mp3")))
else:  # what does a listener's computer hear, and how lively is the melody of the voice?
    import glob
    import librosa
    import numpy as np
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    for p in sorted(glob.glob(OUT + "/*.wav") + glob.glob(OUT + "/*.mp3")):
        y, sr = librosa.load(p, sr=16000)
        heard = " ".join(s.text.strip() for s in m.transcribe(y, beam_size=5)[0])
        f0, ok, _ = librosa.pyin(y, fmin=80, fmax=700, sr=sr)
        f = f0[ok & ~np.isnan(f0)]
        log[os.path.basename(p)] = {"heard": heard, "pitch": round(float(np.median(f))) if len(f) else 0,
                                    "liveliness_semitones": round(float(np.std(12 * np.log2(f / np.median(f)))), 2) if len(f) else 0}
        print(os.path.basename(p), log[os.path.basename(p)], flush=True)
json.dump(log, open(os.path.join(OUT, MODE + ".json"), "w"), indent=1)
