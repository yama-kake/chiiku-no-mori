"""作った声を聞き取りAIに聞かせて、原文とくらべる。結果は注釈として出す。"""
import difflib, json, re, subprocess, sys, urllib.request

import numpy as np
import pykakasi
from faster_whisper import WhisperModel
I, base = int(sys.argv[1]), sys.argv[2]
get = lambda p: urllib.request.urlopen(f"{base}/{p}").read()
info, blob = json.loads(get(f"voices/{I}.json")), get(f"voices/{I}.bin")
k = pykakasi.kakasi()
def flat(s):
    s = "".join(x["hira"] for x in k.convert(s))
    s = re.sub(r"[^ぁ-ゖー]", "", s).translate(str.maketrans("をぢづは へ".replace(" ", ""), "おじずわえ"))
    return re.sub(r"ー|(?<=[おこそとのほもよろごぞどぼぽょ])う|(?<=[えけせてねへめれげぜでべぺ])い", "", s)
m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
def pcm(b):
    o = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], input=b, capture_output=True, check=True).stdout
    return np.frombuffer(o, np.float32)
bad = []; n = 0
for key, v in info.items():
    a, l = v["at"]
    seg, _ = m.transcribe(pcm(blob[a:a + l]), language="ja", beam_size=2, condition_on_previous_text=False, without_timestamps=True, initial_prompt="ちいさい こどもに はなす、やさしい にほんごです。")
    heard = "".join(s.text for s in seg)
    r = difflib.SequenceMatcher(None, flat(key), flat(heard)).ratio()
    n += 1
    if r < 0.8: bad.append((round(r, 2), key, heard, v["sec"]))
bad.sort()
print(n, len(bad))
lines = [f"{r}|{a}|{b.strip()}|{s}" for r, a, b, s in bad]
print(f"::warning title=sum::{I}: {n}個 うたがわしい{len(bad)}個")
for i in range(0, min(len(lines), 225), 25):
    print(f"::notice title=c{i:03d}::" + "%0A".join(lines[i:i + 25]))
