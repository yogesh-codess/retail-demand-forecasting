import unittest
import pandas as pd
from data import simulate, validate
from model import evaluate, fold, features, next_forecast

class ForecastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = simulate(195)

    def test_demo_deterministic(self):
        pd.testing.assert_frame_equal(self.data, simulate(195))

    def test_invalid_gap(self):
        with self.assertRaises(ValueError):
            validate(self.data.iloc[1:])

    def test_lags(self):
        self.assertEqual(features(pd.Timestamp("2025-01-01"),0,list(range(28)),0)[6:10], [27,21,14,0])

    def test_future_actuals_do_not_leak(self):
        cutoff = self.data.date.max()-pd.Timedelta(days=27)
        modified = self.data.copy()
        modified.loc[modified.date>=cutoff,"units"] += 9999
        original = fold(self.data, cutoff)
        altered = fold(modified, cutoff)
        pd.testing.assert_series_equal(original.forecast, altered.forecast)
        pd.testing.assert_series_equal(original.seasonal_naive, altered.seasonal_naive)

    def test_evaluate(self):
        rows, metrics = evaluate(self.data)
        self.assertEqual(len(rows), 6*28)
        self.assertGreaterEqual(rows.lower.min(),0)
        self.assertTrue((rows.upper>=rows.forecast).all())
        self.assertIn("wape", metrics["model"])

    def test_future_no_overlap(self):
        pred = next_forecast(self.data, 10)
        self.assertEqual(len(pred),60)
        self.assertGreater(pred.date.min(),self.data.date.max())
