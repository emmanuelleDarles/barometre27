"""
Deux contrôles :
 1. Données synthétiques : on tire une « vérité » (opinion latente, biais, effets de
    configuration), on simule des sondages avec EXACTEMENT le même plan (dates,
    instituts, hypothèses, tailles, cellules manquantes, arrondi à 0,5 pt), on ajuste,
    et on mesure la couverture des intervalles à 90 %.
 2. Test hors échantillon : ajustement sur les sondages jusqu'au 19 novembre,
    prévision des mesures publiées début décembre.
"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import modele as M

ROOT = Path(__file__).parent
ORIGIN = date(2026, 9, 28)
WK = (date(2026, 12, 13) - ORIGIN).days // 7


def synthetic(n_rep=40, seed=7):
    rng = np.random.default_rng(seed)
    base = M.load_first_round(ROOT / "data/t1_wikipedia_raw.csv", ROOT / "data/t1_presse_decembre.csv")
    lay = M.Layout(weeks=WK + 1, pollsters=sorted(base.pollster.unique()),
                   configs=sorted(set(base.config) | {M.REF_CONFIG}))
    cover_now, cover_g, err_now, sel = [], [], [], []
    start = {"JLM": -0.6, "DL": -1.6, "EP": -1.0, "RG": -1.1, "GA": -1.9, "BR": -1.9, "OT": -1.0}
    for rep in range(n_rep):
        # vérité
        truth = {}
        for k in M.FREE:
            x = start[k] + np.cumsum(np.r_[0, rng.normal(0, 0.08, WK)])
            for w in range(WK + 1):
                truth[("mu", k, w)] = x[w]
            hs = rng.normal(0, 0.08, len(lay.pollsters)); hs -= hs.mean()
            for j, h in zip(lay.pollsters, hs):
                truth[("h", j, k)] = h
            for c in lay.configs:
                if c != M.REF_CONFIG:
                    truth[("g", c, k)] = rng.normal(0, 0.3)
        sim = base.copy()
        for i, r in sim.iterrows():
            w = (r.end_date - ORIGIN).days // 7
            pres = M.present_cands(r.config)
            lg = np.array([0.0 if k == "LP" else truth[("mu", k, w)] + truth[("h", r.pollster, k)]
                           + (0 if r.config == M.REF_CONFIG else truth[("g", r.config, k)]) for k in pres])
            p = np.exp(lg - lg.max()); p /= p.sum()
            n = int(r["sample"] * 0.55 / r["n_hyp"])
            cnt = rng.multinomial(n, p)
            share = np.round(200 * cnt / n) / 2       # arrondi au demi-point
            for k, s in zip(pres, share):
                if not pd.isna(base.loc[i, k]):        # même motif de cellules manquantes
                    sim.loc[i, k] = max(s, 0.5)
        fr = M.fit_first_round(sim, ORIGIN, WK)
        sel.append((fr.s_rw, fr.tau))
        th = fr.draws(3000, rng)
        pres, p = fr.shares(th, M.REF_CONFIG, WK, rng)
        lg = np.array([0.0 if k == "LP" else truth[("mu", k, WK)] for k in pres])
        pt = np.exp(lg - lg.max()); pt /= pt.sum()
        lo, hi = np.quantile(p, .05, axis=0), np.quantile(p, .95, axis=0)
        cover_now.append(((pt >= lo) & (pt <= hi)).mean())
        err_now.append(np.abs(p.mean(axis=0) - pt).mean() * 100)
        gs = [(key, val) for key, val in truth.items() if key[0] == "g" and key in fr.layout.idx
              and (base.config == key[1]).sum() >= 3]
        gd = np.array([th[:, fr.layout.idx[key]] for key, _ in gs])
        gt = np.array([v for _, v in gs])
        cover_g.append(((gt >= np.quantile(gd, .05, axis=1)) & (gt <= np.quantile(gd, .95, axis=1))).mean())
    print(f"[synthétique] {n_rep} répétitions")
    print(f"  couverture IC90 des intentions actuelles : {100*np.mean(cover_now):.0f} %  (cible 90 %)")
    print(f"  couverture IC90 des effets de configuration : {100*np.mean(cover_g):.0f} %")
    print(f"  erreur absolue moyenne sur les intentions actuelles : {np.mean(err_now):.2f} pt")
    print(f"  hyperparamètres retenus (s_rw, tau), vrai s_rw = 0,08 : {pd.Series(sel).value_counts().head(4).to_dict()}")


def holdout():
    df = M.load_first_round(ROOT / "data/t1_wikipedia_raw.csv", ROOT / "data/t1_presse_decembre.csv")
    cut = date(2026, 11, 22)
    train = df[df.end_date < cut]
    test = df[df.end_date >= cut]
    fr = M.fit_first_round(train, ORIGIN, WK, extra_configs=set(test.config))
    # les semaines sans données sont projetées par la marche aléatoire (a priori)
    rng = np.random.default_rng(5)
    th = fr.draws(6000, rng)
    rows = []
    for _, r in test.iterrows():
        w = (r.end_date - ORIGIN).days // 7
        pres, p = fr.shares(th, r.config, w, rng)
        # biais de l'institut ajouté
        for k in ["JLM", "DL", "LP"]:
            if pd.isna(r[k]) or k not in pres:
                continue
            i = pres.index(k)
            # erreur d'échantillonnage du sondage testé
            n = r["sample"] * 0.55 / r["n_hyp"]
            pk = p[:, i]
            pred = pk + rng.normal(0, np.sqrt(pk * (1 - pk) / n))
            lo, hi = np.quantile(pred, [.05, .95]) * 100
            rows.append(dict(institut=r.pollster, date=r.end_date, config=r.config, cand=k,
                             observé=r[k], prévu=round(100 * pk.mean(), 1), ic90=f"{lo:.1f}–{hi:.1f}",
                             dans_ic=lo <= r[k] <= hi))
    out = pd.DataFrame(rows)
    print("\n[hors échantillon] ajustement avant le 22 nov., prévision des sondages de fin nov./déc.")
    print(out.to_string(index=False))
    print(f"  couverture : {100*out.dans_ic.mean():.0f} % des mesures dans l'IC90")


if __name__ == "__main__":
    synthetic()
    holdout()
