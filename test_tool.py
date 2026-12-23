import unittest
from decimal import Decimal
from tool import analyze


class Tests(unittest.TestCase):
    def p(self):
        return {"orders":[{"id":"o","quantity":10,"symbol":"X","side":"BUY","status":"PARTIAL"}],
                "fills":[{"id":"f","order_id":"o","quantity":4,"price":100,"symbol":"X","side":"BUY"}]}
    def test_partial(self): self.assertTrue(analyze(self.p())["clean"])
    def test_duplicate(self):
        p=self.p();p["fills"]*=2;r=analyze(p);self.assertEqual(r["orders"][0]["filled_quantity"],Decimal(4));self.assertFalse(r["clean"])
    def test_orphan(self):
        p=self.p();p["fills"][0]["order_id"]="other"
        self.assertEqual(analyze(p)["orphan_fills"],["f"])
    def test_overfill(self):
        p=self.p();p["fills"][0]["quantity"]=12
        self.assertIn("OVERFILL",analyze(p)["orders"][0]["issues"])
    def test_identity(self):
        p=self.p();p["fills"][0]["side"]="SELL"
        self.assertEqual(analyze(p)["rejected_fills"][0]["issue"],"IDENTITY_MISMATCH")
    def test_cancel_partial(self):
        p=self.p();p["orders"][0]["status"]="CANCELLED";self.assertTrue(analyze(p)["clean"])
    def test_vwap(self):
        p=self.p();p["fills"].append(dict(p["fills"][0],id="f2",quantity=4,price=102))
        self.assertEqual(analyze(p)["orders"][0]["vwap"],Decimal(101))
