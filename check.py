"""聞き取りAIに聞かせて、せりふと比べる。"""
import difflib, json, re
import pykakasi
from faster_whisper import WhisperModel
k = pykakasi.kakasi(); J = json.load(open("out/info.json", encoding="utf-8"))
def flat(s):
    s = s.replace("18", "十八").replace("%", "パーセント").replace("％", "パーセント").replace("+", "プラス").replace("1冊", "一冊").replace("3年", "三年")
    return re.sub(r"[^ぁ-ゖ]", "", "".join(x["hira"] for x in k.convert(s)))
m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=4)
for x in J:
    g, _ = m.transcribe(f"out/{x['f']}.ogg", language="ja", beam_size=5, condition_on_previous_text=False, vad_filter=False); g = list(g)
    x["heard"] = "".join(s.text for s in g).strip(); x["lp"] = round(sum(s.avg_logprob for s in g) / max(1, len(g)), 2)
    x["r"] = round(difflib.SequenceMatcher(None, flat(x["t"]), flat(x["heard"])).ratio(), 2); print(x["f"], x["r"], x["lp"], x["heard"], flush=True)
json.dump(J, open("out/info.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
