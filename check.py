"""聞き取りAIに聞かせて、せりふと比べる。"""
import difflib, glob, os, json, re, subprocess
import numpy as np
import pykakasi
from faster_whisper import WhisperModel
D = "out" if os.path.exists("out") else sorted(glob.glob("voices/*"))[-1]
k = pykakasi.kakasi(); J = json.load(open(D + "/info.json", encoding="utf-8"))
def flat(s):
    s = s.replace("18", "十八").replace("%", "パーセント").replace("％", "パーセント").replace("+", "プラス").replace("1冊", "一冊").replace("3年", "三年")
    return re.sub(r"[^ぁ-ゖ]", "", "".join(x["hira"] for x in k.convert(s)))
def pcm(f):
    o = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    z = np.zeros(9600, np.float32)
    return np.concatenate([z, np.frombuffer(o, np.float32), z])
m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=4)
for x in J:
    g, _ = m.transcribe(pcm(f"{D}/{x['f']}.ogg"), language="ja", beam_size=5, condition_on_previous_text=False, vad_filter=False); g = list(g)
    x["heard"] = "".join(s.text for s in g).strip(); x["lp"] = round(sum(s.avg_logprob for s in g) / max(1, len(g)), 2)
    x["r"] = round(difflib.SequenceMatcher(None, flat(x["t"]), flat(x["heard"])).ratio(), 2); print(x["f"], x["r"], x["lp"], x["heard"], flush=True)
json.dump(J, open(D + "/info.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
