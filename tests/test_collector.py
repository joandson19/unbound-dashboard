import unittest
from collector import parse,rates
class Tests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse("time.up=10\ntotal.num.queries=20\ntotal.num.cachehits=10\n")["total.num.queries"],20)
    def test_missing(self):
        with self.assertRaises(ValueError): parse("time.up=1")
    def test_rates(self):
        a={"time.up":10,"total.num.queries":20,"total.num.cachehits":10}
        b={"time.up":20,"total.num.queries":120,"total.num.cachehits":90}
        self.assertEqual(rates(a,b,10)["hit_ratio"],80)
        self.assertEqual(rates(b,a,10),{})
    def test_gap(self):
        self.assertEqual(rates({"time.up":1},{"time.up":99},98),{})
    def test_reset_without_restart(self):
        a={"time.up":10,"total.num.queries":100,"total.num.cachehits":50}
        b={"time.up":20,"total.num.queries":1,"total.num.cachehits":0}
        self.assertEqual(rates(a,b,10),{})
    def test_extended_rate(self):
        a={"time.up":10,"total.num.queries":100,"num.query.type.A":50}
        b={"time.up":20,"total.num.queries":200,"num.query.type.A":90}
        self.assertEqual(rates(a,b,10)["num.query.type.A"],4)
    def test_primary_rates_with_extended_keys(self):
        a={"time.up":10,"total.num.queries":100,"total.num.cachehits":50,"num.answer.rcode.SERVFAIL":2,"num.query.type.A":60}
        b={"time.up":20,"total.num.queries":200,"total.num.cachehits":130,"num.answer.rcode.SERVFAIL":3,"num.query.type.A":120}
        r=rates(a,b,10)
        self.assertEqual(r["total.num.queries"],10)
        self.assertEqual(r["hit_ratio"],80)
        self.assertEqual(r["servfail_pct"],1)
        self.assertEqual(r["num.query.type.A"],6)
if __name__=="__main__": unittest.main()
