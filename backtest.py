"""
Backtest du modèle sur 2017 et 2022.

On se place environ 4 mois avant le premier tour (18 déc. 2016 / 12 déc. 2021),
on ajuste le modèle avec les seuls sondages disponibles à cette date, on projette
jusqu'au scrutin, et on compare aux résultats officiels (Conseil constitutionnel).

La configuration de candidatures du jour du vote est fournie au modèle (« oracle ») :
on teste le modèle d'opinion et son incertitude, pas notre capacité à deviner
qui retirera sa candidature. Le coût de ce choix est discuté dans le rapport.
"""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import modele as M

ROOT = Path(__file__).parent
H = ROOT / "data" / "historique"
OUT = ROOT / "outputs" / "backtest"
OUT.mkdir(parents=True, exist_ok=True)

ELECTIONS = {
    2017: dict(
        cutoff=date(2016, 12, 18), vote=date(2017, 4, 23), origin=date(2016, 11, 21),
        spec=M.Spec(
            cands=["LP", "FIL", "MAC", "JLM", "VAL", "MON", "HAM", "HOL", "BAY", "OT"],
            names={"LP": "Marine Le Pen", "FIL": "François Fillon", "MAC": "Emmanuel Macron",
                   "JLM": "Jean-Luc Mélenchon", "VAL": "Manuel Valls", "MON": "Arnaud Montebourg",
                   "HAM": "Benoît Hamon", "HOL": "François Hollande", "BAY": "François Bayrou",
                   "OT": "Autres"},
            config_cands=["MAC", "VAL", "MON", "HAM", "HOL", "BAY"],
            ref_config=(1, 1, 0, 0, 0, 1), always=("FIL", "JLM", "OT")),
        final_config=(1, 0, 0, 1, 0, 0),
        # Résultats officiels du 1er tour (% des suffrages exprimés)
        result={"MAC": 24.01, "LP": 21.30, "FIL": 20.01, "JLM": 19.58, "HAM": 6.36},
        finalists={"MAC", "LP"}, winner="MAC", t2_pivot="LP",
        t2_result={"MAC": 66.10},
    ),
    2022: dict(
        cutoff=date(2021, 12, 12), vote=date(2022, 4, 10), origin=date(2021, 10, 11),
        spec=M.Spec(
            cands=["LP", "MAC", "ZEM", "PEC", "BER", "BAR", "CIO", "JUV", "JLM", "JAD", "HID", "OT"],
            names={"LP": "Marine Le Pen", "MAC": "Emmanuel Macron", "ZEM": "Éric Zemmour",
                   "PEC": "Valérie Pécresse", "BER": "Xavier Bertrand", "BAR": "Michel Barnier",
                   "CIO": "Éric Ciotti", "JUV": "Philippe Juvin", "JLM": "Jean-Luc Mélenchon",
                   "JAD": "Yannick Jadot", "HID": "Anne Hidalgo", "OT": "Autres"},
            config_cands=["ZEM", "PEC", "BER", "BAR", "CIO", "JUV"],
            ref_config=(1, 1, 0, 0, 0, 0), always=("MAC", "JLM", "JAD", "HID", "OT")),
        final_config=(1, 1, 0, 0, 0, 0),
        result={"MAC": 27.85, "LP": 23.15, "JLM": 21.95, "ZEM": 7.07, "PEC": 4.78, "JAD": 4.63, "HID": 1.75},
        finalists={"MAC", "LP"}, winner="MAC", t2_pivot="MAC",
        t2_result={"LP": 41.45},
    ),
}


def load_t1(path, spec):
    rows = []
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        poll, end, n, scores = line.split("|")
        vals = {}
        for kv in scores.split(";"):
            k, v = kv.split("=")
            vals[k.strip()] = vals.get(k.strip(), 0) + float(v)
        total = sum(vals.values())
        main = {k: vals[k] for k in spec.cands if k in vals and k != "OT"}
        row = dict(pollster=poll, end_date=date.fromisoformat(end), sample=float(n), total=total,
                   **{k: main.get(k, np.nan) for k in spec.cands if k != "OT"})
        row["OT"] = total - sum(main.values())
        for k in spec.config_cands:
            row[f"has_{k}"] = int(k in main)
        rows.append(row)
    df = pd.DataFrame(rows)
    df = df[(df.total >= 96) & (df.total <= 104)].copy()
    df["config"] = list(zip(*[df[f"has_{k}"] for k in spec.config_cands]))
    df["n_hyp"] = df.groupby(["pollster", "end_date"])["LP"].transform("size")
    return df


def load_t2(path):
    rows = []
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        ch, poll, end, n, a, b = line.split("|")
        rows.append(dict(challenger=ch, pollster=poll, end_date=date.fromisoformat(end),
                         sample=float(n), p=float(a) / (float(a) + float(b))))
    return pd.DataFrame(rows)


