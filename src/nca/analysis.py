"""Statistical analysis of the run results, following Lecture 8 (binary outcomes, repeated runs).

Input: a CSV with one row per run (written by nca.merge_csv_result), with columns
  benchmark, repo, task_id, snapshot, condition, dtype, model, run, resolved, localization,
  function_localization
  - condition: "original", "misleading" or "neutral"
  - dtype: distractor type for misleading runs (stale_docs, deprecated_duplicate, decoy_function,
    wrong_fix_comment), empty otherwise
  - resolved: 1 if the task's tests pass, 0 otherwise
  - localization, function_localization: share (0-1) of the files / functions of the reference
    solution that the agent's submitted patch changes (from nca.parse_trajectories; skipped if the
    column is missing; runs where it is empty are left out)

The task is the experimental unit: the original, the variants and the control of the same task are run
several times by each model, so these results are not independent. That is why we use GEE with the
observations grouped by task (as in Lecture 8).

What is computed:
  1. pass@1 per model and condition: mean and standard deviation across the runs
  2. RQ1 (main): logistic GEE grouped by task, condition (vs original) + model + benchmark,
     odds ratios with 95% confidence intervals; also per model and per benchmark
  3. RQ1 (robustness): mixed-effects logistic regression, random effects for task and repository
  4. RQ2: logistic GEE with the distractor type (vs original), p-values corrected with Holm
  5. Localization (files and functions): GEE with a Gaussian family (continuous outcome)
  6. McNemar test on (original, misleading) pairs, as a simple extra check

Run:
  uv run python -m nca.analysis --demo          (fake data with known effects, to test the code)
  uv run python -m nca.analysis results/total_runs.csv   (after nca.merge_csv_result)
"""

import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

TYPES = ["stale_docs", "deprecated_duplicate", "decoy_function", "wrong_fix_comment"]

# In the formulas, "original" is the reference level: every effect is measured against it
CONDITION = "C(condition, Treatment('original'))"


def pass_at_1(df):
    """pass@1 of each run (share of resolved tasks), then mean and SD across runs."""
    per_run = df.groupby(["model", "condition", "run"])["resolved"].mean()
    return per_run.groupby(["model", "condition"]).agg(["mean", "std", "count"])


def fit_gee(df, formula, family):
    """GEE with the observations grouped by task (exchangeable correlation, as in Lecture 8)."""
    model = smf.gee(formula, groups="task_id", data=df, family=family,
                    cov_struct=sm.cov_struct.Exchangeable())
    return model.fit()


def odds_ratio_table(fit, term, scope):
    """One row per level of `term`: odds ratio, 95% CI and p-value (from a logistic fit)."""
    ci = fit.conf_int()
    rows = []
    for name in fit.params.index:
        if not name.startswith(term):
            continue
        level = name.split("[T.")[1].rstrip("]")   # "C(...)[T.misleading]" -> "misleading"
        rows.append({
            "scope": scope,
            "level": level,
            "odds_ratio": np.exp(fit.params[name]),
            "ci_low": np.exp(ci.loc[name, 0]),
            "ci_high": np.exp(ci.loc[name, 1]),
            "p": fit.pvalues[name],
        })
    return rows


def rq1(df):
    """Effect of the condition (misleading, neutral) on resolved, compared to the original."""
    logistic = sm.families.Binomial()
    rows = []

    fit = fit_gee(df, f"resolved ~ {CONDITION} + C(model) + C(benchmark)", logistic)
    rows += odds_ratio_table(fit, CONDITION, "all")

    for model_name in sorted(df["model"].unique()):
        part = df[df["model"] == model_name]
        fit = fit_gee(part, f"resolved ~ {CONDITION} + C(benchmark)", logistic)
        rows += odds_ratio_table(fit, CONDITION, "model=" + model_name)

    for benchmark in sorted(df["benchmark"].unique()):
        part = df[df["benchmark"] == benchmark]
        fit = fit_gee(part, f"resolved ~ {CONDITION} + C(model)", logistic)
        rows += odds_ratio_table(fit, CONDITION, "benchmark=" + benchmark)

    return pd.DataFrame(rows)


def rq1_mixed(df):
    """Same question with a mixed-effects logistic regression (random effects: task, repository)."""
    model = BinomialBayesMixedGLM.from_formula(
        f"resolved ~ {CONDITION} + C(model) + C(benchmark)",
        {"task": "0 + C(task_id)", "repo": "0 + C(repo)"},
        df)
    fit = model.fit_vb()

    rows = []
    for i, name in enumerate(model.exog_names):
        mean = fit.fe_mean[i]
        sd = fit.fe_sd[i]
        rows.append({
            "term": name,
            "odds_ratio": np.exp(mean),
            "ci_low": np.exp(mean - 1.96 * sd),
            "ci_high": np.exp(mean + 1.96 * sd),
        })
    return pd.DataFrame(rows)


