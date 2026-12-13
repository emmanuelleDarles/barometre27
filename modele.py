"""
Baromètre 2027 — modèle bayésien espace-état des intentions de vote.

Formulation (premier tour)
--------------------------
Pour chaque sondage s, hypothèse de candidatures c(s), institut j(s), semaine w(s),
on observe des parts p_{s,k}. On travaille en log-ratios par rapport à une
candidate de référence r (Le Pen si mesurée, sinon Mélenchon) :

    y_{s,k} = log(p_{s,k} / p_{s,r})
            = [mu_k(w) - mu_r(w)] + [h_{j,k} - h_{j,r}] + [g_{c,k} - g_{c,r}] + e_{s,k}

  mu_k(w)  opinion latente (configuration de référence : toutes candidatures présentes),
           marche aléatoire hebdomadaire : mu_k(w) = mu_k(w-1) + N(0, s_rw^2)
           -> pas d'« élan » prolongé (pas de terme de vitesse).
  h_{j,k}  biais d'institut, N(0, s_h^2), contraint à somme nulle sur les instituts.
  g_{c,k}  effet de configuration (qui se présente), N(0, s_g^2) ; nul pour la référence.
  e_{s,·}  erreur d'échantillonnage multinomiale (delta-méthode) sur un échantillon
           EFFECTIF n_eff = n * f_eff / (nb d'hypothèses du même sondage), + tau^2.

Le Pen sert de pivot : mu_LP = h_LP = g_LP = 0 (identifiabilité).
Le modèle est linéaire-gaussien : la loi a posteriori est gaussienne et calculée
exactement (pas de MCMC). Les hyperparamètres (s_rw, tau) sont choisis par
maximum de vraisemblance marginale sur une grille (Bayes empirique).

Second tour : même mécanique, en logit de la part du challenger face à Le Pen,
marche aléatoire par duel + biais d'institut communs.
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np
import pandas as pd

@dataclass
class Spec:
    """Décrit une élection : candidats (le premier = pivot), candidatures variables, référence."""
    cands: list
    names: dict
    config_cands: list
    ref_config: tuple
    always: tuple = ("OT",)      # toujours présents en plus du pivot

    @property
    def pivot(self):
        return self.cands[0]

    @property
    def free(self):
        return self.cands[1:]


CANDS = ["LP", "JLM", "DL", "EP", "RG", "GA", "BR", "OT"]  # OT = tous les autres
NAMES = {
    "LP": "Marine Le Pen", "JLM": "Jean-Luc Mélenchon", "DL": "David Lisnard",
    "EP": "Édouard Philippe", "RG": "Raphaël Glucksmann", "GA": "Gabriel Attal",
    "BR": "Bruno Retailleau", "OT": "Autres candidats",
}
FREE = CANDS[1:]                 # composantes estimées (LP = pivot)
CONFIG_CANDS = ["DL", "EP", "GA", "BR", "RG"]   # présence variable selon les hypothèses
REF_CONFIG = (1, 1, 1, 1, 1)
SPEC_2027 = Spec(CANDS, NAMES, CONFIG_CANDS, REF_CONFIG, always=("JLM", "OT"))
MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7,
          "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}


# --------------------------------------------------------------------------
# Lecture des données
# --------------------------------------------------------------------------
def parse_pct(x) -> float:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return np.nan
    s = str(x).strip().replace("%", "").replace(",", ".")
    if s == "":
        return np.nan
    total = 0.0
    for part in s.split("+"):
        part = part.strip()
        if part.startswith("<"):
            total += float(part[1:]) / 2.0
        else:
            total += float(part)
    return total


def parse_end_date(fieldwork: str) -> date:
    last = re.split(r"[–-]", fieldwork)[-1].strip()
    d, m, y = last.split()
    return date(int(y), MONTHS[m[:3]], int(d))


def load_first_round(wiki_csv: str, press_csv: str) -> pd.DataFrame:
    w = pd.read_csv(wiki_csv, dtype=str)
    rows = []
    for _, r in w.iterrows():
        vals = {k: parse_pct(r[k]) for k in ["LP", "JLM", "DL", "EP", "RG", "GA", "BR"]}
        extra = [parse_pct(r[c]) for c in w.columns[10:]]
        allvals = [v for v in list(vals.values()) + extra if not np.isnan(v)]
        total = sum(allvals)
        main = sum(v for v in vals.values() if not np.isnan(v))
        other = 100.0 - main if 96.0 <= total <= 104.0 else np.nan
        if not np.isnan(other) and other < 1.0:
            other = np.nan
        rows.append(dict(
            pollster=r["pollster"].strip(), end_date=parse_end_date(r["fieldwork"]),
            sample=float(str(r["sample"]).replace(",", "")), sample_assumed=0,
            **{f"has_{k}": int(not np.isnan(vals[k])) for k in CONFIG_CANDS},
            **vals, OT=other, total=total, source="Wikipedia (tableau des sondages)",
        ))
    df = pd.DataFrame(rows)
    # ligne dont le total s'écarte de 100 : erreur de transcription probable -> écartée
    bad = (df["total"] < 96) | (df["total"] > 104)
    df = df[~bad].copy()
    p = pd.read_csv(press_csv)
    p["end_date"] = pd.to_datetime(p["end_date"]).dt.date
    p = p.rename(columns={"Other": "OT"})
    p["total"] = np.nan
    df = pd.concat([df, p[df.columns]], ignore_index=True)
    df["config"] = list(zip(*[df[f"has_{k}"].astype(int) for k in CONFIG_CANDS]))
    # nombre d'hypothèses par vague (même institut, même date) -> partage de l'échantillon
    df["n_hyp"] = df.groupby(["pollster", "end_date"])["LP"].transform("size")
    return df


def load_polls_t1(csv) -> pd.DataFrame:
    """Charge le fichier unifié data/sondages_t1.csv (une ligne par hypothèse testée)."""
    df = pd.read_csv(csv)
    df["end_date"] = pd.to_datetime(df["end_date"]).dt.date
    for k in CONFIG_CANDS:
        df[f"has_{k}"] = df[f"has_{k}"].astype(int)
    df["config"] = list(zip(*[df[f"has_{k}"] for k in CONFIG_CANDS]))
    df["n_hyp"] = df.groupby(["pollster", "end_date"])["LP"].transform("size")
    return df


def load_polls_t2(csv) -> pd.DataFrame:
    d = pd.read_csv(csv)
    d["end_date"] = pd.to_datetime(d["end_date"]).dt.date
    d["p"] = d["pct_challenger"] / (d["pct_challenger"] + d["pct_LP"])
    return d


def load_second_round(csv: str) -> pd.DataFrame:
    d = pd.read_csv(csv)
    d["end_date"] = d["fieldwork"].map(parse_end_date)
    d["p"] = d["pct_challenger"] / (d["pct_challenger"] + d["pct_LP"])
    return d


# --------------------------------------------------------------------------
# Premier tour : construction du système linéaire
# --------------------------------------------------------------------------
@dataclass
class Layout:
    weeks: int
    pollsters: list
    configs: list
    spec: Spec = None
    idx: dict = field(default_factory=dict)
    size: int = 0

    def __post_init__(self):
        if self.spec is None:
            self.spec = SPEC_2027
        sp = self.spec
        i = 0
        for k in sp.free:
            for w in range(self.weeks):
                self.idx[("mu", k, w)] = i; i += 1
        for j in self.pollsters:
            for k in sp.free:
                self.idx[("h", j, k)] = i; i += 1
        for c in self.configs:
            if c == sp.ref_config:
                continue
            for k in sp.free:
                self.idx[("g", c, k)] = i; i += 1
        self.size = i


def present_cands(config, spec: Spec = None) -> list:
    sp = spec or SPEC_2027
    pres = dict(zip(sp.config_cands, config))
    return [k for k in sp.cands if k == sp.pivot or k in sp.always or pres.get(k, 0)
            or (k not in sp.config_cands)]


def build_observations(df, origin: date, f_eff: float, layout: Layout):
    """Retourne A (n_obs x size), y, liste de blocs de covariance (indices, matrice)."""
    sp = layout.spec
    A_rows, y, blocks = [], [], []
    for _, r in df.iterrows():
        w = (r["end_date"] - origin).days // 7
        if w < 0 or w >= layout.weeks:
            continue
        n = r["sample"] * f_eff / r["n_hyp"]
        obs = {k: r[k] / 100.0 for k in sp.cands if k in r and not pd.isna(r[k]) and r[k] > 0}
        ref = next((k for k in sp.cands if k in obs and k != "OT"), None)
        if ref is None or len(obs) < 2:
            continue
        ks = [k for k in obs if k != ref]
        start = len(y)
        for k in ks:
            row = np.zeros(layout.size)
            for cand, sign in ((k, 1.0), (ref, -1.0)):
                if cand == sp.pivot:
                    continue
                row[layout.idx[("mu", cand, w)]] += sign
                row[layout.idx[("h", r["pollster"], cand)]] += sign
                if r["config"] != sp.ref_config:
                    row[layout.idx[("g", r["config"], cand)]] += sign
            A_rows.append(row)
            y.append(np.log(obs[k] / obs[ref]))
        m = len(ks)
        C = np.full((m, m), 1.0 / (n * obs[ref]))
        C[np.diag_indices(m)] += np.array([1.0 / (n * obs[k]) for k in ks])
        blocks.append((list(range(start, start + m)), C))
    return np.array(A_rows), np.array(y), blocks


def prior_precision(layout: Layout, s_rw, s_h, s_g, s_mu0=3.0):
    Q = np.zeros((layout.size, layout.size))
    FREE = layout.spec.free
    for k in FREE:
        i0 = layout.idx[("mu", k, 0)]
        Q[i0, i0] += 1.0 / s_mu0**2
        for w in range(1, layout.weeks):
            a, b = layout.idx[("mu", k, w - 1)], layout.idx[("mu", k, w)]
            v = 1.0 / s_rw**2
            Q[a, a] += v; Q[b, b] += v; Q[a, b] -= v; Q[b, a] -= v
    for k in FREE:
        hs = [layout.idx[("h", j, k)] for j in layout.pollsters]
        for i in hs:
            Q[i, i] += 1.0 / s_h**2
        # contrainte (quasi) dure de somme nulle sur les instituts
        lam = 1e6
        for a in hs:
            for b in hs:
                Q[a, b] += lam
    for key, i in layout.idx.items():
        if key[0] == "g":
            Q[i, i] += 1.0 / s_g**2
    return Q


def noise_cov(n_obs, blocks, tau):
    R = np.zeros((n_obs, n_obs))
    for ids, C in blocks:
        R[np.ix_(ids, ids)] = C
    R[np.diag_indices(n_obs)] += tau**2
    return R


def gaussian_posterior(A, y, R, Qp):
    Ri = np.linalg.inv(R)
    Q = Qp + A.T @ Ri @ A
    L = np.linalg.cholesky(Q)
    b = A.T @ Ri @ y
    mean = np.linalg.solve(Q, b)
    return mean, Q, L


def log_marginal(A, y, R, Qp):
    Sp = np.linalg.inv(Qp)
    S = R + A @ Sp @ A.T
    sign, logdet = np.linalg.slogdet(S)
    return -0.5 * (y @ np.linalg.solve(S, y) + logdet + len(y) * np.log(2 * np.pi))


@dataclass
class FirstRoundFit:
    layout: Layout
    mean: np.ndarray
    chol_Q: np.ndarray
    s_rw: float
    tau: float
    s_h: float
    s_g: float
    origin: date
    loglik_grid: pd.DataFrame
    n_obs: int

    def draws(self, n, rng):
        z = rng.standard_normal((self.layout.size, n))
        # theta = mean + L^{-T} z  (L L^T = Q)
        return (self.mean[:, None] + np.linalg.solve(self.chol_Q.T, z)).T

    def mu(self, theta, k, w):
        if k == self.layout.spec.pivot:
            return np.zeros(theta.shape[0])
        return theta[:, self.layout.idx[("mu", k, w)]]

    def gamma(self, theta, config, k, rng=None):
        if k == self.layout.spec.pivot or config == self.layout.spec.ref_config:
            return np.zeros(theta.shape[0])
        key = ("g", config, k)
        if key in self.layout.idx:
            return theta[:, self.layout.idx[key]]
        return rng.normal(0, self.s_g, theta.shape[0])   # configuration jamais observée : a priori

    def shares(self, theta, config, w, rng=None):
        pres = present_cands(config, self.layout.spec)
        logits = np.column_stack([self.mu(theta, k, w) + self.gamma(theta, config, k, rng) for k in pres])
        logits -= logits.max(axis=1, keepdims=True)
        e = np.exp(logits)
        return pres, e / e.sum(axis=1, keepdims=True)


def fit_first_round(df, origin, current_week, extra_configs=(), f_eff=0.55, spec: Spec = None,
                    s_h=0.08, s_g=0.5, grid_rw=(0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30),
                    grid_tau=(0.0, 0.01, 0.02, 0.04, 0.06, 0.09)):
    spec = spec or SPEC_2027
    pollsters = sorted(df["pollster"].unique())
    configs = sorted(set(df["config"]) | set(extra_configs) | {spec.ref_config})
    layout = Layout(weeks=current_week + 1, pollsters=pollsters, configs=configs, spec=spec)
    A, y, blocks = build_observations(df, origin, f_eff, layout)
    res = []
    for s_rw, tau in itertools.product(grid_rw, grid_tau):
        Qp = prior_precision(layout, s_rw, s_h, s_g)
        R = noise_cov(len(y), blocks, tau)
        res.append(dict(s_rw=s_rw, tau=tau, loglik=log_marginal(A, y, R, Qp)))
    grid = pd.DataFrame(res).sort_values("loglik", ascending=False)
    best = grid.iloc[0]
    Qp = prior_precision(layout, best.s_rw, s_h, s_g)
    R = noise_cov(len(y), blocks, best.tau)
    mean, Q, L = gaussian_posterior(A, y, R, Qp)
    return FirstRoundFit(layout, mean, L, float(best.s_rw), float(best.tau), s_h, s_g,
                         origin, grid, len(y))


# --------------------------------------------------------------------------
# Second tour : duels face à Le Pen
# --------------------------------------------------------------------------
@dataclass
class SecondRoundFit:
    pivot: str
    challengers: list
    pollsters: list
    weeks: int
    mean: np.ndarray
    chol_Q: np.ndarray
    idx: dict
    s_rw: float
    tau: float
    s_nu0: float
    loglik_grid: pd.DataFrame

    def draw_current(self, X, n, rng):
        """Logit de la part du challenger X à la semaine courante (tirages a posteriori)."""
        if X not in self.challengers:
            return None
        z = rng.standard_normal((len(self.mean), n))
        th = self.mean[:, None] + np.linalg.solve(self.chol_Q.T, z)
        return th[self.idx[("nu", X, self.weeks - 1)], :]


def fit_second_round(d, origin, current_week, pivot="LP", f_eff=0.55, s_h=0.04, s_nu0=1.0,
                     grid_rw=(0.005, 0.01, 0.02, 0.04, 0.06), grid_tau=(0.0, 0.02, 0.04, 0.06)):
    chall = sorted(d["challenger"].unique())
    polls = sorted(d["pollster"].unique())
    W = current_week + 1
    idx, i = {}, 0
    for X in chall:
        for w in range(W):
            idx[("nu", X, w)] = i; i += 1
    for j in polls:
        idx[("h", j)] = i; i += 1
    P = i
    A, y, var = [], [], []
    for _, r in d.iterrows():
        w = (r["end_date"] - origin).days // 7
        if not 0 <= w < W:
            continue
        row = np.zeros(P)
        row[idx[("nu", r["challenger"], w)]] = 1.0
        row[idx[("h", r["pollster"])]] = 1.0
        n = r["sample"] * f_eff
        A.append(row); y.append(np.log(r["p"] / (1 - r["p"])))
        var.append(1.0 / (n * r["p"] * (1 - r["p"])))
    A, y, var = np.array(A), np.array(y), np.array(var)

    def prior(s_rw):
        Q = np.zeros((P, P))
        for X in chall:
            a0 = idx[("nu", X, 0)]
            Q[a0, a0] += 1 / s_nu0**2
            for w in range(1, W):
                a, b = idx[("nu", X, w - 1)], idx[("nu", X, w)]
                v = 1 / s_rw**2
                Q[a, a] += v; Q[b, b] += v; Q[a, b] -= v; Q[b, a] -= v
        hs = [idx[("h", j)] for j in polls]
        for a in hs:
            Q[a, a] += 1 / s_h**2
            for b in hs:
                Q[a, b] += 1e6
        return Q

    res = []
    for s_rw, tau in itertools.product(grid_rw, grid_tau):
        res.append(dict(s_rw=s_rw, tau=tau,
                        loglik=log_marginal(A, y, np.diag(var + tau**2), prior(s_rw))))
    grid = pd.DataFrame(res).sort_values("loglik", ascending=False)
    b = grid.iloc[0]
    mean, Q, L = gaussian_posterior(A, y, np.diag(var + b.tau**2), prior(b.s_rw))
    return SecondRoundFit(pivot, chall, polls, W, mean, L, idx, float(b.s_rw), float(b.tau), s_nu0, grid)


# --------------------------------------------------------------------------
# Projection jusqu'au scrutin
# --------------------------------------------------------------------------
@dataclass
class ForecastSettings:
    rmse_t1_at_20pct: float = 8.0   # erreur-type (pts) d'un candidat à 20 % à ~4 mois du vote ; mesurée à 8,1 sur 2017+2022 (backtest.py)
    t_df: float = 5.0               # queues épaisses (Student) : effondrements / percées
    sd_t2_common: float = 3.0       # dérive commune de Le Pen dans tous les duels (pts)
    sd_t2_specific: float = 2.5     # dérive propre à chaque duel (pts)
    n_sims: int = 40000
    seed: int = 2027


def student(rng, df, size):
    x = rng.standard_t(df, size)
    return x / np.sqrt(df / (df - 2))       # variance unitaire


def simulate(fr: FirstRoundFit, sr: SecondRoundFit, scenarios: dict, st: ForecastSettings):
    """scenarios : {nom: (config, poids)}. Retourne un DataFrame de résultats par scénario."""
    rng = np.random.default_rng(st.seed)
    sp = fr.layout.spec
    P0 = sr.pivot            # pivot des duels de second tour
    w_now = fr.layout.weeks - 1
    c = st.rmse_t1_at_20pct / 100.0 / np.sqrt(0.2 * 0.8)
    out, per_scen = [], {}
    for name, (config, weight) in scenarios.items():
        th = fr.draws(st.n_sims, rng)
        pres, p = fr.shares(th, config, w_now, rng)
        now_mean = dict(zip(pres, p.mean(axis=0)))
        shock = c * np.sqrt(p * (1 - p)) * student(rng, st.t_df, p.shape)
        q = np.clip(p + shock, 0.002, None)
        q /= q.sum(axis=1, keepdims=True)
        cand_cols = [i for i, k in enumerate(pres) if k != "OT"]
        names = [pres[i] for i in cand_cols]
        qc = q[:, cand_cols]
        order = np.argsort(-qc, axis=1)
        first, second = order[:, 0], order[:, 1]
        qual = {k: np.mean((first == i) | (second == i)) for i, k in enumerate(names)}
        # second tour
        common = rng.normal(0, st.sd_t2_common / 100.0, st.n_sims)
        nu_draw = {X: sr.draw_current(X, st.n_sims, rng) for X in names if X != P0}
        win = {k: np.zeros(st.n_sims) for k in names}
        unmodeled = np.zeros(st.n_sims, bool)
        A_name = np.array(names)[first]
        B_name = np.array(names)[second]
        for X in names:
            if X == P0:
                continue
            m = ((A_name == P0) & (B_name == X)) | ((A_name == X) & (B_name == P0))
            if not m.any():
                continue
            nd = nu_draw[X]
            if nd is None:
                unmodeled |= m
                continue
            pX = 1 / (1 + np.exp(-nd)) + common + rng.normal(0, st.sd_t2_specific / 100.0, st.n_sims)
            xw = m & (pX > 0.5)
            lw = m & (pX <= 0.5)
            win[X][xw] = 1
            win[P0][lw] = 1
        no_lp = (A_name != P0) & (B_name != P0)
        unmodeled |= no_lp
        # duel non modélisé : pile ou face, signalé
        coin = rng.random(st.n_sims) < 0.5
        for k in names:
            win[k][unmodeled & (((A_name == k) & coin) | ((B_name == k) & ~coin))] = 1
        for k in names:
            out.append(dict(scenario=name, weight=weight, cand=k,
                            share_now=now_mean[k], share_now_lo=np.quantile(p[:, pres.index(k)], 0.05),
                            share_now_hi=np.quantile(p[:, pres.index(k)], 0.95),
                            share_vote_lo=np.quantile(q[:, pres.index(k)], 0.05),
                            share_vote_hi=np.quantile(q[:, pres.index(k)], 0.95),
                            p_qualif=qual[k], p_win=win[k].mean()))
        per_scen[name] = dict(unmodeled=float(unmodeled.mean()),
                              finalistes=pd.Series([" / ".join(sorted(t)) for t in zip(A_name, B_name)])
                              .value_counts(normalize=True).head(6).round(3).to_dict())
    res = pd.DataFrame(out)
    return res, per_scen


def mix(res: pd.DataFrame, spec: Spec = None) -> pd.DataFrame:
    spec = spec or SPEC_2027
    w = res.groupby("scenario")["weight"].first()
    w = w / w.sum()
    rows = []
    for k in [c for c in spec.cands if c != "OT"]:
        sub = res[res.cand == k].set_index("scenario")
        pq = sum(w[s] * sub.loc[s, "p_qualif"] if s in sub.index else 0 for s in w.index)
        pw = sum(w[s] * sub.loc[s, "p_win"] if s in sub.index else 0 for s in w.index)
        rows.append(dict(cand=k, p_qualif=pq, p_win=pw))
    return pd.DataFrame(rows).sort_values("p_win", ascending=False)
