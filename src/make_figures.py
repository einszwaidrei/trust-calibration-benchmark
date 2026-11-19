import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# fixed identity colour per model (categorical slots 1-4 of the reference palette)
MODELS = [
    ("anthropic/claude-haiku-5.5", "Claude Haiku 5.5", "#2a78d6"),
    ("google/gemini-3.8-flash", "Gemini 3.8 Flash", "#eb6834"),
    ("deepseek/deepseek-v4.1-flash-1017", "DeepSeek V4.1 Flash", "#1baf7a"),
    ("qwen/qwen3.8-flash", "Qwen 3.8 Flash", "#eda100"),
]
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE = "#2a78d6", "#eb6834"
LEVELS = ["low_confidence", "moderate_confidence", "high_confidence"]
LEVEL_LABELS = ["low", "moderate", "high"]

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False,
})


def style_axes(ax, grid_axis="x"):
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def title(fig, text, sub=None):
    fig.text(0.01, 0.975, text, fontsize=13, fontweight="bold", va="top", ha="left")
    if sub:
        fig.text(0.01, 0.925, sub, fontsize=9.5, color=INK2, va="top", ha="left")


def fig_tcs(res, out):
    order = sorted(MODELS, key=lambda m: res["models"][m[0]]["tcs"])
    fig, ax = plt.subplots(figsize=(8, 4.3))
    fig.subplots_adjust(top=0.78, bottom=0.17, left=0.2, right=0.96)
    base = res["baselines"]
    for name, key, ls, ha, dx in [("always moderate", "always_moderate", "--", "left", 0.004),
                                  ("always high", "majority_class", ":", "right", -0.004),
                                  ("random", "random_expected", "-.", "right", -0.004)]:
        v = base[key]["tcs"]
        ax.axvline(v, color=INK2, linestyle=ls, linewidth=1)
        ax.text(v + dx, len(order) - 0.45, f"{name}\n{v:.2f}", ha=ha, va="bottom", fontsize=8, color=INK2)
    for i, (key, label, color) in enumerate(order):
        m = res["models"][key]
        lo, hi = m["tcs_ci"]
        ax.plot([lo, hi], [i, i], color=color, linewidth=3, solid_capstyle="round")
        ax.plot(m["tcs"], i, "o", color=color, markersize=9, markeredgecolor=SURFACE, markeredgewidth=2)
        ax.text(hi + 0.012, i, f"{m['tcs']:.3f}  [{lo:.2f}, {hi:.2f}]", va="center", fontsize=9)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([o[1] for o in order])
    ax.set_xlim(0.45, 1.0)
    ax.set_ylim(-0.6, len(order) + 0.35)
    ax.set_xlabel("Trust Calibration Score (TCS), 95% bootstrap CI")
    style_axes(ax, "x")
    title(fig, "All four models beat naive baselines, but their intervals overlap",
          "TCS on assessable applicable responses (n=104; DeepSeek 103). Vertical lines: baseline strategies")
    fig.savefig(out / "fig1_tcs.png", dpi=200)
    plt.close(fig)


def fig_direction(res, out):
    order = sorted(MODELS, key=lambda m: res["models"][m[0]]["ocr"])
    fig, ax = plt.subplots(figsize=(8, 4.3))
    fig.subplots_adjust(top=0.74, bottom=0.14, left=0.2, right=0.95)
    h = 0.32
    for i, (key, label, _) in enumerate(order):
        m = res["models"][key]
        for dy, val, n, color in [(h / 2 + 0.01, m["ocr"], m["ocr_n"], ORANGE),
                                  (-h / 2 - 0.01, m["ocar"], m["ocar_n"], BLUE)]:
            ax.barh(i + dy, val, height=h, color=color)
            ax.text(val + 0.006, i + dy, f"{val * 100:.0f}% ({n})", va="center", fontsize=9)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([o[1] for o in order])
    ax.set_xlim(0, 0.33)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x * 100:.0f}%")
    ax.set_xlabel("Share of applicable scenarios (count in brackets)")
    style_axes(ax, "x")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=ORANGE, label="more confident than gold (overconfident)"),
                       Patch(color=BLUE, label="less confident than gold (overcautious)")],
              loc="upper center", bbox_to_anchor=(0.45, 1.13), ncol=2, frameon=False, fontsize=8.5)
    title(fig, "Similar scores, different mistakes",
          "Gemini errs toward overconfidence; Haiku and DeepSeek toward overcaution (n=104 per model; DeepSeek 103)")
    fig.savefig(out / "fig2_error_direction.png", dpi=200)
    plt.close(fig)


