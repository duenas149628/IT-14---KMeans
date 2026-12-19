"""Evaluate fitted runs on all records, bounding distance matrix memory."""
from pathlib import Path
import pandas as pd
from sklearn import config_context
from sklearn.metrics import silhouette_samples
from threadpoolctl import threadpool_limits
from clustering import LearnerClusters, load_dataset


def evaluate(run, progress=None):
    rows = []
    # Same six standardized features for both sets of cluster assignments.
    x = run.preprocessing.standardized
    with threadpool_limits(limits=1), config_context(working_memory=96):
        for (view, k), model in run.models.items():
            if progress:
                progress(3 + len(rows), f"Checking grouping {len(rows)+1} of 14 · {view}, K = {k}")
            scores = silhouette_samples(x, model.labels_)
            sizes = run.profiles[view, k].enrollments
            rows.append(dict(view=view, k=k, inertia=model.inertia_,
                             silhouette=scores.mean(), negative_pct=100*(scores < 0).mean(),
                             smallest=sizes.min(), largest=sizes.max()))
    result = pd.DataFrame(rows).sort_values(["view", "k"])
    result["drop_pct"] = -100 * result.groupby("view").inertia.pct_change()
    return result


def plot(results, path):
    from matplotlib.figure import Figure
    fig = Figure(figsize=(11, 4.5), layout="constrained")
    axes = fig.subplots(1, 2)
    for ax, metric, title, unit in zip(axes, ["inertia", "silhouette"],
            ["Elbow | Look for smaller gains", "Silhouette | Higher is better"],
            ["Within-group squared distance (fit space)", "Mean score on six standardized features"]):
        for (view, group), color, style in zip(results.groupby("view"),
                ["#126c79", "#b64f25"], ["o-", "s--"]):
            ax.plot(group.k, group[metric], style, color=color, label=view, linewidth=2)
        ax.set(title=title, xlabel="Number of groups (K)", ylabel=unit)
        ax.grid(axis="y", alpha=.22)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False)
    fig.suptitle("OULAD   /   K-Means evaluation", fontsize=16)
    fig.savefig(path, dpi=150)


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    run = LearnerClusters(load_dataset(folder.parent / "Dataset" / "IT14_OULAD.csv"))
    results = evaluate(run)
    print(results.round(5).to_string(index=False), flush=True)
    results.to_csv(folder / "evaluation.csv", index=False)
    for k in (2, 3, 4, 5):
        print(k, run.profiles["PCA", k].round(1).to_string())
    plot(results, folder / "evaluation.png")
