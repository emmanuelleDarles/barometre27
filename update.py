"""
Mise à jour du Baromètre 2027.

    python3 update.py              # ajuste le modèle sur data/*.csv et publie site/data/resultats.js(on)
    python3 update.py --date 2027-01-15   # simule une mise à jour à une autre date

Étapes : chargement des sondages -> ajustement (1er et 2nd tour) -> projection Monte-Carlo
-> écriture du JSON lu par la page + archive datée (transparence : chaque version reste consultable).
Garde-fou légal : aucune publication pendant les périodes d'interdiction déclarées dans config.json
(veille et jour de chaque tour).
"""
import argparse
import json
import shutil
import sys
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import modele as M

SITE_DATA = ROOT / "site" / "data"


def r1(x):
    return round(float(x) * 100, 1)


def cfg_tuple(presence):
    return tuple(int(presence.get(k, 0)) for k in M.CONFIG_CANDS)


def cfg_label(c):
    names = [M.NAMES[k].split()[-1] for k, v in zip(M.CONFIG_CANDS, c) if v and k != "RG"]
    return " + ".join(names) if names else "aucun candidat droite-centre"


def in_blackout(today, periods):
    for a, b in periods:
        if date.fromisoformat(a) <= today <= date.fromisoformat(b):
            return True
    return False


