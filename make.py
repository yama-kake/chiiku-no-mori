"""あいりの声で見本を作る。外につながらない場所で動く。"""
import io, json, math, struct, sys, time, urllib.parse, urllib.request, wave
B = "http://127.0.0.1:10101"
def call(path, body=None, post=False):
    r = urllib.request.Request(B + path, data=body if body is not None else (b"" if post else None), headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(r, timeout=120).read()
for _ in range(180):
    try:
        print("version", call("/version").decode()); break
    except OSError:
        time.sleep(1)
else:
    sys.exit("起動しない")
styles = {s["name"]: s["id"] for c in json.loads(call("/speakers")) for s in c["styles"]}
print(styles)
lines = json.load(open("lines.json", encoding="utf-8"))
for name, style, speed in [("1-hyoujun", "標準", 1.0), ("2-yukkuri", "標準", 0.88), ("3-akarui", "喜び", 0.95)]:
    out = wave.open(f"out/{name}.wav", "wb"); first = True
    for t in lines:
        q = json.loads(call(f"/audio_query?speaker={styles[style]}&text={urllib.parse.quote(t)}", post=True))
        q["speedScale"] = speed
        w = wave.open(io.BytesIO(call(f"/synthesis?speaker={styles[style]}", json.dumps(q).encode())))
        n, rate, d = w.getnframes(), w.getframerate(), w.readframes(w.getnframes())
        if first:
            out.setnchannels(w.getnchannels()); out.setsampwidth(w.getsampwidth()); out.setframerate(rate); first = False
        x = struct.unpack(f"<{len(d) // 2}h", d)
        print(name, f"{n / rate:.2f}s peak {max(map(abs, x)) / 32768:.2f} rms {math.sqrt(sum(v * v for v in x) / len(x)) / 32768:.3f}", q.get("kana"), t)
        out.writeframes(d + b"\0" * (int(rate * 0.7) * 2 * w.getnchannels()))
    out.close()
