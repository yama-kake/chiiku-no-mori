"""短いアニメのせりふを作る。外につながらない場所で動く。"""
import io, json, os, subprocess, sys, time, urllib.parse, urllib.request, wave
B = "http://127.0.0.1:10101"
def call(p, b=None, post=False):
    r = urllib.request.Request(B + p, data=b if b is not None else (b"" if post else None), headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(r, timeout=180).read()
for _ in range(180):
    try: call("/version"); break
    except OSError: time.sleep(1)
else: sys.exit("起動しない")
sp = {c["name"]: {s["name"]: s["id"] for s in c["styles"]} for c in json.loads(call("/speakers"))}
print(sp)
H = next(v for k, v in sp.items() if "らせつん" in k); N = next(v for k, v in sp.items() if "fumifumi" in k)
J = json.load(open("lines.json", encoding="utf-8")); info = []
for l in J["lines"]:
    k = 0
    if l["who"] == "N": todo = [(t, n, i, sp_) for t in l["t"] for n, i in list(N.items())[:1] for sp_ in l.get("speed", [0.95, 1.0, 1.0, 1.06])]
    else: todo = [(t, n, H[n], sp_) for n in l["s"] for t in l["t"] for sp_ in l.get("speed", [0.98, 1.08])]
    for t, n, i, v in todo:
        q = json.loads(call(f"/audio_query?speaker={i}&text={urllib.parse.quote(t)}", post=True))
        q.update(speedScale=v, prePhonemeLength=0.1, postPhonemeLength=0.15)
        b = call(f"/synthesis?speaker={i}", json.dumps(q).encode()); w = wave.open(io.BytesIO(b)); f = f"{l['id']}_{J['round']}{k:02d}"; k += 1
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "-", "-ac", "1", "-c:a", "libopus", "-b:a", "96k", "-map_metadata", "-1", f"out/{f}.ogg"], input=b, check=True)
        info.append({"f": f, "id": l["id"], "t": t, "style": n, "speed": v, "sec": round(w.getnframes() / w.getframerate(), 2), "kana": "/".join("".join(m["text"] for m in p["moras"]) for p in q["accent_phrases"])})
json.dump(info, open("out/info.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0); print(len(info))
