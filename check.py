"""作った声を聞き取りAIに聞かせて、原文とくらべる。結果は注釈として出す。"""
import difflib, glob, json, os, re, subprocess, sys

import numpy as np
import pykakasi
from faster_whisper import WhisperModel

I, N = int(sys.argv[1]), int(sys.argv[2])
clips = {}
for f in sorted(glob.glob("voices/*.json")):
    b = open(f[:-5] + ".bin", "rb").read()
    for key, v in json.load(open(f, encoding="utf-8")).items():
        clips[key] = (v["sec"], b[v["at"][0]:sum(v["at"])])
keys = (lambda r: [f"{x}#{n}" for x in r["make"] for n in range(8)] if r.get("cand") else r["check"])(json.load(open("redo.json", encoding="utf-8"))) if os.path.exists("redo.json") else list(clips)
NAME = dict(zip("abcdefghijklmnopqrstuvwxyz", "えー びー しー でぃー いー えふ じー えいち あい じぇい けー える えむ えぬ おー ぴー きゅー あーる えす てぃー ゆー ぶい だぶりゅー えっくす わい ぜっと".split()))
FIX = {"今日": "きょう", "5つ": "いつつ", "4つ": "よっつ", "3つ": "みっつ", "2つ": "ふたつ", "1つ": "ひとつ", "2人": "ふたり", "1人": "ひとり", "1回": "いっかい", "二人": "ふたり", "一人": "ひとり"}
k = pykakasi.kakasi()


def flat(s):
    for a, b in FIX.items():
        s = s.replace(a, b)
    s = re.sub(r"(?<![A-Za-z])[A-Za-z](?![A-Za-z])", lambda m: NAME[m[0].lower()], s)
    s = "".join(x["hira"] for x in k.convert(s))
    s = re.sub(r"[^ぁ-ゖー]", "", s).translate(str.maketrans("をぢづはへ", "おじずわえ"))
    return re.sub(r"ー|(?<=[おこそとのほもよろごぞどぼぽょ])う|(?<=[えけせてねへめれげぜでべぺ])い", "", s)


def pcm(b):
    """前後に少し間を入れる（すぐ始まると、出だしを聞きのがしやすいため）"""
    o = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], input=b, capture_output=True, check=True).stdout
    q = np.zeros(9600, np.float32)
    return np.concatenate([q, np.frombuffer(o, np.float32), q])


m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=4)
bad, n = [], 0
for key in keys[I::N]:
    sec, b = clips[key]
    seg, _ = m.transcribe(pcm(b), language="ja", beam_size=5, condition_on_previous_text=False, without_timestamps=True, vad_filter=False)
    heard = "".join(s.text for s in seg).strip()
    r = difflib.SequenceMatcher(None, flat(key.split("#")[0]), flat(heard)).ratio()
    n += 1
    if r < 0.9 or "#" in key:
        bad.append((round(r, 2), key, heard, sec))
bad.sort()
print(f"::warning title=sum::{I}: {n}個 うたがわしい{len(bad)}個")
for i in range(0, min(len(bad), 225), 25):
    print(f"::notice title=c{i:03d}::" + "%0A".join("|".join(map(str, x)) for x in bad[i:i + 25]))
