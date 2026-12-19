from io import StringIO
import unittest
import pandas as pd
from dataset import FEATURES, load_dataset


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.rows = pd.DataFrame({name: range(1, 11) for name in FEATURES})

    def load(self):
        return load_dataset(StringIO(self.rows.to_csv(index=False)))

    def test_exclude_outcomes(self):
        self.rows["final_result"] = "Pass"
        self.assertEqual(list(self.load()), FEATURES)

    def test_missing_column(self):
        del self.rows["resource_clicks"]
        with self.assertRaisesRegex(ValueError, "Add.*resource_clicks"):
            self.load()

    def test_invalid_score(self):
        self.rows.loc[0, "average_assessment_score"] = 101
        with self.assertRaisesRegex(ValueError, "0 to 100.*row 2"):
            self.load()

    def test_impossible_activity(self):
        self.rows.loc[2,"active_learning_days"]=5
        with self.assertRaisesRegex(ValueError,"CSV row 4"):
            self.load()

    def test_zero_activity_with_clicks(self):
        self.rows.loc[0,"active_learning_days"]=0
        with self.assertRaisesRegex(ValueError,"Zero active days"):
            self.load()

    def test_incomplete_upload(self):
        with self.assertRaisesRegex(ValueError,"9 enrollments"):
            load_dataset(StringIO(self.rows.iloc[:8].to_csv(index=False)))

