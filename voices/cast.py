"""The invented voices of the friends: python voices/cast.py design PART PARTS OUT   (makes voices/cast/NAME.flac)

Every voice is made from a description (HOW) by Qwen3-TTS VoiceDesign, so it belongs to no real person. The recording and its
words (WORDS) are what speak.py uses to say new lines in the same voice, so never change the words of a finished recording."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
END = " Speaks very naturally, with lively ups and downs. Clear American English."
BOUNCY = "Hey, wait for me! I can jump so high, watch this! One, two, three! Ha ha, that was so much fun. Let's do it again!"
CURIOUS = "Hmm, what is this? It is round, and it is shiny. Ooh, I think it is a button! Hee hee. Where does it come from?"
SLEEPY = "Oh, hello there. I was just having a little nap under the big tree. It is so soft here. Do you want to sit with me?"
GENTLE = "Don't worry, my friend. I am right here. We can clean it up together, you and me. See? All better now! Good job."
HOW = {  # who: (the voice, the words of the recording)
    "gapu": ("A cute, warm five-year-old child cartoon voice, bright and full of wonder, speaking very naturally with lively ups and "
             "downs, a smile in the voice, clear American English.",
             "Wow, look at that! I was walking in the garden, and then, oh no, I dropped my big yellow ball! Hee hee. Can you help me find it?"),
    "moti": ("An energetic, playful seven-year-old boy cartoon voice, slightly husky, giggly and bouncy, talking to his best friend, "
             "natural and expressive, clear American English.", BOUNCY),
    "dadi": ("A loving old grandmother telling a story to small children, soft, slow and warm, gentle chuckles, very natural and "
             "expressive, clear English.",
             "Oh, my little ones, come and sit with me. It is getting late, isn't it? Let me tell you a story about the moon and the stars."),
    "mitthu": ("A chirpy, quick, slightly squeaky young boy cartoon voice, talkative and curious." + END, CURIOUS),
    "chiku": ("A quick, excited eight-year-old boy cartoon voice, light and breathless with joy." + END, BOUNCY),
    "pinku": ("A sweet, sunny six-year-old girl cartoon voice, high and giggly." + END, BOUNCY),
    "bhuru": ("A round, cuddly eight-year-old little boy cartoon voice, a child, slow, cosy and kind." + END, SLEEPY),
    "mikku": ("A soft, small, dreamy six-year-old child cartoon voice, a little sleepy and very cosy." + END, SLEEPY),
    "gullu": ("A calm, slightly breathy seven-year-old little boy cartoon voice, a child, unhurried and wise for his age." + END, SLEEPY),
    "tinku": ("A funny, springy eight-year-old boy cartoon voice, a little croaky, always joking." + END, BOUNCY),
    "banku": ("A cheeky, playful ten-year-old boy cartoon voice, bright, laughing while talking." + END, BOUNCY),
    "zuzu": ("A clear, curious eight-year-old girl cartoon voice, lively and clever." + END, CURIOUS),
    "mishti": ("A tender, slow, sweet five-year-old girl cartoon voice, round and sleepy." + END, SLEEPY),
    "batu": ("A tiny, very high, amazed four-year-old child cartoon voice, full of questions." + END, CURIOUS),
    "hima": ("A bubbly, laughing seven-year-old girl cartoon voice, bright as a bell." + END, BOUNCY),
    "tara": ("A gentle, warm twelve-year-old girl cartoon voice, calm like a kind big sister." + END, GENTLE),
    "shanu": ("A warm, friendly eight-year-old little boy cartoon voice, a child, soft and kind." + END, GENTLE),
    "baghu": ("A bold, cheerful nine-year-old boy cartoon voice, slightly raspy, brave but clumsy and funny." + END, BOUNCY),
    "neelu": ("A high, clear, curious seven-year-old little boy cartoon voice, a child, polite and full of wonder." + END, CURIOUS),
    "gauri": ("A mild, caring ten-year-old girl cartoon voice, low, soft and kind." + END, GENTLE),
    "meemi": ("A lively, mischievous seven-year-old girl cartoon voice, slightly husky, giggling." + END, BOUNCY),
    "kanto": ("A shy, soft-spoken seven-year-old boy cartoon voice, careful and sweet." + END, CURIOUS),
    "titli": ("A light, airy, musical seven-year-old girl cartoon voice, as if she floats." + END, GENTLE),
    "peelu": ("A tiny, very high, happy four-year-old child cartoon voice, chirping with excitement." + END, BOUNCY),
    "lulu": ("A round, jolly nine-year-old girl cartoon voice, relaxed, with a big smile." + END, GENTLE),
    "nimmi": ("A tiny, high, quick six-year-old girl cartoon voice, clever and curious." + END, CURIOUS),
    "sona": ("A delicate, kind eight-year-old girl cartoon voice, soft and a little shy." + END, GENTLE),
}
CHOSEN = ("gapu", "moti", "dadi")      # chosen by the owner after listening (2026-12-25): never made again


CHILD = 270      # Hz: a lower voice sounds grown up


def design(part, parts, out):
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    import listen
    os.makedirs(out, exist_ok=True)
    m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
    have = [f[:-5] for f in os.listdir(os.path.join(HERE, "cast")) if f.endswith(".flac")]
    for who in [w for w in HOW if w not in CHOSEN and w not in have][part::parts]:      # (delete a recording to make it again)
        how, words = HOW[who]
        best = None
        for take in range(6):
            torch.manual_seed(100 + take)
            wavs, sr = m.generate_voice_design(text=words, language="English", instruct=how)
            score, heard = listen.match(wavs[0], sr, words)
            info = dict(take=take, clear=round(score, 2), pitch=listen.pitch(wavs[0], sr), seconds=round(len(wavs[0]) / sr, 1))
            print(who, info, heard, flush=True)
            score -= max(0, CHILD - info["pitch"]) / 100
            if best is None or score > best[0] + .02:
                best = (score, wavs[0], info)
            if score > .97:
                break
        sf.write(os.path.join(out, who + ".flac"), best[1], sr)
        with open(os.path.join(out, who + ".json"), "w") as f:
            json.dump(best[2], f)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    design(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
