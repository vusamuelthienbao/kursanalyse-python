"""Abnahmetests für Projekt 2. Aufruf aus dem Projektordner:  python check.py

Zeigt je Ticket, welche Prüfungen grün sind. Nicht implementierte Funktionen
erscheinen als "offen". Diese Datei bitte nicht ändern.
"""
import math
import os
import sys
import traceback

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("MODUL_PFAD", os.path.join(HIER, "src")))
import kurse as k  # noqa: E402

CSV = os.path.join(HIER, "data", "schlusskurse.csv")
ergebnis = {}


def pruefe(ticket, name, fn):
    try:
        fn()
        status, info = "✓", ""
    except NotImplementedError:
        status, info = "·", "noch offen"
    except AssertionError as e:
        status, info = "✗", str(e) or "Assertion fehlgeschlagen"
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)[-1]
        status, info = "✗", f"{type(e).__name__}: {e}  (Zeile {tb.lineno} in {os.path.basename(tb.filename)})"
    ergebnis.setdefault(ticket, []).append((status, name, info))


def eq(got, exp, was=""):
    assert got == exp, f"{was} erwartet {exp!r}, bekommen {got!r}"


def nah(got, exp, was="", tol=1e-9):
    if isinstance(exp, (list, tuple)):
        assert isinstance(got, (list, tuple)) and len(got) == len(exp), f"{was} erwartet Länge {len(exp)}, bekommen {got!r:.80}"
        for i, (g, e) in enumerate(zip(got, exp)):
            nah(g, e, f"{was}[{i}]", tol)
        return
    if exp is None:
        assert got is None, f"{was} erwartet None, bekommen {got!r}"
        return
    assert isinstance(got, (int, float)) and math.isclose(got, exp, rel_tol=tol, abs_tol=tol), f"{was} erwartet ≈{exp!r}, bekommen {got!r}"


def _k():
    return k.lade_kurse(CSV)


def _p(t):
    return [x[1] for x in _k()[t]]


# Ticket 1
pruefe(1, "Ticker und Anzahl Tage", lambda: eq({t: len(r) for t, r in _k().items()}, {"ALPX": 128, "BRVO": 125, "CRNA": 128, "DLTA": 128, "EPSN": 128}, "Tage je Ticker:"))
pruefe(1, "Sortiert und als float", lambda: eq(_k()["ALPX"][:2], [("2026-01-02", 84.0), ("2026-01-05", 83.79)], "ALPX Anfang:"))


def t1_sortiert():
    for t, r in _k().items():
        assert all(r[i][0] < r[i + 1][0] for i in range(len(r) - 1)), f"{t} ist nicht aufsteigend sortiert"
    eq(_k()["BRVO"][38:41], [("2026-02-25", 34.57), ("2026-02-26", 35.72), ("2026-03-03", 33.88)], "BRVO an der Datenlücke:")


pruefe(1, "Alle Reihen sortiert, Lücken bleiben Lücken", t1_sortiert)

# Ticket 2
pruefe(2, "renditen: kleines Beispiel", lambda: nah(k.renditen([100, 110, 99]), [0.1, -0.1], "renditen:"))
pruefe(2, "renditen: Länge", lambda: eq(len(k.renditen(_p("ALPX"))), 127, "Länge ALPX:"))


def t2_kennz():
    z = k.kennzahlen(k.renditen(_p("ALPX")))
    eq(sorted(z), ["mittel", "sharpe", "vola"], "Schlüssel:")
    nah(z["mittel"], 0.0004397883395259848, "mittel:")
    nah(z["vola"], 0.011386207360327192, "vola (Stichprobe):")
    nah(z["sharpe"], 0.6131474014495855, "sharpe:")


pruefe(2, "kennzahlen ALPX", t2_kennz)

