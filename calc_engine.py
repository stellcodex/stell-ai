"""Stateless SI conversions. Quantities are {"value": number, "unit": symbol}.
Return JSON-compatible mappings. No default pressures, factors or material data.
"""
import json
import math
from fractions import Fraction as F

LENGTH = {"mm":1, "cm":10, "m":1000, "um":F(1,1000), "µm":F(1,1000)}
AREA = {"mm2":1, "cm2":100, "m2":1000000}
VOLUME = {"mm3":1, "cm3":1000, "m3":1000000000}
PRESSURE = {"MPa":1, "N/mm2":1, "bar":F(1,10), "Pa":F(1,1000000), "kPa":F(1,1000)}


def quantity(q, units, *, signed=False):
    if not isinstance(q,dict) or set(q) != {"value","unit"}:
        raise ValueError("Expected value and unit")
    v,u = q["value"],q["unit"]
    if not isinstance(u,str) or type(v) not in (int,float) or (type(v) is float and not math.isfinite(v)):
        raise ValueError("Invalid number or unit")
    u = u.replace("²","2").replace("³","3")
    if u not in units or (not signed and v <= 0):
        raise ValueError(f"Invalid magnitude or unit, expected {list(units)}")
    return F(str(v))*units[u]


def output(**values):
    result = {}
    for k,v in values.items():
        if isinstance(v,F):
            try:
                f = float(v)
            except OverflowError as exc:
                raise ValueError("Result overflow") from exc
            if not math.isfinite(f) or (v and not f):
                raise ValueError("Result outside JSON float range")
            v = f
        result[k] = v
    return result


def force(newtons):
    return output(force_N=newtons,force_kN=newtons/1000,force_tf=newtons/F("9806.65"))


def clamp_force(projected_area,cavity_pressure,safety_factor):
    """Total projected area normal to opening, including runners. Use cavity pressure."""
    factor = quantity(safety_factor,{"1":1})
    if factor < 1:
        raise ValueError("Safety factor must be at least one")
    return force(quantity(projected_area,AREA)*quantity(cavity_pressure,PRESSURE)*factor)


def die_cast_clamp(alloy,projected_area,metal_pressure,safety_factor):
    """Include runners and overflows. Supply peak metal pressure, not hydraulic pressure."""
    if alloy not in ("Al","Zn","Mg"):
        raise ValueError("Expected Al, Zn or Mg")
    return dict(alloy=alloy,**clamp_force(projected_area,metal_pressure,safety_factor))


def cutting_force(cut_length,thickness,shear_strength):
    """Simultaneous cut perimeter, stock thickness and verified shear strength."""
    return force(quantity(cut_length,LENGTH)*quantity(thickness,LENGTH)*quantity(shear_strength,PRESSURE))


def chvorinov(volume,cooling_area,mold_constant):
    """Exponent two. B must be calibrated for this metal and mold."""
    b = quantity(mold_constant,{"s/mm2":1,"s/cm2":F(1,100),"min/cm2":F(60,100),"s/m2":F(1,1000000)})
    modulus = quantity(volume,VOLUME)/quantity(cooling_area,AREA)
    return output(modulus_mm=modulus,time_s=b*modulus**2)


def tolerance(nominal,lower_deviation,upper_deviation,measured):
    """Signed dimensional deviations with inclusive limits. No uncertainty guard band."""
    n = quantity(nominal,LENGTH)
    lo = n+quantity(lower_deviation,LENGTH,signed=True)
    hi = n+quantity(upper_deviation,LENGTH,signed=True)
    actual = quantity(measured,LENGTH)
    if lo < 0 or lo > hi:
        raise ValueError("Invalid tolerance interval")
    return output(lower_mm=lo,upper_mm=hi,deviation_mm=actual-n,within_limits=lo<=actual<=hi)


def shrinkage(part_length,shrink_rate):
    """Linear mold-based shrinkage s = (cavity - part) / cavity."""
    s = quantity(shrink_rate,{"%":F(1,100),"1":1},signed=True)
    if not 0 <= s < 1:
        raise ValueError("Shrinkage must be in [0,1)")
    part = quantity(part_length,LENGTH)
    return output(cavity_mm=part/(1-s),allowance_mm=part*s/(1-s))


def thermal_growth(length,coefficient,delta_temperature):
    alpha = quantity(coefficient,{"1/K":1},signed=True)
    dt = quantity(delta_temperature,{"K":1,"delta_degC":1},signed=True)
    return output(change_mm=quantity(length,LENGTH)*alpha*dt)


def heat_balance(mass,specific_heat,delta_temperature):
    """Sensible heat only, with constant heat capacity."""
    return output(energy_J=quantity(mass,{"kg":1,"g":F(1,1000)})*
                  quantity(specific_heat,{"J/(kg*K)":1,"kJ/(kg*K)":1000})*
                  quantity(delta_temperature,{"K":1,"delta_degC":1},signed=True))


OPERATIONS = {f.__name__:f for f in (clamp_force,die_cast_clamp,cutting_force,chvorinov,
                                      tolerance,shrinkage,thermal_growth,heat_balance)}


def calculate(call,request):
    """Resolve a structured tool request against server-supplied, verified inputs."""
    if not isinstance(call,dict) or set(call)!={"name","arguments"} or call["name"]!="python.calculate":
        raise ValueError("Invalid tool")
    args=call["arguments"]
    if (not isinstance(args,dict) or set(args)!={"operation","input_ref"} or args["input_ref"]!="request"
            or not isinstance(args["operation"],str) or args["operation"] not in OPERATIONS
            or not isinstance(request,dict)):
        raise ValueError("Invalid request")
    op=args["operation"]
    try:
        result=OPERATIONS[op](**request)
    except TypeError as exc:
        raise ValueError("Missing or unexpected arguments") from exc
    return json.dumps({"operation":op,"result":result},allow_nan=False,sort_keys=True)
