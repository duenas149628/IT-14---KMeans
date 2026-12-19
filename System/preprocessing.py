"""Phase 3. Run this file to inspect the prepared OULAD dataset."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from dataset import FEATURES, load_dataset


class LearnerPCA:
    def fit(self, data):
        """Fit once on validated training records. Keep both views for K-Means."""
        self.scaler = StandardScaler()
        self.standardized = self.scaler.fit_transform(data[FEATURES])
        self.pca = PCA(svd_solver="full").fit(self.standardized)
        ratios = self.pca.explained_variance_ratio_
        cumulative = ratios.cumsum()
        self.retained = int(np.searchsorted(cumulative, 0.90)) + 1
        names = [f"PC{i+1}" for i in range(len(ratios))]
        self.variance = pd.DataFrame(
            {"share": ratios, "cumulative": cumulative}, index=names
        )
        # Pearson correlations between each feature and each component.
        weights = self.pca.components_.T * self.pca.singular_values_
        norms = np.linalg.norm(self.standardized, axis=0)
        self.loadings = pd.DataFrame(
            weights / np.where(norms > 0, norms, np.nan)[:, None],
            index=FEATURES, columns=names
        )
        self.scores = self.pca.transform(self.standardized)[:, :self.retained]
        return self

    def transform(self, records):
        """Apply the training scale and axes to validated questionnaire records."""
        scaled = self.scaler.transform(records[FEATURES])
        return self.pca.transform(scaled)[:, :self.retained]


if __name__ == "__main__":
    path = Path(__file__).resolve().parent.parent / "Dataset" / "IT14_OULAD.csv"
    data = load_dataset(path)
    model = LearnerPCA().fit(data)
    print(f"{len(data):,} enrollments | {len(FEATURES)} features")
    print("Sample record before and after scaling (0 = average)")
    print(pd.DataFrame({"original": data.iloc[0], "scaled": model.standardized[0]}).round(3))
    print("Variation explained (%)")
    print((100 * model.variance).round(2))
    print(f"Keep {model.retained} components to reach at least 90%")
    print("Feature correlations with the first component")
    print(model.loadings.PC1.sort_values(key=abs, ascending=False).round(3))