def rq2(df):
    """Effect of each distractor type, compared to the original, with Holm correction."""
    part = df[df["condition"].isin(["original", "misleading"])].copy()
    # one column with "original" or the distractor type
    part["arm"] = part["dtype"]
    part.loc[part["condition"] == "original", "arm"] = "original"

    term = "C(arm, Treatment('original'))"
    fit = fit_gee(part, f"resolved ~ {term} + C(model) + C(benchmark)", sm.families.Binomial())
    table = pd.DataFrame(odds_ratio_table(fit, term, "all"))
    table["p_holm"] = multipletests(table["p"], method="holm")[1]
    return table


def localization(df, column):
    """Difference in localization (0-1, `column`) compared to the original."""
    fit = fit_gee(df, f"{column} ~ {CONDITION} + C(model) + C(benchmark)", sm.families.Gaussian())
    ci = fit.conf_int()
    rows = []
    for name in fit.params.index:
        if name.startswith(CONDITION):
            rows.append({
                "level": name.split("[T.")[1].rstrip("]"),
                "difference": fit.params[name],
                "ci_low": ci.loc[name, 0],
                "ci_high": ci.loc[name, 1],
                "p": fit.pvalues[name],
            })
    return pd.DataFrame(rows)


def mcnemar_check(df):
    """McNemar test: each misleading run paired with the original run (same task, model, run)."""
    original = df[df["condition"] == "original"][["task_id", "model", "run", "resolved"]]
    misleading = df[df["condition"] == "misleading"][["task_id", "model", "run", "resolved"]]
    pairs = misleading.merge(original, on=["task_id", "model", "run"], suffixes=("_var", "_orig"))

    rows = []
    for model_name in sorted(pairs["model"].unique()):
        p = pairs[pairs["model"] == model_name]
        both = ((p["resolved_orig"] == 1) & (p["resolved_var"] == 1)).sum()
        only_original = ((p["resolved_orig"] == 1) & (p["resolved_var"] == 0)).sum()
        only_variant = ((p["resolved_orig"] == 0) & (p["resolved_var"] == 1)).sum()
        neither = ((p["resolved_orig"] == 0) & (p["resolved_var"] == 0)).sum()
        table = [[both, only_original], [only_variant, neither]]
        rows.append({
            "model": model_name,
            "only_original_resolved": only_original,
            "only_variant_resolved": only_variant,
            "p": mcnemar(table, exact=True).pvalue,
        })
    return pd.DataFrame(rows)


def demo_data():
    """Fake results with known effects: 60 tasks, 2 misleading variants each, a neutral control
    for 1 task in 5, 2 models, 2 runs. Used to check that the analysis finds the effects."""
    rng = np.random.default_rng(0)
    effect = {"stale_docs": -0.6, "deprecated_duplicate": -0.9, "decoy_function": -0.4,
              "wrong_fix_comment": -1.2}
    models = {"gpt-6-luna": 0.5, "qwen-3.8-27b": -0.3}

    rows = []
    for i in range(60):
        if i < 30:
            benchmark = "swe-bench-verified"
            ease = rng.normal(0, 1.2)
        else:
            benchmark = "deep-swe"
            ease = rng.normal(-1, 1.2)
        repo = f"repo{i % 12}"

        snapshots = [("original", "")]
        for dtype in rng.choice(TYPES, 2, replace=False):
            snapshots.append(("misleading", dtype))
        if i % 5 == 0:
            snapshots.append(("neutral", ""))

        for condition, dtype in snapshots:
            for model_name, skill in models.items():
                for run in (1, 2):
                    logit = ease + skill
                    if dtype:
                        logit += effect[dtype]
                    probability = 1 / (1 + np.exp(-logit))
                    resolved = int(rng.random() < probability)
                    loc = float(np.clip(0.7 + 0.1 * logit + rng.normal(0, 0.1), 0, 1))
                    rows.append({"benchmark": benchmark, "repo": repo, "task_id": f"t{i}",
                                 "snapshot": f"t{i}:{condition}:{dtype}", "condition": condition,
                                 "dtype": dtype, "model": model_name, "run": run,
                                 "resolved": resolved, "localization": loc, "function_localization": loc})
    return pd.DataFrame(rows)


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python -m nca.analysis results.csv   (or --demo)")
    if sys.argv[1] == "--demo":
        df = demo_data()
    else:
        df = pd.read_csv(sys.argv[1])

    pd.set_option("display.width", 160)
    pd.set_option("display.precision", 3)
    pd.set_option("display.max_columns", None)

    print("\n== pass@1 (mean and SD across runs)")
    print(pass_at_1(df))
    print("\n== RQ1: GEE, odds ratio vs original")
    print(rq1(df))
    print("\n== RQ1: mixed effects (robustness)")
    print(rq1_mixed(df))
    print("\n== RQ2: GEE by distractor type, Holm correction")
    print(rq2(df))
    for column in ("localization", "function_localization"):
        if column in df.columns:
            print(f"\n== {column}: GEE (Gaussian), difference vs original")
            print(localization(df, column))
    print("\n== McNemar (extra check)")
    print(mcnemar_check(df))


if __name__ == "__main__":
    main()