def build(today: date, cfg: dict):
    t1 = M.load_polls_t1(ROOT / "data" / "sondages_t1.csv")
    t2 = M.load_polls_t2(ROOT / "data" / "sondages_t2.csv")
    t1 = t1[t1.end_date <= today]
    t2 = t2[t2.end_date <= today]
    o1, o2 = date.fromisoformat(cfg["origine_t1"]), date.fromisoformat(cfg["origine_t2"])
    wk1, wk2 = (today - o1).days // 7, (today - o2).days // 7

    scen = {s["nom"]: (cfg_tuple(s["presence"]), s["poids"]) for s in cfg["scenarios"]}
    fr = M.fit_first_round(t1, o1, wk1, extra_configs={c for c, _ in scen.values()})
    sr = M.fit_second_round(t2, o2, wk2)
    st = M.ForecastSettings(**cfg["reglages"])
    res, info = M.simulate(fr, sr, scen, st)
    mixed = M.mix(res)

    rng = np.random.default_rng(7)
    th = fr.draws(6000, rng)

    # trajectoires (configuration de référence : 4 candidats droite-centre)
    weeks, series = [], {}
    for w in range(fr.layout.weeks):
        weeks.append(str(o1 + pd.Timedelta(days=7 * w + 6)))
        pres, p = fr.shares(th, M.REF_CONFIG, w, rng)
        for i, k in enumerate(pres):
            s = series.setdefault(k, {"moy": [], "lo": [], "hi": []})
            s["moy"].append(r1(p[:, i].mean()))
            s["lo"].append(r1(np.quantile(p[:, i], .05)))
            s["hi"].append(r1(np.quantile(p[:, i], .95)))
    pres, pnow = fr.shares(th, M.REF_CONFIG, fr.layout.weeks - 1, rng)
    actuel = [dict(code=k, moy=r1(pnow[:, i].mean()), lo=r1(np.quantile(pnow[:, i], .05)),
                   hi=r1(np.quantile(pnow[:, i], .95))) for i, k in enumerate(pres)]

    # biais des instituts, convertis en points dans la configuration de référence
    mu = np.array([0.0 if k == "LP" else fr.mean[fr.layout.idx[("mu", k, fr.layout.weeks - 1)]] for k in pres])
    p0 = np.exp(mu) / np.exp(mu).sum()
    inst = []
    for j in fr.layout.pollsters:
        h = np.array([0.0 if k == "LP" else fr.mean[fr.layout.idx[("h", j, k)]] for k in pres])
        pj = np.exp(mu + h) / np.exp(mu + h).sum()
        n = int((t1.pollster == j).sum())
        inst.append(dict(nom=j, hypotheses=n, biais={k: round(100 * (pj[i] - p0[i]), 1) for i, k in enumerate(pres)}))

    # scénarios
    scen_out = []
    for s in cfg["scenarios"]:
        sub = res[res.scenario == s["nom"]]
        scen_out.append(dict(
            id=s["id"], nom=s["nom"], poids=s["poids"], presence=s["presence"],
            resultats=[dict(code=r.cand, now=r1(r.share_now), now_lo=r1(r.share_now_lo), now_hi=r1(r.share_now_hi),
                            vote_lo=r1(r.share_vote_lo), vote_hi=r1(r.share_vote_hi),
                            p_qualif=r1(r.p_qualif), p_win=r1(r.p_win)) for r in sub.itertuples()],
            finalistes={k: round(100 * v, 1) for k, v in info[s["nom"]]["finalistes"].items()},
            duel_non_modelise=r1(info[s["nom"]]["unmodeled"])))

    # duels de second tour
    duels = []
    for X in sr.challengers:
        nd = sr.draw_current(X, 20000, rng)
        p = 1 / (1 + np.exp(-nd))
        sub = t2[t2.challenger == X]
        duels.append(dict(code=X, moy=r1(p.mean()), lo=r1(np.quantile(p, .05)), hi=r1(np.quantile(p, .95)),
                          n=int(len(sub)), dernier=str(sub.end_date.max()),
                          sondages=[dict(institut=r.pollster, date=str(r.end_date), challenger=float(r.pct_challenger),
                                         pivot=float(r.pct_LP)) for r in sub.sort_values("end_date", ascending=False).head(4).itertuples()]))
    duels.sort(key=lambda d: -d["moy"])

    # sondages récents
    rec = t1.sort_values("end_date", ascending=False)
    recents = []
    for r in rec.itertuples():
        sc = {k: getattr(r, k) for k in M.CANDS if not pd.isna(getattr(r, k))}
        recents.append(dict(institut=r.pollster, date=str(r.end_date), echantillon=int(r.sample),
                            echantillon_suppose=bool(r.sample_assumed), configuration=cfg_label(r.config),
                            scores={k: float(v) for k, v in sc.items()}))

    # labo : la bataille pour la 2e place (2e et 3e de la configuration de référence)
    order = sorted([a for a in actuel if a["code"] != "OT"], key=lambda a: -a["moy"])
    labo = dict(a=order[2]["code"], a_moy=order[2]["moy"], b=order[1]["code"], b_moy=order[1]["moy"])

    # jeu « toi contre 2022 »
    hist = pd.read_csv(ROOT / "data" / "historique" / "resultats_backtest" / "backtest_candidats_recalibre.csv")
    h22 = [dict(nom=r["candidat"], dec=r["intention déc. %"], lo=r["IC90 projeté bas"], hi=r["IC90 projeté haut"],
                resultat=r["résultat %"]) for _, r in hist[hist["élection"] == 2022].iterrows()]

    return dict(
        meta=dict(maj=datetime.now().isoformat(timespec="minutes"), date_donnees=str(today),
                  n_hypotheses_t1=int(len(t1)), n_sondages_t1=int(t1.groupby(["pollster", "end_date"]).ngroups),
                  n_duels_t2=int(len(t2)), dernier_sondage=str(t1.end_date.max()),
                  hyper=dict(s_rw_t1=fr.s_rw, tau_t1=fr.tau, s_rw_t2=sr.s_rw, tau_t2=sr.tau),
                  reglages=cfg["reglages"], avertissement=cfg["avertissement"]),
        calendrier=dict(t1=cfg["premier_tour"], t2=cfg["second_tour"]),
        candidats={k: dict(nom=M.NAMES[k], couleur=cfg["couleurs"][k]) for k in M.CANDS},
        actuel=actuel, trajectoires=dict(semaines=weeks, series=series),
        scenarios=scen_out,
        melange=[dict(code=r.cand, p_qualif=r1(r.p_qualif), p_win=r1(r.p_win)) for r in mixed.itertuples()],
        duels=duels, instituts=inst, sondages_recents=recents, labo=labo, histoire_2022=h22,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="date de mise à jour (AAAA-MM-JJ), par défaut aujourd'hui")
    ap.add_argument("--force", action="store_true", help="ignorer la période d'interdiction (tests uniquement)")
    a = ap.parse_args()
    cfg = json.loads((ROOT / "config.json").read_text())
    today = date.fromisoformat(a.date) if a.date else date.today()
    if in_blackout(today, cfg["interdiction_publication"]) and not a.force:
        print(f"[{today}] Période d'interdiction de publication : rien n'est publié.")
        return
    out = build(today, cfg)
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    js = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    (SITE_DATA / "resultats.json").write_text(js)
    (SITE_DATA / "resultats.js").write_text("window.BAROMETRE=" + js + ";\n")
    arch = SITE_DATA / "archives"
    arch.mkdir(exist_ok=True)
    shutil.copy(SITE_DATA / "resultats.json", arch / f"{today}.json")
    idx = sorted(p.stem for p in arch.glob("20*.json"))
    (arch / "index.json").write_text(json.dumps(idx))
    m = {r["code"]: r for r in out["melange"]}
    print(f"[{today}] publié : {out['meta']['n_sondages_t1']} vagues, dernier sondage {out['meta']['dernier_sondage']}")
    print("  " + " | ".join(f"{k} qualif {m[k]['p_qualif']}% victoire {m[k]['p_win']}%" for k in list(m)[:4]))


if __name__ == "__main__":
    main()
