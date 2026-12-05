import unittest
from emob_netz.placement import select_buses


class PlacementTests(unittest.TestCase):
    def test_growth_keeps_existing_sites_and_is_input_order_independent(self):
        small=select_buses([5,2,9,7],2,seed=42)
        large=select_buses([9,7,2,5],3,seed=42)
        self.assertEqual(small,large[:2])
        self.assertEqual(len(set(large)),3)

    def test_invalid_population_or_count_is_rejected(self):
        for buses,count in [([1,1],1),([1,2],3),([1,2],-1)]:
            with self.assertRaises(ValueError):select_buses(buses,count,seed=42)


if __name__=='__main__':unittest.main()
