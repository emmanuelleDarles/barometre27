"""
Collecte des sondages.

1) Import automatique depuis le tableau Wikipédia (anglais), avec contrôles :
       python3 collecte.py wikipedia            # nouvelles lignes -> data/a_valider_t1.csv
       python3 collecte.py wikipedia --auto     # ajoute directement les lignes qui passent les contrôles

2) Saisie manuelle d'un sondage (presse, notice de la Commission des sondages) :
       python3 collecte.py ajouter --institut Ifop --date 2026-12-15 --n 1400 LP=33 JLM=19 DL=17 EP=9 RG=10 GA=3 BR=3
       python3 collecte.py ajouter --institut Odoxa --date 2026-12-15 --n 2000 --presence DL,EP,RG LP=30 JLM=19 DL=18
       python3 collecte.py duel --institut Ifop --date 2026-12-15 --n 1400 DL 48     # DL 48 % face à Le Pen

   --presence : candidats droite-centre / Glucksmann PRÉSENTS dans l'hypothèse, même si leur score
   n'est pas connu (par défaut : ceux dont un score est donné).

Contrôles appliqués à l'import : total entre 96 et 104, Le Pen présente, date valide,
doublon (même institut, même date, mêmes scores) écarté.
"""
import argparse
import re
import sys
from datetime import date
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import modele as M

T1 = ROOT / "data" / "sondages_t1.csv"
T2 = ROOT / "data" / "sondages_t2.csv"
PENDING = ROOT / "data" / "a_valider_t1.csv"
WIKI_API = ("https://en.wikipedia.org/w/api.php?action=parse&format=json&prop=text"
            "&page=Opinion_polling_for_the_2027_French_presidential_election")
SURNAMES = {"Le Pen": "LP", "Mélenchon": "JLM", "Lisnard": "DL", "Édouard Philippe": "EP", "Philippe": "EP",
            "Glucksmann": "RG", "Attal": "GA", "Retailleau": "BR"}
EXCLUDE_SURNAMES = ("Philippot",)
MONTHS = M.MONTHS


