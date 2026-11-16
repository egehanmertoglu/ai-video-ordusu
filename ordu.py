#!/usr/bin/env python3
"""AI video ordusu: trend (yt-dlp) -> yaz (Gemini Flash-Lite) -> uret (Gemini Omni Flash). Sadece stdlib, aracı yok."""
import argparse, base64, json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT / "data", ROOT / "out"
API = "https://generativelanguage.googleapis.com/v1beta"
LLM = os.getenv("ORDU_LLM", "gemini-3.5-flash-lite")      # free tier var
VIDEO = os.getenv("ORDU_VIDEO", "gemini-omni-1.2-flash")  # ~$0.10/sn @720p
USD_PER_SEC = {"360p": 0.10, "720p": 0.10, "1080p": 0.10, "4k": 0.10}  # shortcut: upscale ücreti dokümanda ayrı yazmıyor, faturayı kontrol et


def env():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY yok: https://aistudio.google.com/apikey -> ai-video-ordusu/.env")
    return key


def post(path, body, key, timeout=900, method="POST"):
    req = urllib.request.Request(f"{API}/{path}", data=json.dumps(body).encode() if body else None, method=method,
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"API {e.code}: {e.read().decode()[:500]}")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "konu"


# ---------- 1. trend: LLM yok, token yok ----------
def ytdlp():
    y = shutil.which("yt-dlp") or str(Path.home() / ".local/bin/yt-dlp")
    if not Path(y).exists():
        sys.exit("yt-dlp yok: uv tool install yt-dlp")
    return y


def scan(url, n):
    r = subprocess.run([ytdlp(), url, "--flat-playlist", "-I", f"1:{n}", "-j", "--no-warnings"],
                       capture_output=True, text=True, timeout=180)
    rows = []
    for line in r.stdout.splitlines():
        d = json.loads(line)
        rows.append({"views": d.get("view_count") or 0, "title": (d.get("title") or d.get("description") or "")[:120],
                     "url": d.get("url") or d.get("webpage_url"), "src": url})
    return rows


def trend(a):
    rows = scan(f"ytsearch{a.n}:{a.konu} #shorts", a.n)
    for acc in a.tiktok:  # TikTok keyword arama login ister; profil taraması login'siz çalışır
        rows += scan(f"https://www.tiktok.com/@{acc.lstrip('@')}", a.n)
    rows.sort(key=lambda r: r["views"], reverse=True)
    DATA.mkdir(exist_ok=True)
    f = DATA / f"trend_{slug(a.konu)}.json"
    f.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    for r in rows[:10]:
        print(f"{r['views']:>12,} | {r['title'][:70]}")
    print(f"-> {f}")


# ---------- 2. yaz: ucuz LLM promptları yazar ----------
REQ = {"id", "hook", "prompt", "duration", "caption", "hashtags"}


def check_plan(plan):
    vids = plan["videos"]
    assert vids, "boş plan"
    for v in vids:
        assert REQ <= v.keys(), f"eksik alan: {REQ - v.keys()}"
        v["id"], v["duration"] = slug(v["id"]), max(3, min(15, int(v["duration"])))
    return vids


