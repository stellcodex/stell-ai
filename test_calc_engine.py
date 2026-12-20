import json
import unittest
import calc_engine as c


def q(v,u):
    return {"value":v,"unit":u}


class Calculations(unittest.TestCase):
    def test_clamp(self):
        r=c.clamp_force(q(45,"cm²"),q(350,"bar"),q(1.15,"1"))
        self.assertEqual(r["force_N"],181125)
        self.assertAlmostEqual(r["force_tf"],181125/9806.65)
        self.assertEqual(r,c.clamp_force(q(4500,"mm2"),q(35,"MPa"),q(1.15,"1")))

    def test_casting(self):
        for metal in ("Al","Zn","Mg"):
            self.assertEqual(c.die_cast_clamp(metal,q(0.01,"m²"),q(50,"N/mm²"),q(1.2,"1"))["force_kN"],600)
        with self.assertRaises(ValueError):
            c.die_cast_clamp("Fe",None,None,None)

    def test_cut(self):
        self.assertEqual(c.cutting_force(q(0.3,"m"),q(2,"mm"),q(250,"MPa"))["force_kN"],150)

    def test_chvorinov(self):
        r=c.chvorinov(q(100,"cm³"),q(50,"cm²"),q(2,"min/cm²"))
        self.assertEqual(r,{"time_s":480,"modulus_mm":20})
        self.assertEqual(r,c.chvorinov(q(100000,"mm3"),q(5000,"mm2"),q(1.2,"s/mm2")))

    def test_limits(self):
        for m,ok in [(9.98,True),(10.01,True),(10.011,False),(9.979,False)]:
            self.assertIs(c.tolerance(q(1,"cm"),q(-20,"µm"),q(10,"um"),q(m,"mm"))["within_limits"],ok)
        with self.assertRaises(ValueError):
            c.tolerance(q(10,"mm"),q(1,"mm"),q(0,"mm"),q(10,"mm"))

    def test_shrink(self):
        for rate in (q(2,"%"),q(.02,"1")):
            self.assertEqual(c.shrinkage(q(98,"mm"),rate),{"cavity_mm":100,"allowance_mm":2})
        self.assertEqual(c.shrinkage(q(1,"mm"),q(0,"%"))["allowance_mm"],0)
        for v in (-1,100,101):
            with self.assertRaises(ValueError):
                c.shrinkage(q(1,"mm"),q(v,"%"))

    def test_thermal(self):
        self.assertEqual(c.thermal_growth(q(1,"m"),q(.00001,"1/K"),q(-10,"K"))["change_mm"],-.1)
        self.assertEqual(c.heat_balance(q(500,"g"),q(2,"kJ/(kg*K)"),q(5,"K"))["energy_J"],5000)

    def test_invalid(self):
        for v in [True,None,"12",0,-1,float("nan"),float("inf")]:
            with self.assertRaises(ValueError):
                c.cutting_force(q(v,"mm"),q(1,"mm"),q(1,"MPa"))
        for p in [q(1,"mm"),q(1,"kg"),{},q(1,"mpa")]:
            with self.assertRaises(ValueError):
                c.clamp_force(q(1,"mm2"),p,q(1,"1"))
        with self.assertRaises(ValueError):
            c.clamp_force(q(1,"mm2"),q(1,"bar"),q(.9,"1"))
        with self.assertRaises(ValueError):
            c.chvorinov(q(1,"cm3"),q(1,"cm2"),q(1,"s/cm"))
        with self.assertRaises(ValueError):
            c.cutting_force(q(1e308,"m"),q(1,"mm"),q(1,"MPa"))

    def test_dispatch(self):
        call={"name":"python.calculate","arguments":{"operation":"shrinkage","input_ref":"request"}}
        args={"part_length":q(98,"mm"),"shrink_rate":q(2,"%")}
        self.assertEqual(json.loads(c.calculate(call,args))["result"]["cavity_mm"],100)
        for bad in [{},dict(args,extra=1)]:
            with self.assertRaises(ValueError):
                c.calculate(call,bad)
        for bad in [{"operation":"other"},{"input_ref":"external"},{"extra":1}]:
            with self.assertRaises(ValueError):
                c.calculate(dict(call,arguments=dict(call["arguments"],**bad)),args)