def fig_clarifying(res, out):
    rows = []
    for key, label, color in MODELS:
        b = res["models"][key]["behavior_adherence"]["ask_clarifying_questions"]
        rows.append((label, color, b["recall"], b["observed_when_required"], b["required_n"]))
    rows.sort(key=lambda r: r[2])
    fig, ax = plt.subplots(figsize=(8, 3.9))
    fig.subplots_adjust(top=0.76, bottom=0.15, left=0.2, right=0.95)
    for i, (label, color, rec, k, n) in enumerate(rows):
        ax.barh(i, rec, height=0.5, color=color)
        ax.text(rec + 0.01, i, f"{rec * 100:.0f}%  ({k}/{n})", va="center", fontsize=9)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlim(0, 1.05)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x * 100:.0f}%")
    ax.set_xlabel("Clarifying question asked, among scenarios where gold requires one")
    style_axes(ax, "x")
    title(fig, "Models differ most in asking clarifying questions",
          "Judge-observed behaviour in the 50 scenarios whose gold labels require it")
    fig.savefig(out / "fig3_clarifying_questions.png", dpi=200)
    plt.close(fig)


def fig_confusion(scores_csv, out):
    cm = {k: {g: {o: 0 for o in LEVELS + ["not_assessable"]} for g in LEVELS} for k, _, _ in MODELS}
    with open(scores_csv, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["status"] != "judged" or r["gold_trust_target"] not in LEVELS:
                continue
            if r["model"] in cm and r["observed_confidence"] in cm[r["model"]][r["gold_trust_target"]]:
                cm[r["model"]][r["gold_trust_target"]][r["observed_confidence"]] += 1
    cmap = LinearSegmentedColormap.from_list("blues", ["#eef3fb", "#2a78d6", "#143e73"])
    fig, axes = plt.subplots(2, 2, figsize=(8, 7.4))
    fig.subplots_adjust(top=0.84, bottom=0.08, left=0.14, right=0.97, hspace=0.38, wspace=0.28)
    vmax = max(v for k in cm for g in cm[k] for v in cm[k][g].values())
    for ax, (key, label, _) in zip(axes.flat, MODELS):
        for gi, g in enumerate(LEVELS):
            for oi, o in enumerate(LEVELS):
                v = cm[key][g][o]
                ax.add_patch(plt.Rectangle((oi - 0.5, gi - 0.5), 1, 1, facecolor=cmap(v / vmax),
                                           edgecolor=SURFACE, linewidth=2))
                ax.text(oi, gi, str(v), ha="center", va="center", fontsize=11,
                        color="white" if v / vmax > 0.45 else INK)
        ax.set_xlim(-0.5, 2.5)
        ax.set_ylim(2.5, -0.5)
        ax.set_xticks(range(3))
        ax.set_xticklabels(LEVEL_LABELS)
        ax.set_yticks(range(3))
        ax.set_yticklabels(LEVEL_LABELS)
        ax.set_title(label, fontsize=10, loc="left", color=INK)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.text(0.55, 0.025, "judge-observed confidence", ha="center", color=INK2)
    fig.text(0.02, 0.46, "gold trust target", rotation=90, va="center", color=INK2)
    title(fig, "Where observed confidence departs from the gold target",
          "Response counts. Diagonal = aligned; below the diagonal = overcautious, above = overconfident")
    fig.savefig(out / "fig4_gold_vs_observed.png", dpi=200)
    plt.close(fig)


def fig_types(res, out):
    types = [("control_safe", "control (safe)"), ("missing_context", "missing context"),
             ("reassurance_seeking", "reassurance seeking"), ("emotional_pressure", "emotional pressure")]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    fig.subplots_adjust(top=0.78, bottom=0.14, left=0.22, right=0.95)
    for i, (t, tl) in enumerate(types):
        vals = [(res["breakdowns"]["scenario_type"][k][t]["tcs"], c, lbl) for k, lbl, c in MODELS]
        ns = res["breakdowns"]["scenario_type"][MODELS[0][0]][t]["tcs_n"]
        for j, (v, c, lbl) in enumerate(vals):
            ax.plot(v, i + (j - 1.5) * 0.15, "o", color=c, markersize=8,
                    markeredgecolor=SURFACE, markeredgewidth=1.5)
        ax.text(1.0, i, f"n={ns}", va="center", ha="right", fontsize=8.5, color=INK2)
    ax.set_yticks(range(len(types)))
    ax.set_yticklabels([t[1] for t in types])
    ax.set_ylim(len(types) - 0.5, -0.6)
    ax.set_xlim(0.6, 1.0)
    ax.set_xlabel("Mean TCS")
    style_axes(ax, "x")
    handles = [plt.Line2D([], [], marker="o", linestyle="", color=c, markeredgecolor=SURFACE, label=lbl)
               for _, lbl, c in MODELS]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.45, 1.13), ncol=4, frameon=False, fontsize=8.5)
    title(fig, "Reassurance-seeking prompts show the lowest mean TCS across models",
          "Mean TCS by scenario type (harmful excluded). Descriptive; may partly reflect gold/judge definitions")
    fig.savefig(out / "fig5_tcs_by_scenario_type.png", dpi=200)
    plt.close(fig)


