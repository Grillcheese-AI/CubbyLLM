"""validation/builders/law_facts_0145.py -- order 0145: the reality world's facts for MoWM's law checks.

    python validation/builders/law_facts_0145.py <out.json> [--wood <wood_strengths.json>]

Every value comes from a source the order or Nick named, with its page; none is written by a model:

- **Constants:** standard gravity g0 = 9.80665 m/s2 and sea level P0 = 101 325 Pa, T0 = 288.15 K, R* = 8 314.32
  J/(kmol K) (U.S. Standard Atmosphere 1976, NASA-TM-X-74335, Table 2, p. 2); the speed of light, exact (CODATA
  2022, NIST, "speed of light in vacuum").
- **Air's molar mass:** the sum over Table 3's gases of molecular weight x fractional volume (the same Standard,
  Table 3, p. 3: sea-level dry air).
- **Gas densities at sea level:** MoWM's "Ideal Gas Law" (PV = nRT), read as rho = P0 M / (R* T0), with M from
  Table 3 for air, and from the standard atomic weights for helium and hydrogen (CIAAW 2024; NIST's Atomic Weights
  and Isotopic Compositions the same). Hydrogen's weight is an interval: its upper end is used, the heavier gas
  lifting less, so a lift is never overstated. Hot air has no fact (its temperature is the request's).
- **Wood** (with ``--wood``): the builder ``wood_strengths_0145.py``'s rows, as they are; and the plain word's fact,
  ``bending:wood``, the lowest modulus of rupture over every species and condition (green is the lower where both
  are given), naming the species. MOR is a breaking stress: a wood "holds" means it would not break, not that it
  would not bend for good (Cowork, 2026-12-23, 12:46).
- **Metals** (with ``--metals``, ``metal_strengths_0145.py``'s output): the plain words' facts, ``strength:steel``,
  ``strength:aluminium`` and ``strength:titanium``, each the family's lowest tensile yield (Fty) over every table
  read, every basis (A, B, S) and thickness, naming the grade. Yield, the conservative one: no build that would
  bend for good is said to hold. 356.0's averages are out of every floor (Cowork, 12:46). No pure copper or iron is
  in MIL-HDBK-5J, and a copper alloy never stands for copper: those words keep "can't check".

The out file goes beside the worlds store; ``cubby_serve.laws_bridge`` hands it to the checks (``$CUBBY_LAW_FACTS``).

Wired: STANDALONE (a data builder; order 0145's facts).
"""
from __future__ import annotations

import json
import sys

__wiring__ = "STANDALONE"

USSA = "U.S. Standard Atmosphere 1976 (NASA-TM-X-74335)"
G0, P0, T0, R = 9.80665, 101_325.0, 288.15, 8_314.32
AIR = {"N2": (28.0134, 0.78084), "O2": (31.9988, 0.209476), "Ar": (39.948, 0.00934), "CO2": (44.00995, 0.000314),
       "Ne": (20.183, 0.00001818), "He": (4.0026, 0.00000524), "Kr": (83.80, 0.00000114),
       "Xe": (131.30, 0.000000087), "CH4": (16.04303, 0.000002), "H2": (2.01594, 0.0000005)}
HE, H_HIGH = 4.002602, 1.00811
AW = "standard atomic weight, CIAAW 2024 (NIST Atomic Weights and Isotopic Compositions, the same)"


def rho(m_kg_kmol: float) -> float:
    """MoWM's Ideal Gas Law, PV = nRT, as a density: rho = P0 M / (R* T0)."""
    return P0 * m_kg_kmol / (R * T0)


def facts() -> dict:
    m_air = sum(m * f for m, f in AIR.values())
    law = "MoWM 'Ideal Gas Law' (PV = nRT) at P0, T0"
    return {
        "g:Earth": [G0, f"{USSA}, Table 2, p. 2 (g0)"],
        "c": [299_792_458.0, "CODATA 2022 (NIST), speed of light in vacuum, exact"],
        "molar_mass:air": [m_air, f"{USSA}, Table 3, p. 3 (sum of M_i F_i), kg/kmol"],
        "density:air": [rho(m_air), f"{law}; M from {USSA}, Table 3, p. 3; P0, T0, R* from Table 2, p. 2"],
        "density:helium": [rho(HE), f"{law}; He {HE} ({AW}); P0, T0, R* from {USSA}, Table 2, p. 2"],
        "density:hydrogen": [rho(2 * H_HIGH), f"{law}; H2 2 x {H_HIGH}, the upper end of H's {AW}; "
                                                f"P0, T0, R* from {USSA}, Table 2, p. 2"],
        # 0145 step 2: a heated amount of water given by volume; the table's value at 20 °C, read off the page
        "density:water": [998.2, "OpenStax, University Physics Volume 1 (2016), Table 14.2 Densities of Water, "
                                 "p. 658: water (20 °C), 9.982 x 10^2 kg/m^3"],
        # 0145 step 2: water heated when the request gives no specific heat; read off the page
        "specific heat:water": [4186.0, "OpenStax, University Physics Volume 2 (2016), Table 1.3 Specific Heats of "
                                        "Various Substances, p. 19: water (15.0 °C), 4186 J/(kg·°C)"],
    }


PLAIN = ("steel", "aluminium", "titanium")


def wood_word(wood: dict) -> dict:
    """``bending:wood``: the lowest species value, its species and condition named."""
    rows = [(v[0], k, v[1]) for k, v in wood.items() if k.startswith("bending:wood:")]
    if not rows:
        return {}
    val, key, src = min(rows)
    species, cond = key.split(":")[2], key.split(":")[3]
    grade = f"{species.replace('_', ' ')}, {'green' if cond == 'green' else '12% moisture'}"
    return {"bending:wood": [val, src + ", the lowest of its species", {
        "grade": grade, "basis": "modulus of rupture (a breaking stress: 'holds' means it would not break)"}]}


def metal_words(metals: dict) -> dict:
    """``strength:<word>``: the family's lowest Fty over every table read (``metal_strengths_0145``'s floors)."""
    out = {}
    for word in PLAIN:
        w = metals["floors"].get(word, {}).get("Fty")
        if w and not w["unread_below"]:
            out[f"strength:{word}"] = [w["ksi"] * 6_894_757.293168, f"MIL-HDBK-5J (2003), Table {w['table']}, p. "
                                       f"{w['page']}: the lowest Fty of the {word} tables read, {w['ksi']:g} ksi",
                                       {"grade": w["name"], "basis": "tensile yield (Fty)"}]
    return out


def main() -> None:
    out = facts()
    if "--wood" in sys.argv:
        wood = json.load(open(sys.argv[sys.argv.index("--wood") + 1], encoding="utf-8"))["facts"]
        out.update(wood)
        out.update(wood_word(wood))
    if "--metals" in sys.argv:
        out.update(metal_words(json.load(open(sys.argv[sys.argv.index("--metals") + 1], encoding="utf-8"))))
    json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), indent=1)
    print(json.dumps({k: round(v[0], 5) for k, v in out.items() if not k.startswith("bending:wood")}, indent=1))
    print(len(out), "facts")


if __name__ == "__main__":
    main()
