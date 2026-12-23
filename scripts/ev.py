#!/usr/bin/env python3
"""Editor de vídeos: transcribe, corta silencios, monta gráficos con la hoja de estilo y exporta.
Solo usa la biblioteca estándar de Python (3.9+). Necesita ffmpeg, whisper, node y HyperFrames.
Ayuda: python3 ev.py --help"""
import argparse, array, glob, hashlib, html, json, math, os, re, shutil, subprocess, sys, tempfile, unicodedata, webbrowser, zipfile

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8")
    except Exception: pass

CASA = os.path.expanduser("~")
DATOS = os.environ.get("EDITOR_VIDEOS_DIR") or os.path.join(CASA, "Editor de vídeos")
ESTILOS = os.path.join(DATOS, "estilos")
FUENTES = ["Inter", "Montserrat", "Outfit", "Nunito", "Oswald", "League Gothic", "Archivo Black", "EB Garamond",
           "Playfair Display", "Roboto", "Open Sans", "Lato", "Poppins"]
ESTILO_BASE = {
    "nombre": "", "confirmado": False,
    "colores": {"fondo": "#14181F", "texto": "#FFFFFF", "acento": "#F2B84B", "boton": "#F2B84B", "texto_boton": "#14181F"},
    "letra": {"titulos": "Montserrat", "peso_titulos": 800, "textos": "Montserrat", "mayusculas_titulos": False},
    "subtitulos": {"modo": "dinamico", "mayusculas": False, "tamano": 64, "altura": 0.66, "palabra_activa": "acento"},
    "tarjetas": {"caja": True, "radio": 32, "opacidad": 0.9},
    "movimiento": {"zooms": True},
    "sonido": {"toques": True, "volumen_toques": 0.12, "musica_lu_por_debajo": 28},
    "instagram": "", "referencias": [], "notas": ""}


def morir(m): sys.exit("ERROR: " + m)
def leer(p):
    with open(p, encoding="utf-8") as f: return json.load(f)
def guardar(p, d):
    with open(p, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=2)
def escribir(p, t):
    with open(p, "w", encoding="utf-8") as f: f.write(t)
def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or morir("nombre vacío")
def nucleo(t): return re.sub(r"[^\w]", "", t.lower())
def esc(t): return html.escape(str(t))


# ---------- programas ----------
def buscar_whisper():
    w = shutil.which("whisper")
    if w: return [w]
    for p in glob.glob(CASA + "/Library/Python/*/bin/whisper") + glob.glob(CASA + "/.local/bin/whisper"):
        return [p]
    r = subprocess.run([sys.executable, "-c", "import whisper"], capture_output=True)
    return [sys.executable, "-m", "whisper"] if r.returncode == 0 else None

def raices_skills():
    return [os.path.join(CASA, ".claude", "skills"), os.path.join(CASA, ".agents", "skills")] + \
        sorted(glob.glob(os.path.join(CASA, ".claude", "plugins", "cache", "*", "hyperframes", "*", "skills")), reverse=True)

def buscar_hf():
    for r in raices_skills():
        p = os.path.join(r, "hyperframes", "scripts", "plugin-cli.mjs")
        if os.path.exists(p) and shutil.which("node"): return [shutil.which("node"), p]
    return None

def buscar_sonido(n):
    for r in raices_skills():
        p = os.path.join(r, "media-use", "audio", "assets", "sfx", n + ".mp3")
        if os.path.exists(p): return p

def ff(*a):
    r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *map(str, a)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: morir("ffmpeg: " + r.stderr[-1500:])

def sonda(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f], capture_output=True, text=True, encoding="utf-8")
    if r.returncode: morir("no puedo leer " + f)
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    o = {"dur": float(d["format"].get("duration", 0)), "audio": bool(a)}
    if v:
        rot = next((abs(int(x["rotation"])) for x in v.get("side_data_list", []) if "rotation" in x), 0)
        w, h = v["width"], v["height"]
        o.update(w=h if rot in (90, 270) else w, h=w if rot in (90, 270) else h,
                 hdr=v.get("color_transfer") in ("arib-std-b67", "smpte2084"))
    return o

