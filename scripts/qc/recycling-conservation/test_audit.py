import unittest

from audit import expected


class ProductExpectations(unittest.TestCase):
    def test_native_item_fraction(self):
        # Some authored 2.1 records supply the same fraction in both fields.
        self.assertEqual(expected(dict(type='item', amount=0.25, extra_count_fraction=0.25)),0.25)
        self.assertEqual(expected(dict(type='item', amount=6, extra_count_fraction=0.25)),6.25)

    def test_probability_gates_and_catalyst(self):
        product = dict(type='item', amount_min=0, amount_max=2, ignored_by_stats=1,
                       shared_probability={'min':0.25, 'max':0.75}, independent_probability=0.2)
        self.assertAlmostEqual(expected(product),0.1)
        self.assertAlmostEqual(expected(product, True),0.1/3)
        product['ignored_by_productivity'] = 0
        self.assertAlmostEqual(expected(product, True),0.1)

    def test_fixed_amount_overrides_unused_range(self):
        self.assertEqual(expected(dict(type='item', amount=1, amount_min=0, independent_probability=0.06)),0.06)

    def test_fluid_amount_and_return(self):
        self.assertEqual(expected(dict(type='fluid',amount=62.5)),62.5)
        self.assertEqual(expected(dict(type='fluid',amount=62.5,ignored_by_productivity=62.5),True),0)


if __name__ == '__main__':
    unittest.main()