# Ticket 3
pruefe(3, "max_drawdown: Beispiel aus Docstring", lambda: nah(k.max_drawdown([100, 120, 90, 130]), -0.25, "MDD:"))
pruefe(3, "max_drawdown: nur steigend", lambda: nah(k.max_drawdown([1, 2, 3]), 0.0, "MDD:"))
pruefe(3, "max_drawdown: Tiefpunkt vor neuem Hoch", lambda: nah(k.max_drawdown([100, 50, 200, 150]), -0.5, "MDD:"))
pruefe(3, "max_drawdown DLTA", lambda: nah(k.max_drawdown(_p("DLTA")), -0.3120890916409499, "MDD DLTA:"))

# Ticket 4
pruefe(4, "gleitender_durchschnitt: Beispiel", lambda: nah(k.gleitender_durchschnitt([1, 2, 3, 4], 2), [None, 1.5, 2.5, 3.5], "MA:"))
pruefe(4, "gleitender_durchschnitt: n größer als Daten", lambda: nah(k.gleitender_durchschnitt([1, 2], 3), [None, None], "MA:"))
pruefe(4, "gleitender_durchschnitt ALPX, n=5", lambda: nah(k.gleitender_durchschnitt(_p("ALPX"), 5)[:6], [None, None, None, None, 84.038, 83.838], "MA ALPX:", 1e-6))

# Ticket 5
SIG_ALPX = [("2026-01-30", "verkauf"), ("2026-02-13", "kauf"), ("2026-03-03", "verkauf"), ("2026-03-04", "kauf"), ("2026-03-05", "verkauf"),
            ("2026-03-25", "kauf"), ("2026-04-06", "verkauf"), ("2026-04-30", "kauf"), ("2026-05-20", "verkauf"), ("2026-05-22", "kauf")]
pruefe(5, "signale ALPX", lambda: eq(k.signale(_k()["ALPX"]), SIG_ALPX, "Signale:"))


def t5_bt_klein():
    reihe = [("d1", 100.0), ("d2", 110.0), ("d3", 121.0), ("d4", 108.9), ("d5", 119.79)]
    sig = [("d2", "kauf"), ("d4", "verkauf")]
    nah(k.backtest(reihe, sig), [1.0, 1.0, 1.1, 0.99, 0.99], "Vermögen:")


pruefe(5, "backtest: kleines Beispiel (Position gilt ab Folgetag)", t5_bt_klein)
pruefe(5, "backtest: ohne Signale bleibt 1.0", lambda: nah(k.backtest([("a", 1.0), ("b", 2.0), ("c", 3.0)], []), [1.0, 1.0, 1.0], "Vermögen:"))
pruefe(5, "backtest ALPX Endwert", lambda: nah(k.backtest(_k()["ALPX"], SIG_ALPX)[-1], 0.9841258333175809, "Endvermögen:", 1e-9))


# Ticket 6
def t6():
    rk = k.ranking(_k())
    eq([z["ticker"] for z in rk], ["EPSN", "BRVO", "ALPX", "CRNA", "DLTA"], "Reihenfolge:")
    eq(sorted(rk[0]), ["halten", "max_dd", "sharpe", "strategie", "ticker"], "Schlüssel:")
    z = rk[-1]
    nah((z["sharpe"], z["max_dd"], z["strategie"], z["halten"]), (-0.5074498391473914, -0.3120890916409499, 0.2119584675975641, -0.08772241992882557), "DLTA:", 1e-6)


pruefe(6, "ranking", t6)

TITEL = {1: "Daten laden", 2: "Renditen und Kennzahlen", 3: "Max Drawdown", 4: "Gleitender Durchschnitt", 5: "Signale und Backtest", 6: "Ranking"}
gesamt = gruen = 0
for t in sorted(ergebnis):
    print(f"\nTicket {t}: {TITEL[t]}")
    for status, name, info in ergebnis[t]:
        gesamt += 1
        gruen += status == "✓"
        print(f"  {status} {name}" + (f"  → {info}" if info else ""))
print(f"\n{gruen} von {gesamt} Prüfungen grün.")
