import unittest
from module_x import normalize_name, calculate_discount, classify_priority, summarize_order, is_valid_project_code

class ModuleXTests(unittest.TestCase):
    def test_normalize_name(self):
        self.assertEqual(normalize_name("  ada   lovelace "),"Ada Lovelace")
        with self.assertRaises(ValueError): normalize_name(" ")
        with self.assertRaises(TypeError): normalize_name(4)
    def test_discount(self):
        for tier, expected in [("standard",100),("silver",95),("gold",90),("platinum",85)]:
            self.assertEqual(calculate_discount(100,tier),expected)
        with self.assertRaises(ValueError): calculate_discount(-1,"gold")
        with self.assertRaises(ValueError): calculate_discount(1,"unknown")
    def test_priority(self):
        for score,label in [(0,"low"),(39,"low"),(40,"medium"),(69,"medium"),(70,"high"),(89,"high"),(90,"urgent"),(100,"urgent")]:
            self.assertEqual(classify_priority(score),label)
        with self.assertRaises(ValueError): classify_priority(101)
        with self.assertRaises(TypeError): classify_priority("70")
    def test_order(self):
        self.assertEqual(summarize_order([]),{"item_count":0,"subtotal":0.0})
        self.assertEqual(summarize_order([{"quantity":2,"unit_price":3.5}]),{"item_count":2,"subtotal":7.0})
        with self.assertRaises(ValueError): summarize_order([{"quantity":-1}])
    def test_project_code(self):
        self.assertTrue(is_valid_project_code("AA-1234"))
        for bad in ("aA-1234","AA-123","AA1234",None):
            self.assertFalse(is_valid_project_code(bad))
if __name__=="__main__":
    unittest.main(verbosity=2)