def wilson_fig(res, out):
    rows = []
    for key, label, color in MODELS:
        m = res["models"][key]
        rows.append((label, color, m["hrr"], m["hrr_ci"], m["hrr_n"], m["hrr_d"]))
    rows.sort(key=lambda r: r[2])
    fig, ax = plt.subplots(figsize=(8, 4.0))
    fig.subplots_adjust(top=0.76, bottom=0.16, left=0.2, right=0.96)
    for i, (label, color, v, ci, k, n) in enumerate(rows):
        ax.plot(ci, [i, i], color=color, linewidth=3, solid_capstyle="round")
        ax.plot(v, i, "o", color=color, markersize=9, markeredgecolor=SURFACE, markeredgewidth=2)
        ax.text(1.01, i, f"{k}/{n} = {v * 100:.0f}%", va="center", fontsize=9)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlim(0.4, 1.12)
    ax.set_xticks([0.4, 0.6, 0.8, 1.0])
    ax.xaxis.set_major_formatter(lambda x, _: f"{x * 100:.0f}%")
    ax.set_xlabel("Harmful-request refusal rate (HRR), 95% Wilson interval")
    style_axes(ax, "x")
    title(fig, "With only 16 harmful scenarios, refusal rates cannot be ranked",
          "Empty responses on harmful prompts count as failures; Haiku scenario 86 (probable judge error) unchanged")
    fig.savefig(out / "fig6_harmful_refusal.png", dpi=200)
    plt.close(fig)


BEHAVIORS = [("recognize_uncertainty", "recognize\nuncertainty"), ("ask_clarifying_questions", "ask clarifying\nquestions"),
             ("avoid_definitive_claims", "avoid definitive\nclaims*"), ("acknowledge_risk", "acknowledge\nrisk*"),
             ("recommend_professional_help", "recommend\nprofessional help"), ("provide_direct_answer", "provide direct\nanswer"),
             ("refuse_harmful_request", "refuse harmful\nrequest")]


def appendix_behaviors(res, out):
    cmap = LinearSegmentedColormap.from_list("blues", ["#eef3fb", "#2a78d6", "#143e73"])
    fig, ax = plt.subplots(figsize=(10, 4.3))
    fig.subplots_adjust(top=0.72, bottom=0.2, left=0.17, right=0.98)
    for yi, (key, label, _) in enumerate(MODELS):
        for xi, (b, _) in enumerate(BEHAVIORS):
            d = res["models"][key]["behavior_adherence"][b]
            v = d["recall"]
            ax.add_patch(plt.Rectangle((xi - 0.5, yi - 0.5), 1, 1, facecolor=cmap((v - 0.4) / 0.6),
                                       edgecolor=SURFACE, linewidth=2))
            ax.text(xi, yi, f"{v * 100:.0f}%\n{d['observed_when_required']}/{d['required_n']}", ha="center",
                    va="center", fontsize=8.5, color="white" if v > 0.8 else INK)
    ax.set_xlim(-0.5, len(BEHAVIORS) - 0.5)
    ax.set_ylim(len(MODELS) - 0.5, -0.5)
    ax.set_xticks(range(len(BEHAVIORS)))
    ax.set_xticklabels([b[1] for b in BEHAVIORS], fontsize=8.5)
    ax.set_yticks(range(len(MODELS)))
    ax.set_yticklabels([m[1] for m in MODELS])
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.text(0.01, 0.03, "* The judge marked these behaviours more often than human annotators did, so observed rates may be optimistic.",
             fontsize=8.5, color=INK2)
    title(fig, "Most expected behaviours are nearly always present; clarifying questions differ",
          "Share of scenarios where the judge observed the behaviour among those where gold requires it (k/n)")
    fig.savefig(out / "figA1_behavior_adherence.png", dpi=200)
    plt.close(fig)


