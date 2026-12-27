"""アプリのセリフを全部、あいりの声（標準・ゆっくり）で作る。外につながらない場所で動く。"""
import array, io, json, math, os, re, subprocess, sys, time, urllib.parse, urllib.request, wave

B, I, N = "http://127.0.0.1:10101", int(sys.argv[1]), int(sys.argv[2])


def call(path, body=None, post=False):
    r = urllib.request.Request(B + path, data=body if body is not None else (b"" if post else None), headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(r, timeout=120).read()


for _ in range(180):
    try:
        call("/version")
        break
    except OSError:
        time.sleep(1)
else:
    sys.exit("起動しない")
STYLE = next(s["id"] for c in json.loads(call("/speakers")) for s in c["styles"] if s["name"] == "標準")


def query(t):
    return json.loads(call(f"/audio_query?speaker={STYLE}&text={urllib.parse.quote(t)}", post=True))


ROW = {}
for v, cs in {"ア": "アカサタナハマヤラワガザダバパャァ", "イ": "イキシチニヒミリギジビピィ", "ウ": "ウクスツヌフムユルグズブプュゥ", "エ": "エケセテネヘメレゲゼデベペェ", "オ": "オコソトノホモヨロゴゾドボポョォ"}.items():
    ROW.update(dict.fromkeys(cs, v))


def norm(s):
    """読みをくらべる形にそろえる（のばす音・同じ音の字）"""
    s = "".join(chr(ord(c) + 96) if "ぁ" <= c <= "ゖ" else c for c in s)
    s = re.sub(r"[^ァ-ヴー]", "", s).translate(str.maketrans("ヲヂヅ", "オジズ"))
    o = ""
    for c in s:
        v = ROW.get(o[-1]) if o else None
        o += v if v and (c == "ー" or (c == "ウ" and v == "オ") or (c == "イ" and v == "エ")) else c
    return o


def said(q):
    return norm("".join(m["text"] for p in q["accent_phrases"] for m in p["moras"]))


def want(kana):
    """は・へ は、言葉のさいごにあるとき わ・え と読む"""
    ws = re.split(r" |(?<=、)", kana.replace("こんにちは", "こんにちわ"))
    return norm("".join(re.sub(r"へ(?=[、。！？]*$)", "え", re.sub(r"は(?=[、。！？]*$)", "わ", w)) for w in ws))


def trim(d, rate):
    x = array.array("h", d)
    w = rate // 100
    loud = [i for i in range(0, len(x) - w, w) if math.sqrt(sum(v * v for v in x[i:i + w]) / w) > 130]
    return x[max(0, loud[0] - w * 8):min(len(x), loud[-1] + w * 9)] if loud else x


lines = list(json.load(open("lines.json", encoding="utf-8")).items())
redo, name = None, f"{I}"
if os.path.exists("redo.json"):
    redo = json.load(open("redo.json", encoding="utf-8"))
    lines, name = [x for x in lines if x[0] in redo["make"]], f"{'c' if redo.get('cand') else 'r'}{redo['round']:02d}-{I}"
lines = lines[I::N]
info, blob = {}, b""
# 候補を作るときは、書き方と速さを少しずつ変えて8通り作り、名前のうしろに #番号 を付ける
cands = []
for key, l in lines:
    if not (redo and redo.get("cand")):
        cands.append((key, l, 0.88))
        continue
    base, kana = l["text"].rstrip("、。"), l.get("kana", l["text"]).rstrip("、。")
    tail, bang = ("" if re.search(r"[！？]$", base) else "。"), "！"
    if "kana" not in l:  # 日付は、うしろに言葉が続く読み方にする
        tail = bang = "、"
    for n, (t, speed) in enumerate([(base + tail, 0.88), (base + tail, 0.88), (base + tail, 0.82), (kana.replace(" ", "") + tail, 0.88), (kana.replace(" ", "") + tail, 0.82), (base + bang, 0.88), (base + bang, 0.82), (kana.replace(" ", "、") + tail, 0.88)]):
        cands.append((f"{key}#{n}", {"text": t, **({"kana": l["kana"]} if "kana" in l else {})}, speed))
for key, l, speed in cands:
    q, ok, use = query(l["text"]), True, "text"
    if "kana" in l and said(q) != want(l["kana"]):
        q2 = query(l["kana"].replace(" ", ""))
        if said(q2) == want(l["kana"]):
            q, use = q2, "kana"
        else:
            ok = False
    q["speedScale"] = speed
    for _ in range(3):  # 短すぎる・小さすぎるものは作り直す
        w = wave.open(io.BytesIO(call(f"/synthesis?speaker={STYLE}", json.dumps(q).encode())))
        rate = w.getframerate()
        assert w.getnchannels() == 1
        x = trim(w.readframes(w.getnframes()), rate)
        peak = max(map(abs, x), default=0) / 32768
        if peak > 0.1 and 0.05 < len(x) / rate / max(1, len(said(q))) < 0.6:
            break
    # 大きさをそろえる
    p = sorted((sum(v * v for v in x[i:i + 480]) / 480 for i in range(0, max(1, len(x) - 480), 480)), reverse=True)
    p = p[:max(1, len(p) // 2)]
    rms = math.sqrt(sum(p) / len(p)) / 32768
    g = min(0.16 / max(rms, 1e-4), 0.89 / max(peak, 1e-4))
    pcm = array.array("h", (int(v * g) for v in x)).tobytes()
    cmd = ["ffmpeg", "-loglevel", "error", "-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", "-", "-c:a", "libopus", "-b:a", "24k", "-application", "voip", "-map_metadata", "-1", "-f", "ogg", "-"]
    o = subprocess.run(cmd, input=pcm, capture_output=True, check=True).stdout
    info[key] = {"at": [len(blob), len(o)], "sec": round(len(x) / rate, 2), "peak": round(peak * g, 2), "rms": round(rms * g, 3), "say": said(q), "ok": ok, "use": use}
    if not ok:
        info[key]["want"] = want(l["kana"])
    blob += o
json.dump(info, open(f"out/{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
open(f"out/{name}.bin", "wb").write(blob)
print(len(info), len(blob), "読みがちがう", sum(not v["ok"] for v in info.values()))