def run_one(year, rmse=4.5, n_sims=40000, seed=2027):
    E = ELECTIONS[year]
    sp = E["spec"]
    df = load_t1(H / f"t1_{year}.txt", sp)
    d2 = load_t2(H / f"t2_{year}.txt")
    wk = (E["cutoff"] - E["origin"]).days // 7
    fr = M.fit_first_round(df, E["origin"], wk, extra_configs={E["final_config"]}, spec=sp)
    sr = M.fit_second_round(d2, E["origin"], wk, pivot=E["t2_pivot"])
    st = M.ForecastSettings(rmse_t1_at_20pct=rmse, n_sims=n_sims, seed=seed)
    res, info = M.simulate(fr, sr, {"configuration réelle": (E["final_config"], 1.0)}, st)
    return E, df, d2, fr, sr, res, info


def evaluate(year, rmse=4.5):
    E, df, d2, fr, sr, res, info = run_one(year, rmse)
    sp = E["spec"]
    rows = []
    for _, r in res.iterrows():
        k = r.cand
        actual = E["result"].get(k)
        rows.append(dict(
            élection=year, candidat=sp.names[k], code=k,
            **{"intention déc. %": round(100 * r.share_now, 1),
               "IC90 projeté bas": round(100 * r.share_vote_lo, 1),
               "IC90 projeté haut": round(100 * r.share_vote_hi, 1),
               "résultat %": actual,
               "dans IC90": None if actual is None else bool(100 * r.share_vote_lo <= actual <= 100 * r.share_vote_hi),
               "P(qualif) %": round(100 * r.p_qualif, 1),
               "qualifié": k in E["finalists"],
               "P(victoire) %": round(100 * r.p_win, 1)}))
    t = pd.DataFrame(rows)
    # autres (résiduel)
    pres, p = fr.shares(fr.draws(4000, np.random.default_rng(1)), E["final_config"], fr.layout.weeks - 1,
                        np.random.default_rng(2))
    ot_now = 100 * p[:, pres.index("OT")].mean()
    ot_actual = 100 - sum(E["result"].values())
    brier = np.mean([(r["P(qualif) %"] / 100 - r["qualifié"]) ** 2 for _, r in t.iterrows()])
    return t, dict(year=year, n_lignes=len(df), n_duels=len(d2), s_rw=fr.s_rw, tau=fr.tau,
                   autres_dec=round(ot_now, 1), autres_reel=round(ot_actual, 2),
                   brier_qualif=round(brier, 3), finalistes_simules=info["configuration réelle"]["finalistes"],
                   duel_non_modelise=info["configuration réelle"]["unmodeled"])


def main():
    allt, summ = [], []
    for year in (2017, 2022):
        t, s = evaluate(year)
        allt.append(t); summ.append(s)
    T = pd.concat(allt, ignore_index=True)
    T.to_csv(OUT / "backtest_candidats.csv", index=False)

    # ---- erreur à 4 mois mesurée : intention de décembre (config réelle) vs résultat
    m = T.dropna(subset=["résultat %"]).copy()
    m["erreur"] = m["résultat %"] - m["intention déc. %"]
    p = m["intention déc. %"] / 100      # même échelle que la simulation (part au moment de la prévision)
    c_hat = np.sqrt(np.mean((m["erreur"] / 100) ** 2 / (p * (1 - p))))
    rmse_hat = 100 * c_hat * np.sqrt(0.2 * 0.8)

    # ---- sensibilité au paramètre d'erreur : couverture et score
    sens = []
    for rmse in (3.0, 4.5, 6.0, 8.0, round(rmse_hat, 1)):
        cov, lw, bq = [], [], []
        for year in (2017, 2022):
            t, s = evaluate(year, rmse)
            tt = t.dropna(subset=["résultat %"])
            cov += list(tt["dans IC90"])
            E = ELECTIONS[year]
            pw = t.loc[t.code == E["winner"], "P(victoire) %"].iloc[0] / 100
            lw.append(np.log(max(pw, 1e-3)))
            bq.append(s["brier_qualif"])
        sens.append({"erreur à 20 % (pts)": rmse, "couverture IC90 1er tour": f"{100*np.mean(cov):.0f} %",
                     "log P(vrai vainqueur) moyen": round(np.mean(lw), 2),
                     "Brier qualification moyen": round(np.mean(bq), 3)})
    S = pd.DataFrame(sens)
    S.to_csv(OUT / "backtest_sensibilite.csv", index=False)
    meta = dict(resume=summ, erreur_mesuree_pts_a_20pct=round(rmse_hat, 2), c_hat=round(c_hat, 4))
    (OUT / "backtest_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2, default=str))

    # tableau détaillé avec l'erreur recalibrée
    Tc = pd.concat([evaluate(y, round(rmse_hat, 1))[0] for y in (2017, 2022)], ignore_index=True)
    Tc.to_csv(OUT / "backtest_candidats_recalibre.csv", index=False)
    pd.set_option("display.width", 220)
    print(T.to_string(index=False))
    print("\nAVEC L'ERREUR RECALIBRÉE\n", Tc.to_string(index=False))
    print("\nRÉSUMÉ")
    for s in summ:
        print(s)
    print(f"\nErreur mesurée (intention de décembre -> résultat), ramenée à un candidat à 20 % : {rmse_hat:.1f} pts")
    print("\nSENSIBILITÉ À L'ERREUR SUPPOSÉE\n", S.to_string(index=False))


if __name__ == "__main__":
    main()
