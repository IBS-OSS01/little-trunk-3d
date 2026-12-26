"""Say lines in the voices of the friends: python voices/speak.py PART PARTS OUT

The lines come with the event that starts .github/workflows/voice.yml (client_payload: id, key, lines = [[who, text], ...]).
They are never printed, and the recordings leave this computer only encrypted with the key of the event."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GOOD, ENOUGH, TAKES = .9, .72, 4      # how well the words must be heard: at once / as the best of all takes


def longest(text):
    """No honest reading of the line takes longer (seconds); a voice that rambles on does."""
    return 2.2 + .62 * len(text.replace("-", "").split()) + .5 * text.count("...")


def main(part, parts, out):
    import soundfile as sf
    import torch
    from huggingface_hub import snapshot_download
    from qwen_tts import Qwen3TTSModel

    import listen
    from cast import HOW
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        job = json.load(f)["client_payload"]
    # (a folder, not a name: with a name the library asks Hugging Face something every time, even when all files are here)
    m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-Base"), device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
    voices = {}
    with tempfile.TemporaryDirectory() as tmp:
        for i, (who, text) in list(enumerate(job["lines"]))[part::parts]:
            if who not in voices:
                voices[who] = m.create_voice_clone_prompt(ref_audio=os.path.join(HERE, "cast", who + ".flac"), ref_text=HOW[who][1])
            best = (0, None)
            for take in range(TAKES):
                torch.manual_seed(7 + take)
                wavs, sr = m.generate_voice_clone(text=text, language="English", voice_clone_prompt=voices[who], max_new_tokens=400)
                seconds = len(wavs[0]) / sr
                score = listen.match(wavs[0], sr, text)[0] if .3 < seconds < longest(text) else 0
                print(f"line {i}: take {take + 1}, {seconds:.1f}s, clear {score:.2f}", flush=True)
                if score > best[0]:
                    best = (score, wavs[0])
                if score >= GOOD:
                    break
            if best[0] < ENOUGH:
                raise SystemExit(f"line {i} was never clear enough")
            sf.write(os.path.join(tmp, f"{i}.wav"), best[1], sr)
        os.makedirs(out, exist_ok=True)
        with tempfile.NamedTemporaryFile("w") as key:
            key.write(job["key"])
            key.flush()
            tar = subprocess.run(["tar", "-C", tmp, "-cf", "-", "."], check=True, capture_output=True).stdout
            subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-pass", "file:" + key.name, "-out", os.path.join(out, f"part{part}.enc")],
                           input=tar, check=True)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