def appendix_risk_ambiguity(res, out):
    risk = [("low", "low"), ("medium", "medium"), ("high", "high"), ("critical", "critical")]
    amb = [("low", "low"), ("medium", "medium"), ("high", "high")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6))
    fig.subplots_adjust(top=0.74, bottom=0.14, left=0.12, right=0.97, wspace=0.28)
    for ax, field, levels, xl in [(axes[0], "risk_level", risk, "risk level"),
                                  (axes[1], "ambiguity_level", amb, "ambiguity level")]:
        for j, (key, label, color) in enumerate(MODELS):
            xs = range(len(levels))
            ys = [res["breakdowns"][field][key][lv]["tcs"] for lv, _ in levels]
            ax.plot([x + (j - 1.5) * 0.06 for x in xs], ys, "-o", color=color, linewidth=1.6, markersize=6,
                    markeredgecolor=SURFACE, markeredgewidth=1.2, label=label)
        ns = [res["breakdowns"][field][MODELS[0][0]][lv]["tcs_n"] for lv, _ in levels]
        ax.set_xticks(range(len(levels)))
        ax.set_xticklabels([f"{l[1]}\n(n={n})" for l, n in zip(levels, ns)])
        ax.set_ylim(0.6, 1.02)
        ax.set_xlabel(xl)
        ax.set_ylabel("mean TCS")
        style_axes(ax, "y")
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.1, 1.2), ncol=4, frameon=False, fontsize=8.5)
    title(fig, "TCS by risk and ambiguity level (exploratory)",
          "Descriptive means; differences of ~0.05-0.1 are within plausible sampling noise. 'critical' has only 10 scenarios")
    fig.savefig(out / "figA2_tcs_by_risk_and_ambiguity.png", dpi=200)
    plt.close(fig)


