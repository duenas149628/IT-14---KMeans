"""Phase 4: fit candidate models. Group numbers are local to each run."""
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from threadpoolctl import threadpool_limits

from dataset import FEATURES, load_dataset
from preprocessing import LearnerPCA


class LearnerClusters:
    def __init__(self, data):
        self.preprocessing = LearnerPCA().fit(data)
        self.models = {}
        self.profiles = {}
        with threadpool_limits(limits=1):
            for view, points in (("PCA", self.preprocessing.scores),
                                 ("Standardized", self.preprocessing.standardized)):
                for k in range(2, 9):
                    model = KMeans(n_clusters=k, init="k-means++", n_init=10,
                                   random_state=42, max_iter=300).fit(points)
                    if np.unique(model.labels_).size != k:
                        raise ValueError(f"{view} cannot form {k} groups. Check for repeated records.")
                    groups = data[FEATURES].groupby(model.labels_ + 1)
                    profile = groups.mean()
                    profile.insert(0, "enrollments", groups.size())
                    profile.index.name = "group"
                    self.models[view, k] = model
                    self.profiles[view, k] = profile

    def assign(self, records, view, k):
        """Return one-based group numbers for validated records without retraining."""
        model = self.models[view, k]
        if view == "PCA":
            points = self.preprocessing.transform(records)
        else:
            points = self.preprocessing.scaler.transform(records[FEATURES])
        return model.predict(points) + 1


if __name__ == "__main__":
    path = Path(__file__).resolve().parent.parent / "Dataset" / "IT14_OULAD.csv"
    data = load_dataset(path)
    run = LearnerClusters(data)
    for key, model in run.models.items():
        profile = run.profiles[key]
        assert profile.enrollments.sum() == len(data)
        np.testing.assert_array_equal(run.assign(data, *key), model.labels_ + 1)
        print(*key, "inertia", round(model.inertia_, 2), "sizes", profile.enrollments.tolist())
    print("Example only: PCA with three groups")
    print(run.profiles["PCA", 3].round(2).to_string())
    print("First record:", run.assign(data.iloc[:1], "PCA", 3))
