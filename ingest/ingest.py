"""Descarga indicadores y escribe web/data/*.json. Uso: python ingest.py [--sample]"""
import json, re, sys, random, unicodedata, datetime, pathlib
from territories import build, ALIASES
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT/"web"/"data"
TERR = build()
INE = "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/{t}?nult={n}"

def label(freq, dt):
    if freq == "M": return dt.strftime("%Y-%m")
    if freq == "T": return f"{dt.year}-T{(dt.month-1)//3+1}"
    return str(dt.year)

def norm(s): return unicodedata.normalize("NFD", s).encode("ascii","ignore").decode().lower().strip()

def names(t):
    return {norm(t["name"]), *ALIASES.get(t["code"], [])}

def first_segment(nombre):
    s = re.sub(r"^\d+\s+", "", norm(nombre).split(".")[0].strip())   # quita "02 " de "02 Albacete"
    return s

def fetch_ine(cat):
    import requests
    by_name = {}
    for t in TERR:
        if t["level"] in cat["levels"]:
            for n in names(t): by_name[n] = t["code"]
    by_name["total nacional"] = by_name["nacional"] = "ES"
    nult = cat.get("nult", 36 if cat["freq"] == "M" else 24 if cat["freq"] == "T" else 10)
    series, unmatched = {}, []
    for table in cat.get("ine_tables") or [cat["ine_table"]]:
        r = requests.get(INE.format(t=table, n=nult), timeout=90); r.raise_for_status()
        data = r.json(); pasan = 0
        for s in data:
            nombre = norm(s["Nombre"])
            if not all(norm(f) in nombre for f in cat["filters"]): continue
            pasan += 1
            seg = first_segment(s["Nombre"])
            code = next((by_name[x] for x in [seg, *seg.split("/")] if x in by_name), None)
            if not code: unmatched.append(s["Nombre"]); continue
            pts = [[label(cat["freq"], datetime.datetime.fromtimestamp(d["Fecha"]/1000, datetime.timezone.utc)), d["Valor"]]
                   for d in s["Data"] if d.get("Valor") is not None]
            if pts: series[code] = sorted(pts)
        if pasan == 0:
            print(f"  ! tabla {table}: {len(data)} series, ninguna pasa los filtros {cat['filters']}. Ejemplos de nombres reales:")
            for s in data[:8]: print("      -", s["Nombre"])
    if unmatched: print(f"  ! {len(unmatched)} series sin territorio, p. ej.: {unmatched[:5]}")
    falta = [t["code"] for t in TERR if t["level"] in cat["levels"] and t["code"] not in series]
    if series and falta: print(f"  ! sin datos para {len(falta)} territorios: {falta[:15]}")
    if not series: raise ValueError("no se reconoció ninguna serie")
    return series

def sample(cat):
    """Datos FICTICIOS para probar la web sin conexión."""
    random.seed(cat["id"]); series = {}
    f = cat["freq"]; pct = cat["unit"].startswith("%")
    pers = ([f"{2024+i//12}-{i%12+1:02d}" for i in range(36)] if f=="M" else
            [f"{2024+i//4}-T{i%4+1}" for i in range(12)] if f=="T" else
            [str(y) for y in range(2015, 2025)])
    for t in TERR:
        if t["level"] not in cat["levels"]: continue
        if cat["extensive"]: v = cat["base"] * (3 if t["level"]=="pais" else 1) * random.uniform(.3, 1.5)
        else: v = cat["base"] * random.uniform(.85, 1.15)
        pts = []
        for per in pers:
            v = max(.1, v + random.uniform(-.4, .4)) if pct else v * random.uniform(.985, 1.015)
            pts.append([per, round(v, 1)])
        series[t["code"]] = pts
    return series

def main():
    fallos = []
    use_sample = "--sample" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    cats = json.load(open(ROOT/"ingest"/"catalog.json"))
    json.dump(TERR, open(OUT/"territories.json","w"), ensure_ascii=False)
    json.dump(cats, open(OUT/"catalog.json","w"), ensure_ascii=False)
    json.dump(ALIASES, open(OUT/"aliases.json","w"), ensure_ascii=False)
    for c in cats:
        if use_sample: s = sample(c)
        elif c.get("ine_tables") or c["ine_table"]:
            try: s = fetch_ine(c)
            except Exception as e:   # un indicador caído no bloquea al resto
                print(f"✗ {c['id']}: {type(e).__name__}: {str(e)[:120]}"); fallos.append(c["id"]); continue
        else:
            f = OUT/f"{c['id']}.json"
            if f.exists() and json.load(open(f)).get("sample"): f.unlink()   # fuera datos ficticios
            print(f"· {c['id']}: sin fuente configurada, se omite"); continue
        f = OUT/f"{c['id']}.json"
        old = json.load(open(f)).get("series") if f.exists() else None
        if old == s: print(f"= {c['id']}: sin cambios"); continue   # no ensucia el historial de git
        json.dump({"updated": datetime.date.today().isoformat(), "sample": use_sample, "series": s}, open(f,"w"), ensure_ascii=False)
        print(f"✓ {c['id']}: {len(s)} territorios")
    if fallos: sys.exit(f"Fallaron: {', '.join(fallos)}")
main()