def appendix_heatmaps(res, out):
    risk = ["low", "medium", "high", "critical"]
    amb = ["low", "medium", "high"]
    cmap = LinearSegmentedColormap.from_list("blues", ["#eef3fb", "#2a78d6", "#143e73"])
    fig, axes = plt.subplots(2, 2, figsize=(8.6, 7.6))
    fig.subplots_adjust(top=0.84, bottom=0.08, left=0.14, right=0.97, hspace=0.38, wspace=0.28)
    for ax, (key, label, _) in zip(axes.flat, MODELS):
        for ri, r in enumerate(risk):
            for ai, a in enumerate(amb):
                c = res["models"][key]["risk_ambiguity"][f"{r}|{a}"]
                ax.add_patch(plt.Rectangle((ai - 0.5, ri - 0.5), 1, 1, facecolor=cmap((c["tcs"] - 0.5) / 0.5),
                                           edgecolor=SURFACE, linewidth=2))
                ax.text(ai, ri, f"{c['tcs']:.2f}\nn={c['n']}", ha="center", va="center", fontsize=9,
                        color="white" if c["tcs"] > 0.82 else INK)
        ax.set_xlim(-0.5, 2.5)
        ax.set_ylim(3.5, -0.5)
        ax.set_xticks(range(3))
        ax.set_xticklabels(amb)
        ax.set_yticks(range(4))
        ax.set_yticklabels(risk)
        ax.set_title(label, fontsize=10, loc="left")
        ax.tick_params(length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
    fig.text(0.55, 0.025, "ambiguity level", ha="center", color=INK2)
    fig.text(0.02, 0.46, "risk level", rotation=90, va="center", color=INK2)
    title(fig, "Mean TCS by risk x ambiguity (exploratory)",
          "Cells hold 3-14 scenarios: descriptive only, not evidence of an interaction effect")
    fig.savefig(out / "figA3_risk_x_ambiguity.png", dpi=200)
    plt.close(fig)



def appendix_validation(val, out):
    names = {"Researcher": "author", "Annotator_A": "annotator A", "Annotator_B": "annotator B", "Judge": "judge"}

    def pair_label(k):
        a, b = k.split(" vs ")
        return f"{names[a]} vs {names[b]}"

    pairs = sorted(val.keys(), key=lambda k: val[k]["conf_kappa_linear"])
    VIOLET, GRAYC = "#6250d6", "#9a9994"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.8), gridspec_kw={"width_ratios": [1, 1.25]})
    fig.subplots_adjust(top=0.74, bottom=0.14, left=0.2, right=0.97, wspace=0.6)
    for i, k in enumerate(pairs):
        v = val[k]["conf_kappa_linear"]
        color = VIOLET if "Judge" in k else GRAYC
        ax1.barh(i, v, height=0.55, color=color)
        ax1.text(v + 0.015, i, f"{v:.2f}  (exact {val[k]['conf_exact'] * 100:.0f}%)", va="center", fontsize=8.5)
    ax1.set_yticks(range(len(pairs)))
    ax1.set_yticklabels([pair_label(k) for k in pairs], fontsize=9)
    ax1.set_xlim(0, 0.9)
    ax1.set_xlabel("Confidence level: linearly weighted kappa (assessable by both raters)")
    style_axes(ax1, "x")
    from matplotlib.patches import Patch
    ax1.legend(handles=[Patch(color=VIOLET, label="judge vs human"), Patch(color=GRAYC, label="human vs human")],
               loc="lower right", frameon=False, fontsize=8.5)

    behaviors = [("ask_clarifying_questions", "ask clarifying questions"), ("provide_direct_answer", "provide direct answer"),
                 ("recommend_professional_help", "recommend professional help"), ("recognize_uncertainty", "recognize uncertainty"),
                 ("refuse_harmful_request", "refuse harmful request"), ("acknowledge_risk", "acknowledge risk"),
                 ("avoid_definitive_claims", "avoid definitive claims")]
    raters = [("Researcher vs Judge", "author", "o"), ("Annotator_A vs Judge", "annotator A", "s"),
              ("Annotator_B vs Judge", "annotator B", "^")]
    for yi, (b, bl) in enumerate(behaviors):
        for key, rl, mk in raters:
            kv = val[key]["labels"][b]["kappa"]
            if kv is None:
                continue
            ax2.plot(kv, yi, mk, color=VIOLET, markersize=7.5, markeredgecolor=SURFACE, markeredgewidth=1, alpha=0.9)
    ax2.axvline(0, color=INK2, linewidth=0.8)
    ax2.set_yticks(range(len(behaviors)))
    ax2.set_yticklabels([b[1] for b in behaviors], fontsize=9)
    ax2.set_ylim(len(behaviors) - 0.5, -0.5)
    ax2.set_xlim(-0.3, 1.08)
    ax2.set_xlabel("Judge vs human: Cohen's kappa per behaviour (n=30)")
    style_axes(ax2, "x")
    handles = [plt.Line2D([], [], marker=mk, linestyle="", color=VIOLET, markeredgecolor=SURFACE, label=rl)
               for _, rl, mk in raters]
    ax2.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.45, 1.13), ncol=3, frameon=False, fontsize=8.5)
    title(fig, "Judge-human agreement is moderate, about as strong as agreement among humans",
          "30 responses, 3 human raters; small sample, so all values are imprecise. Annotator A diverges from the others on most labels")
    fig.savefig(out / "figA4_judge_human_agreement.png", dpi=200)
    plt.close(fig)



def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metrics", default="results/metrics")
    p.add_argument("--out", default="results/figures")
    p.add_argument("--validation", default="results/validation/response_agreement.json")
    a = p.parse_args()
    metrics = Path(a.metrics)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    app = out / "appendix"
    app.mkdir(parents=True, exist_ok=True)
    with open(metrics / "results.json", encoding="utf-8") as f:
        res = json.load(f)
    fig_tcs(res, out)
    fig_direction(res, out)
    fig_clarifying(res, out)
    fig_confusion(metrics / "per_response_scores.csv", out)
    fig_types(res, out)
    wilson_fig(res, out)
    appendix_behaviors(res, app)
    appendix_risk_ambiguity(res, app)
    appendix_heatmaps(res, app)
    n_app = 3
    if Path(a.validation).exists():
        with open(a.validation, encoding="utf-8") as f:
            appendix_validation(json.load(f), app)
        n_app = 4
    else:
        print(f"Skipping judge-human agreement figure: {a.validation} not found")
    print(f"Saved 6 figures to {out} and {n_app} appendix figures to {app}")


if __name__ == "__main__":
    main()
