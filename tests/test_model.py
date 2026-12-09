import unittest
from datetime import date

from app.model import load_model, predict_day


class DemandModelTest(unittest.TestCase):
    def test_artifact_and_working_day(self):
        model = load_model()
        day = date(2012, 10, 5)
        normal = predict_day(model, day, False, 18, 1)
        holiday = predict_day(model, day, True, 18, 1)
        self.assertEqual(len(normal), 24)
        self.assertTrue(all(isinstance(n, int) and n >= 0 for n in normal + holiday))
        self.assertGreater(normal[8], holiday[8])
        self.assertNotEqual(normal, predict_day(model, day, False, 18, 3))
        self.assertNotEqual(normal, predict_day(model, day, False, -8, 1))

    def test_weekend_is_already_non_working(self):
        model = load_model()
        saturday = date(2012, 10, 6)
        self.assertEqual(predict_day(model, saturday, False, 20, 2),
                         predict_day(model, saturday, True, 20, 2))