def to_num(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return np.nan
    s = str(x).replace("%", "").replace(",", ".").strip()
    s = re.sub(r"\[.*?\]", "", s)
    if s in ("", "–", "-", "—", "N/A"):
        return np.nan
    try:
        return M.parse_pct(s)
    except ValueError:
        return np.nan


def col_code(col):
    text = " ".join(str(c) for c in (col if isinstance(col, tuple) else (col,)))
    if any(e in text for e in EXCLUDE_SURNAMES):
        return None
    for name, code in SURNAMES.items():
        if name in text:
            return code
    return None


POLLSTERS = {"opinionway": "OpinionWay", "ifop-fiducial": "Ifop", "ifop": "Ifop", "toluna harris interactive": "Harris Interactive",
             "harris interactive": "Harris Interactive", "ipsos bva": "Ipsos", "ipsos": "Ipsos", "elabe": "Elabe",
             "odoxa": "Odoxa", "yougov": "YouGov", "cluster17": "Cluster17", "cluster 17": "Cluster17", "bva": "BVA"}


def norm_pollster(name):
    n = re.sub(r"\[.*?\]", "", str(name)).strip()
    return POLLSTERS.get(n.lower(), n)


def parse_tables(html: str) -> pd.DataFrame:
    """Extrait les lignes de premier tour des tableaux Wikipédia (une ligne par hypothèse)."""
    rows = []
    for tab in pd.read_html(StringIO(html)):
        cols = list(tab.columns)
        flat = [" ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in cols]
        try:
            i_firm = next(i for i, c in enumerate(flat) if "Polling firm" in c or "Pollster" in c)
            i_date = next(i for i, c in enumerate(flat) if "Fieldwork" in c)
            i_n = next(i for i, c in enumerate(flat) if "Sample" in c)
        except StopIteration:
            continue
        codes = {i: col_code(c) for i, c in enumerate(cols)}
        if "LP" not in codes.values() or sum(v is not None for v in codes.values()) < 4:
            continue
        cand_cols = [i for i, c in enumerate(flat) if i not in (i_firm, i_date, i_n)
                     and not any(w in c for w in ("Abs", "Lead", "Undecided", "None"))]
        for _, r in tab.iterrows():
            vals = r.values
            try:
                end = M.parse_end_date(re.sub(r"\[.*?\]", "", str(vals[i_date])))
            except Exception:
                continue
            nums = {i: to_num(vals[i]) for i in cand_cols}
            total = np.nansum(list(nums.values()))
            main = {codes[i]: v for i, v in nums.items() if codes.get(i) and not np.isnan(v)}
            if "LP" not in main:
                continue
            row = dict(pollster=norm_pollster(vals[i_firm]), end_date=end,
                       sample=to_num(str(vals[i_n]).replace(",", "")), sample_assumed=0, total=total)
            for k in M.CONFIG_CANDS:
                row[f"has_{k}"] = int(k in main)
            for k in M.CANDS[:-1]:
                row[k] = main.get(k, np.nan)
            row["OT"] = total - sum(main.values()) if 96 <= total <= 104 else np.nan
            row["source"] = "Wikipédia (import automatique)"
            rows.append(row)
    return pd.DataFrame(rows)


def checks(new: pd.DataFrame, existing: pd.DataFrame, depuis=None) -> pd.DataFrame:
    if new.empty:
        return new
    ok = new[(new.total >= 96) & (new.total <= 104) & new.LP.notna() & new["sample"].notna()].copy()
    key = lambda d: d.pollster.str.lower().str[:5] + "|" + d.end_date.astype(str) + "|" + \
        d[["LP", "JLM", "DL", "EP"]].apply(lambda c: c.map(lambda v: f"{float(v):.1f}")).agg("|".join, axis=1)
    known = set(key(existing.assign(end_date=existing.end_date.astype(str))))
    ok = ok[~key(ok.assign(end_date=ok.end_date.astype(str))).isin(known)]
    last = pd.to_datetime(depuis) if depuis else pd.to_datetime(existing.end_date).max()
    ok = ok[pd.to_datetime(ok.end_date) >= last]
    return ok.drop(columns=["total"]).drop_duplicates()


def cmd_wikipedia(auto: bool, html_file=None, depuis=None):
    if html_file:
        html = Path(html_file).read_text()
    else:
        import requests
        r = requests.get(WIKI_API, timeout=30, headers={"User-Agent": "Barometre27/1.0 (contact via site)"})
        r.raise_for_status()
        html = r.json()["parse"]["text"]["*"]
    existing = pd.read_csv(T1)
    new = checks(parse_tables(html), existing, depuis)
    if new.empty:
        print("Aucune nouvelle ligne.")
        return
    if auto:
        pd.concat([existing, new[existing.columns]], ignore_index=True).to_csv(T1, index=False)
        print(f"{len(new)} lignes ajoutées à {T1.name}.")
    else:
        new.to_csv(PENDING, index=False)
        print(f"{len(new)} lignes à vérifier dans {PENDING.name} (copier les lignes validées dans {T1.name}).")


def cmd_ajouter(a):
    scores = dict(kv.split("=") for kv in a.scores)
    scores = {k: float(v) for k, v in scores.items()}
    if "LP" not in scores and "JLM" not in scores:
        sys.exit("Il faut au moins le score de Le Pen ou de Mélenchon.")
    pres = set(a.presence.split(",")) if a.presence else {k for k in M.CONFIG_CANDS if k in scores}
    row = dict(pollster=a.institut, end_date=a.date, sample=a.n, sample_assumed=int(a.n_suppose),
               **{f"has_{k}": int(k in pres) for k in M.CONFIG_CANDS},
               **{k: scores.get(k, np.nan) for k in M.CANDS[:-1]}, OT=scores.get("OT", np.nan),
               source=a.source or "saisie manuelle")
    df = pd.read_csv(T1)
    pd.concat([df, pd.DataFrame([row])[df.columns]], ignore_index=True).to_csv(T1, index=False)
    print("Ajouté :", row)


def cmd_duel(a):
    df = pd.read_csv(T2)
    row = dict(challenger=a.challenger, pollster=a.institut, end_date=a.date, sample=a.n,
               pct_challenger=a.pct, pct_LP=100 - a.pct, source=a.source or "saisie manuelle")
    pd.concat([df, pd.DataFrame([row])[df.columns]], ignore_index=True).to_csv(T2, index=False)
    print("Ajouté :", row)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("wikipedia"); w.add_argument("--auto", action="store_true"); w.add_argument("--html"); w.add_argument("--depuis")
    j = sub.add_parser("ajouter")
    for p in (j,):
        p.add_argument("--institut", required=True); p.add_argument("--date", required=True)
        p.add_argument("--n", type=float, required=True); p.add_argument("--n-suppose", action="store_true")
        p.add_argument("--presence"); p.add_argument("--source"); p.add_argument("scores", nargs="+")
    d = sub.add_parser("duel")
    d.add_argument("--institut", required=True); d.add_argument("--date", required=True)
    d.add_argument("--n", type=float, required=True); d.add_argument("--source")
    d.add_argument("challenger"); d.add_argument("pct", type=float)
    a = ap.parse_args()
    if a.cmd == "wikipedia":
        cmd_wikipedia(a.auto, a.html, a.depuis)
    elif a.cmd == "ajouter":
        date.fromisoformat(a.date); cmd_ajouter(a)
    else:
        date.fromisoformat(a.date); cmd_duel(a)


if __name__ == "__main__":
    main()