def yaz(a):
    key = env()
    ctx = ""
    tf = DATA / f"trend_{slug(a.konu)}.json"
    if tf.exists():  # sadece en iyi 8 başlık: az token
        ctx = "\nTop performing titles now:\n" + "\n".join(f"- {r['title']} ({r['views']} views)" for r in json.loads(tf.read_text())[:8])
    user = f"Topic: {a.konu}\nNumber of videos: {a.n}\nCaption language: {a.dil}\nNiche/brand notes: {a.notlar}{ctx}"
    r = post(f"models/{LLM}:generateContent", {
        "systemInstruction": {"parts": [{"text": (ROOT / "PROMPT.md").read_text()}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"responseMimeType": "application/json"}}, key, timeout=120)
    vids = check_plan(json.loads(r["candidates"][0]["content"]["parts"][0]["text"]))
    f = DATA / f"plan_{slug(a.konu)}.json"
    f.write_text(json.dumps(vids, ensure_ascii=False, indent=1))
    for v in vids:
        print(f"[{v['id']}] {v['duration']}s | {v['hook']}\n   {v['prompt'][:140]}...")
    print(f"-> {f}  (düzenle, sonra: uret {f.name})")


# ---------- 3. uret: video modeli, para harcar ----------
def video_b64(resp):
    if resp.get("output_video"):
        return resp["output_video"]["data"]
    for st in resp.get("steps", []):
        if st.get("type") == "model_output":
            for c in st.get("content", []):
                if c.get("type") == "video":
                    return c["data"]
    return None


def cost(vids, res):
    return sum(v["duration"] for v in vids) * USD_PER_SEC[res]


def uret(a):
    vids = check_plan({"videos": json.loads(Path(a.plan if "/" in a.plan else DATA / a.plan).read_text())})
    od = OUT / Path(a.plan).stem.removeprefix("plan_")
    todo = [v for v in vids if not (od / f"{v['id']}.mp4").exists()]  # yeniden çalıştırınca tekrar para harcamaz
    usd = cost(todo, a.res)
    print(f"{len(todo)} video, {sum(v['duration'] for v in todo)} sn, tahmini ${usd:.2f} ({VIDEO}, {a.res})")
    if usd > a.max_usd:
        sys.exit(f"bütçe aşımı: ${usd:.2f} > --max-usd {a.max_usd}")
    if not a.onay:
        sys.exit("harcama yok. Onaylıyorsan --onay ekle.")
    key = env()
    od.mkdir(parents=True, exist_ok=True)
    for v in todo:
        t = time.time()
        refs = [Path(a.plan).parent / f for f in v.get("refs", []) if (Path(a.plan).parent / f).exists()]
        # shortcut: inline image alanları (data/mime_type) dokümandan çıkarım, ilk 400'de Files API uri'ye geç
        inp = [{"type": "image", "data": base64.b64encode(f.read_bytes()).decode(),
                "mime_type": "image/png" if f.suffix == ".png" else "image/jpeg"} for f in refs[:6]]
        inp = inp + [{"type": "text", "text": v["prompt"]}] if inp else v["prompt"]
        r = post("interactions", {"model": VIDEO, "input": inp, "response_format": {
            "type": "video", "aspect_ratio": a.oran, "resolution": a.res, "duration": f"{v['duration']}s"}}, key)
        while not video_b64(r) and r.get("status") in ("in_progress", "pending", "queued") and r.get("id"):
            time.sleep(10)  # shortcut: dokümanda örnek senkron; async dönerse id ile yokluyoruz
            r = post(f"interactions/{r['id']}", None, key, method="GET")
        b = video_b64(r)
        if not b:
            print(f"[{v['id']}] video yok: {json.dumps(r)[:300]}")
            continue
        (od / f"{v['id']}.mp4").write_bytes(base64.b64decode(b))
        tags = " ".join(h if h.startswith("#") else "#" + h for h in v["hashtags"])
        (od / f"{v['id']}.txt").write_text(f"{v['caption']}\n\n{tags}\n\n[Paylaşırken platformun 'AI ile oluşturuldu' etiketini aç]\n")
        print(f"[{v['id']}] ok {time.time() - t:.0f}s -> {od / v['id']}.mp4")


def selftest(_):
    doc = {"steps": [{"type": "user_input"}, {"type": "model_output", "content": [{"type": "video", "data": "QUJD"}]}], "status": "completed"}
    assert video_b64(doc) == "QUJD" and video_b64({"steps": []}) is None
    v = check_plan({"videos": [{"id": "A b!", "hook": "h", "prompt": "p", "duration": 40, "caption": "c", "hashtags": ["x"]}]})
    assert v[0]["id"] == "a-b" and v[0]["duration"] == 15 and cost(v, "720p") == 1.5
    print("selftest ok")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(required=True)
    t = s.add_parser("trend"); t.add_argument("konu"); t.add_argument("-n", type=int, default=20)
    t.add_argument("--tiktok", nargs="*", default=[], help="taranacak TikTok hesapları"); t.set_defaults(f=trend)
    y = s.add_parser("yaz"); y.add_argument("konu"); y.add_argument("-n", type=int, default=3)
    y.add_argument("--dil", default="Turkish"); y.add_argument("--notlar", default="-"); y.set_defaults(f=yaz)
    u = s.add_parser("uret"); u.add_argument("plan"); u.add_argument("--onay", action="store_true")
    u.add_argument("--max-usd", type=float, default=5.0); u.add_argument("--res", default="720p", choices=USD_PER_SEC)
    u.add_argument("--oran", default="9:16", choices=["9:16", "16:9"]); u.set_defaults(f=uret)
    s.add_parser("test").set_defaults(f=selftest)
    a = p.parse_args(); a.f(a)