def lufs(f):
    t = subprocess.run(["ffmpeg", "-nostdin", "-nostats", "-i", f, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    i, p = re.findall(r"I:\s+(-?[\d.]+|-?inf) LUFS", t), re.findall(r"Peak:\s+(-?[\d.]+|-?inf) dBFS", t)
    if not i: morir("no puedo medir el volumen de " + f)
    return float(i[-1]), float(p[-1]) if p else 0.0

def cmd_revisar_equipo(a):
    ok = True
    def linea(n, v, como=""):
        nonlocal ok
        print(("OK     " if v else "FALTA  ") + n + ("" if v else "  -> " + como)); ok = ok and bool(v)
    mac = sys.platform == "darwin"
    linea("ffmpeg", shutil.which("ffmpeg") and shutil.which("ffprobe"), "brew install ffmpeg" if mac else "winget install Gyan.FFmpeg")
    linea("node", shutil.which("node"), "brew install node" if mac else "winget install OpenJS.NodeJS.LTS")
    linea("whisper", buscar_whisper(), "python3 -m pip install --user openai-whisper" if mac else "py -m pip install openai-whisper")
    linea("HyperFrames", buscar_hf(), "npx hyperframes skills update")
    libre = shutil.disk_usage(CASA).free / 1e9
    linea(f"espacio libre ({libre:.0f} GB)", libre > 15, "libera al menos 15 GB")
    print("Estilos guardados en:", ESTILOS)
    sys.exit(0 if ok else 1)


# ---------- hojas de estilo ----------
def dir_estilo(n): return os.path.join(ESTILOS, slug(n))
def cargar_estilo(n):
    p = os.path.join(dir_estilo(n), "estilo.json")
    if not os.path.exists(p): morir(f"no existe el estilo «{n}». Los que hay: " + (", ".join(lista_estilos()) or "ninguno"))
    d, o = json.loads(json.dumps(ESTILO_BASE)), leer(p)
    for k, v in o.items():
        if isinstance(v, dict) and isinstance(d.get(k), dict): d[k].update(v)
        else: d[k] = v
    for k, v in d["colores"].items():
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", v): morir(f"color «{k}» no válido: {v} (usa #RRGGBB)")
    for k in ("titulos", "textos"):
        if d["letra"][k] not in FUENTES: morir(f"letra «{d['letra'][k]}» no disponible. Usa una de: " + ", ".join(FUENTES))
    if d["subtitulos"]["modo"] not in ("dinamico", "minimal", "ninguno"): morir("subtitulos.modo: dinamico, minimal o ninguno")
    return d
def lista_estilos(): return sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(ESTILOS, "*", "estilo.json")))

def cmd_estilos(a):
    L = lista_estilos()
    if not L: print("Todavía no hay ningún estilo guardado."); return
    for n in L:
        e = leer(os.path.join(ESTILOS, n, "estilo.json"))
        print(f"{e.get('nombre') or n}  [{'confirmado' if e.get('confirmado') else 'SIN CONFIRMAR'}]  {os.path.join(ESTILOS, n)}")

def cmd_estilo_nuevo(a):
    d = dir_estilo(a.nombre); p = os.path.join(d, "estilo.json")
    if os.path.exists(p): morir("ya existe ese estilo: " + p)
    os.makedirs(d, exist_ok=True)
    guardar(p, {**ESTILO_BASE, "nombre": a.nombre})
    escribir(os.path.join(d, "correcciones.md"), f"# Correcciones de {a.nombre}\n\nLo que la persona ha pedido cambiar. Se lee antes de cada edición.\n")
    print("Creado:", p); print("Letras disponibles:", ", ".join(FUENTES))

def cmd_estilo_confirmar(a):
    e = cargar_estilo(a.nombre); d = dir_estilo(a.nombre)
    if not os.path.exists(os.path.join(d, "hoja-de-estilo.png")): morir("genera antes la muestra con estilo-muestra")
    e["confirmado"] = True; guardar(os.path.join(d, "estilo.json"), e); print("Estilo confirmado:", e["nombre"])

def cmd_estilo_muestra(a):
    e = cargar_estilo(a.nombre); d = dir_estilo(a.nombre)
    W, H = (1920, 1080) if a.horizontal else (1080, 1920)
    with tempfile.TemporaryDirectory(prefix="estilo-") as T:
        os.makedirs(T + "/m/assets")
        if a.video:
            ff("-ss", a.segundo, "-i", a.video, "-frames:v", 1, "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", T + "/f.png")
        else:
            ff("-f", "lavfi", "-i", f"gradients=s={W}x{H}:c0=0x6d6a66:c1=0x2f3338:x0=0:y0=0:x1={W}:y1={H}:d=1", "-frames:v", 1, T + "/f.png")
        ff("-loop", 1, "-i", T + "/f.png", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", 12, "-r", 30, "-pix_fmt", "yuv420p", "-c:v", "libx264", "-c:a", "aac", T + "/m/assets/footage.mp4")
        ws = []
        for i, frase in enumerate(["Así se verán los subtítulos", "con la palabra que suena", "marcada en tu color", "Escríbeme ahora mismo"]):
            for j, w in enumerate(frase.split()): ws.append({"word": w, "start": i * 3 + 0.4 + j * 0.45, "end": i * 3 + 0.8 + j * 0.45})
        guardar(T + "/m/palabras.json", ws)
        guardar(T + "/m/plan.json", {"estilo": a.nombre, "escenas": [
            {"tipo": "titulo", "inicio": 0, "fin": 2.9, "texto": "Un titular con la *idea clave*"},
            {"tipo": "lista", "inicio": 3, "fin": 5.9, "titulo": "Una lista", "puntos": [{"texto": "Primer punto"}, {"texto": "Segundo punto"}, {"texto": "Tercer punto"}]},
            {"tipo": "dato", "inicio": 6, "fin": 8.9, "numero": "87 %", "texto": "un dato importante"},
            {"tipo": "cta", "inicio": 9, "fin": 11.9, "texto": "Comenta la palabra", "boton": "QUIERO"}]})
        montar(T + "/m", e); revisar_montaje(T + "/m")
        fotos = capturas(T + "/m", [1.9, 4.9, 7.9, 10.9], T + "/s")
        os.makedirs(T + "/h/assets"); 
        for i, f in enumerate(fotos): shutil.copy(f, T + f"/h/assets/{i}.png")
        c, l = e["colores"], e["letra"]
        cw = 420 if not a.horizontal else 860; ch = cw * H // W
        SW, SH = 1920, 420 + (ch if not a.horizontal else ch * 2 + 40) + 70
        sw = "".join(f'<div style="text-align:center"><div style="width:120px;height:90px;border-radius:16px;background:{v};border:2px solid #ccc"></div><div style="font-size:22px;margin-top:8px">{esc(k.replace("_", " "))}</div><div style="font-size:20px;color:#555">{v}</div></div>' for k, v in c.items())
        im = "".join(f'<img id="im{i}" src="assets/{i}.png" style="width:{cw}px;height:{ch}px;border-radius:20px">' for i in range(4))
        proyecto_hf(T + "/h", "hoja")
        escribir(T + "/h/index.html", f"""<!doctype html><html lang="es"><head><meta charset="UTF-8"><script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>*{{margin:0;padding:0;box-sizing:border-box}}html,body,#root{{width:{SW}px;height:{SH}px;overflow:hidden;background:#fff;color:#1b1b1b;font-family:'Inter'}}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="1" data-width="{SW}" data-height="{SH}">
<div style="position:absolute;left:70px;top:55px;width:760px"><div style="font-size:26px;color:#555">Hoja de estilo</div>
<div style="font-family:'{l['titulos']}';font-weight:{l['peso_titulos']};font-size:64px;line-height:1.1">{esc(e['nombre'])}</div>
<div style="font-size:28px;margin-top:18px">Titulares: <b>{l['titulos']}</b></div><div style="font-size:28px;margin-top:6px">Textos: <b>{l['textos']}</b></div>
<div style="font-size:28px;margin-top:6px">Subtítulos: <b>{ {'dinamico':'dinámicos','minimal':'minimalistas','ninguno':'sin subtítulos'}[e['subtitulos']['modo']] }</b></div></div>
<div style="position:absolute;right:70px;top:110px;display:flex;gap:34px">{sw}</div>
<div style="position:absolute;left:70px;top:380px;width:1780px;display:flex;flex-wrap:wrap;justify-content:space-between;row-gap:40px">{im}</div></div>
<script>window.__timelines=window.__timelines||{{}};window.__timelines["main"]=gsap.timeline({{paused:true}});</script></body></html>""")
        shutil.copy(capturas(T + "/h", [0.5], T + "/hs")[0], os.path.join(d, "hoja-de-estilo.png"))
    e["confirmado"] = False; guardar(os.path.join(d, "estilo.json"), e)
    print("Muestra:", os.path.join(d, "hoja-de-estilo.png")); print("Enséñala y pide que la confirmen antes de editar.")


# ---------- transcripción y cortes ----------
def cmd_transcribir(a):
    w = buscar_whisper() or morir("falta whisper (python ev.py revisar-equipo)")
    if not sonda(a.video)["audio"]: morir("el vídeo no tiene sonido")
    os.makedirs(a.proyecto, exist_ok=True); wav = os.path.join(a.proyecto, "voz_original.wav")
    ff("-i", a.video, "-vn", "-ac", 1, "-ar", 16000, "-af", "highpass=f=75,loudnorm=I=-16:TP=-1.5:LRA=7,aresample=16000", wav)
    r = subprocess.run(w + [wav, "--model", a.modelo, "--language", a.idioma, "--word_timestamps", "True", "--condition_on_previous_text", "False",
                            "--output_format", "json", "--output_dir", a.proyecto, "--fp16", "False"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    j = os.path.join(a.proyecto, "voz_original.json")
    if r.returncode or not os.path.exists(j): morir("whisper: " + r.stderr[-1500:])
    ws = [{"word": x["word"].strip(), "start": round(x["start"], 3), "end": round(x["end"], 3)} for s in leer(j)["segments"] for x in s.get("words", [])]
    if not ws: morir("no se ha entendido ninguna palabra")
    guardar(os.path.join(a.proyecto, "transcripcion.json"), ws); escribir(os.path.join(a.proyecto, "transcripcion.txt"), texto(ws))
    print(texto(ws)); print(f"{len(ws)} palabras. Corrige errores en transcripcion.json antes de cortar.")

def texto(ws):
    o = ""
    for i, w in enumerate(ws):
        if i == 0 or ws[i - 1]["word"][-1:] in ".?!": o += ("\n" if i else "") + f"[{w['start']:.1f}] "
        o += w["word"] + " "
    return o + "\n"

def tramos_voz(wav, hueco):
    x = array.array("h", subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", wav, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout)
    if sys.byteorder == "big": x.byteswap()
    E = [20 * math.log10(math.sqrt(sum(v * v for v in x[i:i + 80]) / 80) / 32768 + 1e-7) for i in range(0, len(x) - 80, 80)]
    o = sorted(E); alto, bajo = o[int(len(o) * .85)], o[int(len(o) * .05)]
    umbral = max(alto - 26, min(bajo + 8, alto - 14)); seg = []
    for i, e in enumerate(E):
        if e > umbral:
            t = i * .01
            if seg and t - seg[-1][1] < hueco: seg[-1][1] = t + .01
            else: seg.append([t, t + .01])
    return seg, len(E) * .01

def rango(t):
    m = re.fullmatch(r"([\d.]+)-([\d.]+)", t)
    if not m or float(m[1]) >= float(m[2]): raise argparse.ArgumentTypeError("usa inicio-fin en segundos, por ejemplo 12.5-18")
    return float(m[1]), float(m[2])

def cmd_cortar(a):
    P = a.proyecto; ws = leer(os.path.join(P, "transcripcion.json")); info = sonda(a.video)
    dentro = lambda t: any(p <= t < q for p, q in a.quitar)
    if a.sin_cortes: K, dudas = [[0, info["dur"]]], []
    else:
        seg, _ = tramos_voz(os.path.join(P, "voz_original.wav"), a.hueco)
        hay = lambda p, q: any(w["start"] < q + .15 and w["end"] > p - .15 for w in ws)
        dudas = [s for s in seg if not hay(*s) and s[1] - s[0] >= .5 and not dentro(s[0])]
        seg = [s for s in seg if hay(*s) or s in dudas]; K = []
        for i, (p, q) in enumerate(seg):
            pv = seg[i - 1][1] if i else p - 1; nx = seg[i + 1][0] if i + 1 < len(seg) else q + 1
            ult = [w for w in ws if w["start"] < q]; fin = ult and ult[-1]["word"][-1:] in ".?!"
            p, q = max(0, p - min(.08, (p - pv) / 2)), min(info["dur"], q + min(.28 if fin else .14, (nx - q) / 2))
            if K and p <= K[-1][1] + .1: K[-1][1] = q
            else: K.append([p, q])
    for x, y in a.quitar:
        N = []
        for p, q in K:
            if y <= p or x >= q: N.append([p, q]); continue
            if x > p: N.append([p, x])
            if y < q: N.append([y, q])
        K = N
    K = [[round(p * 30) / 30, round(q * 30) / 30] for p, q in K]; K = [k for k in K if k[1] - k[0] > .06]
    if not K: morir("no queda nada de vídeo")
    M, off = [], 0.0
    for p, q in K: M.append((p, q, off)); off += q - p
    def mapa(t):
        for p, q, o in M:
            if t < p: return o
            if t <= q: return o + t - p
        return off
    out = [{"word": w["word"], "start": round(mapa(w["start"]), 3), "end": round(max(mapa(w["end"]), mapa(w["start"]) + .05), 3)}
           for w in ws if not dentro((w["start"] + w["end"]) / 2)]
    guardar(os.path.join(P, "palabras.json"), out); escribir(os.path.join(P, "texto.txt"), texto(out)); guardar(os.path.join(P, "tramos.json"), K)
    os.makedirs(os.path.join(P, "assets"), exist_ok=True)
    W, H = (1920, 1080) if info["w"] > info["h"] else (1080, 1920)
    vf = "fps=30,select='" + "+".join(f"between(t,{p:.4f},{q - .017:.4f})" for p, q in K) + "',setpts=N/30/TB,"
    if info["hdr"]:
        if " zscale " in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout:
            vf += "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,"
        else: print("AVISO: el vídeo es HDR y este ffmpeg no lo convierte bien; revisa los colores.")
    vf += f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1" + ("," + a.filtro if a.filtro else "") + ",format=yuv420p"
    g = f"[0:v]{vf}[v];" + "".join(f"[0:a]atrim={p:.4f}:{q:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={q - p - .015:.4f}:d=0.015[a{i}];" for i, (p, q) in enumerate(K))
    g += "".join(f"[a{i}]" for i in range(len(K))) + f"concat=n={len(K)}:v=0:a=1,highpass=f=75,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=160,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000[a]"
    fg = os.path.join(P, "corte.txt"); escribir(fg, g)
    base = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", a.video]
    fin = ["-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-g", "30", "-r", "30", "-c:a", "aac", "-b:a", "256k", os.path.join(P, "assets", "footage.mp4")]
    r = subprocess.run(base + ["-filter_complex_script", fg] + fin, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode and "nrecognized option" in r.stderr: r = subprocess.run(base + ["-/filter_complex", fg] + fin, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: morir("ffmpeg: " + r.stderr[-1500:])
    print(texto(out)); print(f"De {info['dur']:.1f} s a {off:.1f} s, {len(K)} tramos.")
    for p, q in dudas: print(f"REVISAR: suena algo sin transcribir en {p:.1f}-{q:.1f} del original (se ha conservado).")


# ---------- montaje ----------
def proyecto_hf(P, nombre):
    guardar(os.path.join(P, "hyperframes.json"), {"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json", "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"}})
    guardar(os.path.join(P, "meta.json"), {"id": slug(nombre), "name": nombre})

def rgba(c, o): return f"rgba({int(c[1:3], 16)},{int(c[3:5], 16)},{int(c[5:7], 16)},{o})"
def marca(t, e):  # *texto* = destacado en el color de acento
    return re.sub(r"\*(.+?)\*", rf'<span style="color:{e["colores"]["acento"]}">\1</span>', esc(t)).replace("\n", "<br>")
def ajusta(t, base, ancho):  # cuerpo de letra que cabe: ninguna palabra más ancha que la caja, y unas 4 líneas
    t = t.replace("*", ""); larga = max([len(x) for x in t.split()] or [1])
    return int(max(30, min(base, ancho / (larga * .68), math.sqrt(ancho * base * 4.4 / (max(len(t), 1) * .62)))))

def archivo_escena(P, cid, cuerpo, js, V):
    escribir(os.path.join(P, "compositions", cid + ".html"), f"""<template>
  <style>#root {{ position:absolute; inset:0; }}</style>
  <div id="root" data-composition-id="{cid}" data-width="{V[0]}" data-height="{V[1]}">
{cuerpo}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{js}
    window.__timelines["{cid}"] = tl;
  </script>
</template>""")

def alto_sub(e, V):  # en horizontal los subtítulos van siempre abajo, para dejar sitio a las tarjetas
    return int(V[1] * (e["subtitulos"]["altura"] if V[1] > V[0] else max(.82, e["subtitulos"]["altura"])))

def subtitulos(P, ws, e, V, dur, saltos, partidas=()):
    s, c, l = e["subtitulos"], e["colores"], e["letra"]
    if s["modo"] == "ninguno": return False
    mini = s["modo"] == "minimal"; tam = s["tamano"]; ancho = V[0] - (280 if V[1] > V[0] else 500)
    maxc = max(10, int(ancho / (tam * .62))); maxp = 6 if mini or V[0] > V[1] else 4
    G, cur = [], []
    for w in ws:
        if any(p <= w["start"] < q for p, q in saltos):
            if cur: G.append(cur)
            cur = []; continue
        if cur and (w["start"] - cur[-1]["end"] > .35 or len(cur) >= maxp or sum(len(x["word"]) + 1 for x in cur) + len(w["word"]) > maxc or cur[-1]["word"][-1:] in ".,?!:;"):
            G.append(cur); cur = []
        cur.append(w)
    if cur: G.append(cur)
    for g, sg in zip(G, G[1:]):   # que no quede una palabra suelta
        if len(sg) == 1 and len(g) > 2 and g[-1]["word"][-1:] not in ".,?!:;" and sg[0]["start"] - g[-1]["end"] <= .35: sg.insert(0, g.pop())
    H, J = [], []
    for i, g in enumerate(G):
        a = max(0, g[0]["start"] - .05); sig = G[i + 1][0]["start"] - .05 if i + 1 < len(G) else dur
        b = max(a + .1, min(g[-1]["end"] + .3, sig - .01, dur - .02)); sp = []
        for j, w in enumerate(g):
            t = w["word"].upper() if s["mayusculas"] else w["word"]
            sp.append(f'<span id="p{i}_{j}" style="display:inline-block;margin:0 .13em">{esc(t)}</span>')
            if mini: J.append(f'tl.fromTo("#p{i}_{j}",{{opacity:0}},{{opacity:1,duration:.1}},{max(a, w["start"] - .04):.2f});')
            elif s["palabra_activa"] in c:
                J.append(f'tl.set("#p{i}_{j}",{{color:"{c[s["palabra_activa"]]}"}},{w["start"]:.2f});')
                if j + 1 < len(g): J.append(f'tl.set("#p{i}_{j}",{{color:"#ffffff"}},{g[j + 1]["start"]:.2f});')
        izq, an, top = (V[0] - ancho) // 2, ancho, alto_sub(e, V)
        if any(p <= g[0]["start"] + .1 < q for p, q in partidas):   # pantalla dividida: junto a la persona y sin taparle la cara
            if V[1] > V[0]: top = int(V[1] * .44) + 24
            else: izq, an = 50, int(V[0] * .54) - 100
        H.append(f'<div id="g{i}" style="position:absolute;left:{izq}px;width:{an}px;top:{top}px;text-align:center;opacity:0">{"".join(sp)}</div>')
        J.append(f'tl.set("#g{i}",{{opacity:1}},{a:.2f});tl.set("#g{i}",{{opacity:0}},{b:.2f});')
    borde = "text-shadow:0 2px 10px rgba(0,0,0,.65),0 1px 3px rgba(0,0,0,.6)" if mini else "-webkit-text-stroke:6px rgba(0,0,0,.75);paint-order:stroke fill;text-shadow:0 5px 16px rgba(0,0,0,.5)"
    archivo_escena(P, "subtitulos", f'<div style="position:absolute;inset:0;color:#fff;font-family:\'{l["textos"]}\';font-weight:{600 if mini else 800};font-size:{tam}px;line-height:1.15;{borde}">' + "\n".join(H) + "</div>", "\n".join(J), V)
    return True

def escena(i, x, e, V):
    cid, c, l, T = f"e{i:02d}", e["colores"], e["letra"], e["tarjetas"]
    ver = V[1] > V[0]; dur = x["fin"] - x["inicio"]; tipo = x["tipo"]
    izq, ancho = (70, 850) if ver else (100, 760)
    panel = bool(x.get("panel")); caja = T["caja"] or panel or tipo in ("lista", "cta")
    if panel: izq, ancho = (70, V[0] - 140) if ver else (int(V[0] * .54) + 30, V[0] - int(V[0] * .54) - 60)
    ct = c["texto"] if caja else "#FFFFFF"; pad = 44 if caja else 0; dentro = ancho - pad * 2 - (0 if not caja else 4)
    tit = f"font-family:'{l['titulos']}';font-weight:{l['peso_titulos']};line-height:1.12;" + ("text-transform:uppercase;" if l["mayusculas_titulos"] else "")
    sombra = "" if caja else "text-shadow:0 4px 22px rgba(0,0,0,.75),0 2px 5px rgba(0,0,0,.6);"
    pos = x.get("posicion", "arriba" if ver else "centro")
    y0 = 250 if ver else 80; y1 = alto_sub(e, V) - 40   # zona libre por encima de los subtítulos
    Y = {"arriba": "flex-start", "centro": "center", "abajo": "flex-end"}.get(pos)
    if not Y: morir(f"escena {i}: posicion debe ser arriba, centro o abajo")
    if panel: y0, y1, Y = (170, int(V[1] * .44) - 20, "center") if ver else (60, V[1] - 60, "center")
    rel = lambda t: max(0.0, t - x["inicio"]) if t is not None else None
    js = f'tl.fromTo("#{cid}_c",{{opacity:0,y:26}},{{opacity:1,y:0,force3D:false,duration:.35,ease:"power3.out"}},0);\n'
    def entra(sel, t): return f'tl.fromTo("{sel}",{{opacity:0,y:16}},{{opacity:1,y:0,force3D:false,duration:.3,ease:"power3.out"}},{t:.2f});\n'
    def tam(t, b): return ajusta(t.upper() if l["mayusculas_titulos"] else t, b, dentro)
    toques = [x["inicio"]]
    if tipo == "titulo":
        k = f'<div style="{tit}{sombra}font-size:{tam(x["texto"], x.get("tamano", 92))}px">{marca(x["texto"], e)}</div>'
        if x.get("nota"): k += f'<div style="font-size:36px;font-weight:600;margin-top:18px;{sombra}">{marca(x["nota"], e)}</div>'
    elif tipo == "dato":
        k = f'<div style="{tit}{sombra}color:{c["acento"]};font-size:{ajusta(x["numero"], 190, dentro * 1.1)}px;line-height:1">{esc(x["numero"])}</div><div style="font-size:46px;font-weight:700;margin-top:14px;line-height:1.2;{sombra}">{marca(x["texto"], e)}</div>'
    elif tipo == "lista":
        k = f'<div style="{tit}font-size:{tam(x["titulo"], 64)}px;margin-bottom:22px">{marca(x["titulo"], e)}</div>' if x.get("titulo") else ""
        n = len(x["puntos"])
        for j, q in enumerate(x["puntos"]):
            q = {"texto": q} if isinstance(q, str) else q; t = rel(q.get("t")); t = .3 + j * min(.5, dur * .5 / n) if t is None else t
            if t > dur - .3: morir(f"escena {i}: el punto «{q['texto']}» entra cuando la tarjeta ya se va")
            k += f'<div id="{cid}_p{j}" style="display:flex;gap:20px;align-items:center;margin-top:16px;font-size:44px;font-weight:700;line-height:1.2"><span style="flex:none;width:18px;height:18px;border-radius:50%;background:{c["acento"]}"></span><span>{marca(q["texto"], e)}</span></div>'
            js += entra(f"#{cid}_p{j}", t)
            if q.get("t") is not None: toques.append(q["t"])
    elif tipo == "cta":
        tb = rel(x.get("t_boton")); tb = .35 if tb is None else tb
        k = f'<div style="{tit}font-size:{tam(x["texto"], 60)}px">{marca(x["texto"], e)}</div><div id="{cid}_b" style="display:inline-block;margin-top:26px;padding:22px 46px;border-radius:999px;background:{c["boton"]};color:{c["texto_boton"]};font-weight:800;font-size:{ajusta(x["boton"], 60, dentro - 92)}px">{esc(x["boton"])}</div>'
        js += entra(f"#{cid}_b", tb) + f'tl.to("#{cid}_b",{{scale:1.05,force3D:false,duration:.3,yoyo:true,repeat:1,ease:"sine.inOut"}},{tb + .5:.2f});\n'
    elif tipo == "seguir":
        ig = (x.get("instagram") or e["instagram"]).lstrip("@") or morir("falta el usuario de Instagram en el estilo"); tb = rel(x.get("t_boton")); tb = .8 if tb is None else tb
        k = f'<div style="display:flex;align-items:center;justify-content:space-between;gap:20px"><div style="font-weight:800;font-size:{ajusta(ig, 48, dentro - 300)}px">@{esc(ig)}</div><div style="flex:none;padding:16px 34px;border-radius:16px;background:#0095F6;color:#fff;font-weight:700;font-size:38px"><span id="{cid}_s">Seguir</span></div></div>'
        caja = True; js += f'tl.set("#{cid}_s",{{textContent:"Siguiendo"}},{tb:.2f});\n'
    else: morir(f"escena {i}: tipo «{tipo}» desconocido")
    fondo = f"padding:{pad}px;" if panel else f"background:{rgba(c['fondo'], T['opacidad'])};border-radius:{T['radio']}px;padding:{pad or 40}px;box-shadow:0 18px 50px rgba(0,0,0,.35);" if caja else ""
    centro = "text-align:center;" if tipo in ("dato", "cta") or (ver and tipo == "titulo") else ""
    cuerpo = f'<div style="position:absolute;left:{izq}px;width:{ancho}px;top:{y0}px;height:{y1 - y0}px;display:flex;align-items:{Y}"><div id="{cid}_c" style="width:100%;font-family:\'{l["textos"]}\';color:{ct if caja else "#FFFFFF"};{centro}{fondo}">{k}</div></div>'
    if panel:
        zona = f"left:0;top:0;width:{V[0]}px;height:{int(V[1] * .44)}px" if ver else f"left:{int(V[0] * .54)}px;top:0;width:{V[0] - int(V[0] * .54)}px;height:{V[1]}px"
        cuerpo = f'<div style="position:absolute;{zona};background:{c["fondo"]}"></div>' + cuerpo
    js += f'tl.to("#{cid}_c",{{opacity:0,duration:.18,ease:"power2.in"}},{dur - .2:.2f});'
    return cid, cuerpo, js, toques

def montar(P, e):
    plan, ws = leer(os.path.join(P, "plan.json")), leer(os.path.join(P, "palabras.json"))
    info = sonda(os.path.join(P, "assets", "footage.mp4")); V = (info["w"], info["h"]); dur = round(info["dur"] - .04, 2); ver = V[1] > V[0]
    shutil.rmtree(os.path.join(P, "compositions"), ignore_errors=True); os.makedirs(os.path.join(P, "compositions")); proyecto_hf(P, plan.get("nombre", "video"))
    E = sorted(plan.get("escenas", []), key=lambda x: x["inicio"]); hosts, media, J, toques, prev, prev_im, partidas = "", "", "", [], 0, 0, []
    Z = ['tl.set("#camzoom",{scale:1},0);']
    def partir(x):
        a, b = x["inicio"], x["fin"]
        if any(a < q and p < b for p, q in partidas): morir(f"dos pantallas divididas a la vez en el segundo {a}")
        partidas.append((a, b)); mv = f"y:{x.get('bajar', int(V[1] * .28))}" if ver else f"x:{-x.get('mover', int(V[0] * .23))}"
        pegada = any(abs(y["inicio"] - b) < .02 and (y.get("panel") or y.get("modo") == "dividida") for y in E)
        return f'tl.set("#cam",{{{mv}}},{a:.2f});' + ("" if pegada else f'tl.set("#cam",{{x:0,y:0}},{b:.2f});') + "\n"
    for i, x in enumerate(E):
        x["fin"] = min(x["fin"], dur); es_im = x["tipo"] == "imagen"
        if x["fin"] - x["inicio"] < .6: morir(f"escena {i} ({x['inicio']}): dura menos de 0,6 s")
        ant = prev_im if es_im else prev
        if x["inicio"] < ant - .001: morir(f"escena {i} ({x['tipo']}, {x['inicio']}) se pisa con la anterior, que acaba en {ant}")
        a, d = x["inicio"], x["fin"] - x["inicio"]
        if es_im:
            prev_im = x["fin"]; src = os.path.join(P, "assets", x["archivo"]); modo = x.get("modo", "completa")
            if not os.path.exists(src): morir("no encuentro assets/" + x["archivo"])
            caja = {"completa": f"left:0;top:0;width:{V[0]}px;height:{V[1]}px",
                    "dividida": f"left:0;top:0;width:{V[0]}px;height:{int(V[1] * .44)}px" if ver else f"left:{int(V[0] * .54)}px;top:0;width:{V[0] - int(V[0] * .54)}px;height:{V[1]}px",
                    "recuadro": "left:140px;top:270px;width:800px;height:560px;border-radius:28px" if ver else "left:1140px;top:230px;width:680px;height:480px;border-radius:28px"}.get(modo) or morir("modo de imagen: completa, dividida o recuadro")
            if modo == "recuadro" and x.get("caja"): bx = x["caja"]; caja = f"left:{bx[0]}px;top:{bx[1]}px;width:{bx[2]}px;height:{bx[3]}px;border-radius:28px"
            vid = x["archivo"].lower().endswith((".mp4", ".mov", ".webm")); st = "position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:" + x.get("encuadre", "50% 50%")
            if vid: med = f'<video id="m{i}" class="clip" muted playsinline data-start="{a:.2f}" data-duration="{d:.2f}" data-track-index="1" src="assets/{esc(x["archivo"])}" style="{st}"></video>'
            else: med = f'<img id="m{i}" src="assets/{esc(x["archivo"])}" style="{st}">'
            media += f'<div id="i{i}" class="{"" if vid else "clip"}" {"" if vid else f"data-start={chr(34)}{a:.2f}{chr(34)} data-duration={chr(34)}{d:.2f}{chr(34)} data-track-index={chr(34)}1{chr(34)}"} style="position:absolute;{caja};overflow:hidden;z-index:3">{med}</div>\n'
            if not vid: J += f'tl.fromTo("#m{i}",{{scale:1}},{{scale:1.07,force3D:false,duration:{d:.2f},ease:"none"}},{a:.2f});\n'
            if modo == "dividida": J += partir(x)
            continue
        if x.get("panel"): J += partir(x)
        prev = x["fin"]; cid, cuerpo, js, tq = escena(i, x, e, V); archivo_escena(P, cid, cuerpo, js, V); toques += tq
        hosts += f'<div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" data-start="{a:.2f}" data-duration="{d:.2f}" data-track-index="2" data-track-kind="graphics" data-width="{V[0]}" data-height="{V[1]}" style="position:absolute;inset:0;z-index:5"></div>\n'
    if plan.get("zooms", e["movimiento"]["zooms"]):
        k, ult = 0, 0
        for p, w in zip(ws, ws[1:]):
            if p["word"][-1:] in ".?!" and w["start"] - ult > 2.5:
                k += 1; ult = w["start"]; Z.append(f'tl.set("#camzoom",{{scale:{[1, 1.08][k % 2]}}},{max(0, ult - .04):.2f});')
    if subtitulos(P, ws, e, V, dur, plan.get("sin_subtitulos", []), partidas):
        hosts += f'<div id="subtitulos" data-composition-id="subtitulos" data-composition-src="compositions/subtitulos.html" data-start="0" data-duration="{dur}" data-track-index="3" data-track-kind="captions" data-width="{V[0]}" data-height="{V[1]}" style="position:absolute;inset:0;z-index:6"></div>\n'
    son = buscar_sonido("click-soft") if e["sonido"]["toques"] else None
    if son:
        shutil.copy(son, os.path.join(P, "assets", "toque.mp3")); ult = -9
        for j, t in enumerate(sorted(toques)):
            if t - ult > .4 and .1 < t < dur - .5: hosts += f'<audio id="t{j}" class="clip" data-start="{t:.2f}" data-duration="0.36" data-track-index="{6 + j % 2}" data-volume="{e["sonido"]["volumen_toques"]}" src="assets/toque.mp3"></audio>\n'; ult = t
    foco = plan.get("foco", "50% 40%")
    escribir(os.path.join(P, "index.html"), f"""<!doctype html>
<html lang="es"><head><meta charset="UTF-8"><script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{V[0]}px;height:{V[1]}px;overflow:hidden;background:#000}}#root{{position:relative;width:100%;height:100%;overflow:hidden}}#cam{{position:absolute;inset:0}}#camzoom{{position:absolute;inset:0;transform-origin:{foco}}}#footage{{position:absolute;left:0;top:0;width:{V[0]}px;height:{V[1]}px;object-fit:cover}}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{V[0]}" data-height="{V[1]}">
<div id="cam"><div id="camzoom"><video id="footage" class="clip" data-start="0" data-duration="{dur}" data-track-index="0" src="assets/footage.mp4" data-has-audio="true" playsinline></video></div></div>
{media}{hosts}</div>
<script>window.__timelines=window.__timelines||{{}};const tl=gsap.timeline({{paused:true}});
{chr(10).join(Z)}
{J}window.__timelines["main"]=tl;</script></body></html>""")
    return dur

def hf(P, *a, **k):
    b = buscar_hf() or morir("falta HyperFrames (python ev.py revisar-equipo)")
    return subprocess.run(b + list(a), cwd=P, capture_output=True, text=True, encoding="utf-8", errors="replace", **k)

def revisar_montaje(P):
    t = hf(P, "check", "--json"); errs = []
    try: d, _ = json.JSONDecoder().raw_decode(t.stdout, t.stdout.index("{"))
    except ValueError: morir("la revisión no ha respondido: " + (t.stderr or t.stdout)[-800:])
    def ver(x):
        if isinstance(x, dict):
            if x.get("severity") == "error": errs.append(f"{x.get('rule') or x.get('code')}: {(x.get('message') or '')[:200]} ({x.get('sourceFile') or ''} {x.get('time') or ''})"); return
            for v in x.values(): ver(v)
        elif isinstance(x, list):
            for v in x: ver(v)
    ver(d)
    if errs or not d.get("ok"): morir("la revisión encuentra fallos:\n- " + "\n- ".join(errs or [t.stdout[:800]]))

def capturas(P, T, out):
    shutil.rmtree(out, ignore_errors=True); r = hf(P, "snapshot", "--at", ",".join(f"{t:.2f}" for t in T), "-o", os.path.abspath(out))
    F = [f for f in glob.glob(glob.escape(out) + "/**/*.png", recursive=True) if "contact" not in os.path.basename(f)]
    F.sort(key=lambda f: [int(n) for n in re.findall(r"\d+", os.path.basename(f))])
    if r.returncode or len(F) < len(T): morir("capturas: " + (r.stderr or r.stdout)[-800:])
    return F

def estilo_de(P, forzar):
    n = leer(os.path.join(P, "plan.json")).get("estilo") or morir("plan.json no dice qué estilo usar"); e = cargar_estilo(n)
    if not e["confirmado"] and not forzar: morir(f"el estilo «{n}» no está confirmado. Enseña la hoja de estilo y usa estilo-confirmar.")
    c = os.path.join(dir_estilo(n), "correcciones.md")
    if os.path.exists(c): print("Recuerda las correcciones de", c)
    return e

def huellas(P):
    F = [os.path.join(P, "index.html")] + sorted(glob.glob(os.path.join(glob.escape(P), "compositions", "*.html")))
    o = {}
    for f in F:
        if os.path.exists(f):
            with open(f, "rb") as h: o[os.path.relpath(f, P).replace(os.sep, "/")] = hashlib.sha256(h.read()).hexdigest()
    return o

def tocados(P):
    """Archivos cambiados a mano (en el editor o por Claude) desde el último montaje. None si no se sabe."""
    r = os.path.join(P, "montaje.json")
    if not os.path.exists(r): return None if os.path.exists(os.path.join(P, "index.html")) else []
    v, n = leer(r), huellas(P); return sorted(k for k in set(v) | set(n) if v.get(k) != n.get(k))

def copia_montaje(P):
    d = os.path.join(P, "copias"); os.makedirs(d, exist_ok=True); i = 1
    while os.path.exists(os.path.join(d, f"montaje-{i}.zip")): i += 1
    c = os.path.join(d, f"montaje-{i}.zip")   # comprimida, para que el editor no la liste como escena
    with zipfile.ZipFile(c, "w", zipfile.ZIP_DEFLATED) as z:
        for f in huellas(P): z.write(os.path.join(P, f), f)
    return c

def cmd_montar(a):
    P = a.proyecto; e = estilo_de(P, a.sin_confirmar); c = tocados(P)
    if c and not a.rehacer: morir("hay cambios hechos a mano desde el último montaje en: " + ", ".join(c) + ".\nMontar los borraría. Haz el cambio nuevo directamente en esos archivos, o usa --rehacer si la persona acepta perderlos (se guarda una copia).")
    if c or c is None: print("Copia del montaje anterior en", copia_montaje(P))
    d = montar(P, e); guardar(os.path.join(P, "montaje.json"), huellas(P)); revisar_montaje(P); print(f"Montado y revisado, {d} s.")

def cmd_vista(a):
    P = os.path.abspath(a.proyecto)
    if a.cerrar:
        r = hf(P, "preview", "--stop")
        if r.returncode: morir("cerrar la vista previa: " + (r.stderr or r.stdout)[-600:])
        print("Vista previa cerrada."); return
    if not os.path.exists(os.path.join(P, "index.html")): morir("no hay montaje: usa antes montar")
    r = hf(P, "preview", "--background", "--no-open", timeout=120)
    s = hf(P, "preview", "--status", "--json", timeout=60)
    try: u = json.loads(s.stdout[s.stdout.index("{"):])["result"].get("studioUrl")
    except (ValueError, KeyError): u = None
    if r.returncode or not u: morir("vista previa: " + (r.stderr or r.stdout or s.stdout)[-800:])
    ab = not a.sin_abrir and webbrowser.open(u)
    print("Editor abierto en el navegador." if ab else "Editor listo. Ábrelo en Chrome:", "" if ab else u)

def cmd_cambios(a):
    c = tocados(a.proyecto)
    print("No se sabe: este proyecto se montó con una versión anterior." if c is None else "Cambiado a mano: " + ", ".join(c) if c else "Sin cambios a mano desde el último montaje.")
def cmd_capturas(a):
    T = [float(t) for t in a.tiempos.split(",")] if a.tiempos else [round((x["inicio"] + x["fin"]) / 2 + .2, 2) for x in leer(os.path.join(a.proyecto, "plan.json")).get("escenas", [])]
    print("\n".join(capturas(a.proyecto, sorted(set(T)), os.path.join(a.proyecto, "capturas"))))

def cmd_exportar(a):
    P = a.proyecto; e = estilo_de(P, a.sin_confirmar); sal = os.path.abspath(a.salida)
    if os.path.exists(sal) and not a.sobrescribir: morir("ya existe " + sal + " (usa otro nombre o --sobrescribir)")
    os.makedirs(os.path.dirname(sal), exist_ok=True); m = os.path.abspath(os.path.join(P, "master.mp4"))
    if not a.solo_audio:
        revisar_montaje(P); r = hf(P, "render", "-q", "delivery", "-o", m, "--quiet")
        if r.returncode or not os.path.exists(m): morir("exportación: " + (r.stderr or r.stdout)[-1200:])
    elif not os.path.exists(m): morir("no hay exportación previa: quita --solo-audio")
    D = sonda(m)["dur"]; voz, cama = os.path.join(P, "voz.wav"), os.path.join(P, "cama.wav")
    ff("-i", os.path.join(P, "assets", "footage.mp4"), "-vn", "-ar", 48000, "-ac", 2, voz); v = lufs(voz)[0]
    enc = ["-c:v", "libx264", "-preset", "medium", "-crf", 19, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart"]
    tmp = sal[:-4] + ".tmp.mp4"
    if a.musica:
        rel = max(20, e["sonido"]["musica_lu_por_debajo"]); d0 = cama + ".0.wav"
        ff("-stream_loop", -1, "-i", a.musica, "-i", voz, "-filter_complex", f"[0:a]atrim=0:{D:.3f},aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-24:LRA=7,aresample=48000,afade=t=in:d=1.5,afade=t=out:st={max(0, D - 3):.2f}:d=3[m];[m][1:a]sidechaincompress=threshold=0.03:ratio=2:attack=20:release=500[o]", "-map", "[o]", "-t", f"{D:.3f}", d0)
        ff("-i", d0, "-af", f"volume={v - rel - lufs(d0)[0]:.2f}dB", cama); os.remove(d0)
        ff("-i", m, "-i", cama, "-filter_complex", "[0:a][1:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.84:level=false[a]", "-map", "0:v", "-map", "[a]", *enc, tmp)
        print(f"Voz {v:.1f} LUFS, música {lufs(cama)[0]:.1f} LUFS ({v - lufs(cama)[0]:.0f} por debajo).")
    else: ff("-i", m, "-af", "alimiter=limit=0.84:level=false", *enc, tmp)
    os.replace(tmp, sal); s = sonda(sal); i, p = lufs(sal)
    n = subprocess.run(["ffmpeg", "-nostdin", "-i", sal, "-an", "-vf", "blackdetect=d=0.03:pix_th=0.05", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr.count("black_start")
    print(f"Listo: {sal}\n{s['w']}x{s['h']}, {s['dur']:.1f} s, {os.path.getsize(sal) / 1e6:.0f} MB, sonido {i:.1f} LUFS, pico {p:.1f} dBFS, tramos en negro: {n}")


def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = q.add_subparsers(dest="c", required=True)
    def c(n, f, h): p = s.add_parser(n, help=h); p.set_defaults(f=f); return p
    c("revisar-equipo", cmd_revisar_equipo, "comprueba los programas necesarios"); c("estilos", cmd_estilos, "lista los estilos guardados")
    c("estilo-nuevo", cmd_estilo_nuevo, "crea una hoja de estilo").add_argument("nombre")
    p = c("estilo-muestra", cmd_estilo_muestra, "genera la imagen de la hoja de estilo"); p.add_argument("nombre"); p.add_argument("--video", help="vídeo de la persona para usar un fotograma"); p.add_argument("--segundo", type=float, default=2); p.add_argument("--horizontal", action="store_true")
    c("estilo-confirmar", cmd_estilo_confirmar, "marca el estilo como confirmado por la persona").add_argument("nombre")
    p = c("transcribir", cmd_transcribir, "transcribe palabra por palabra"); p.add_argument("video"); p.add_argument("proyecto"); p.add_argument("--idioma", default="es"); p.add_argument("--modelo", default="large-v3-turbo")
    p = c("cortar", cmd_cortar, "quita silencios, respiraciones y los tramos indicados"); p.add_argument("video"); p.add_argument("proyecto"); p.add_argument("--quitar", type=rango, nargs="*", default=[]); p.add_argument("--hueco", type=float, default=.30); p.add_argument("--sin-cortes", action="store_true"); p.add_argument("--filtro", help="corrección de color de ffmpeg")
    p = c("montar", cmd_montar, "crea los gráficos y subtítulos según plan.json"); p.add_argument("proyecto"); p.add_argument("--rehacer", action="store_true", help="monta de nuevo aunque haya cambios a mano (guarda copia)"); p.add_argument("--sin-confirmar", action="store_true", help=argparse.SUPPRESS)
    p = c("vista", cmd_vista, "abre el editor de HyperFrames para revisar y corregir antes de exportar"); p.add_argument("proyecto"); p.add_argument("--cerrar", action="store_true"); p.add_argument("--sin-abrir", action="store_true", help="solo da la dirección")
    c("cambios", cmd_cambios, "dice si la persona ha cambiado algo a mano en el editor").add_argument("proyecto")
    p = c("capturas", cmd_capturas, "fotos de cada escena para revisarlas"); p.add_argument("proyecto"); p.add_argument("tiempos", nargs="?")
    p = c("exportar", cmd_exportar, "exporta el vídeo final"); p.add_argument("proyecto"); p.add_argument("salida"); p.add_argument("--musica"); p.add_argument("--solo-audio", action="store_true"); p.add_argument("--sobrescribir", action="store_true"); p.add_argument("--sin-confirmar", action="store_true", help=argparse.SUPPRESS)
    a = q.parse_args()
    if getattr(a, "salida", "x.mp4")[-4:].lower() != ".mp4": morir("la salida debe acabar en .mp4")
    a.f(a)

if __name__ == "__main__": main()
