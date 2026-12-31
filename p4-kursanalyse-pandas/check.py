"""Abnahmetests für Projekt 4 (pandas). Aufruf aus dem Projektordner:  python check.py

Zeigt je Ticket, welche Prüfungen grün sind. Nicht implementierte Funktionen
erscheinen als "offen". Die Sollwerte sind dieselben wie in Projekt 2.
Diese Datei bitte nicht ändern.
"""
import ast
import inspect
import math
import os
import sys
import textwrap
import traceback

import pandas as pd

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("MODUL_PFAD", os.path.join(HIER, "src")))
import kurse_pd as k  # noqa: E402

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


def ist_series(x, was):
    assert isinstance(x, pd.Series), f"{was} erwartet pd.Series, bekommen {type(x).__name__}"


def nah(got, exp, was="", tol=1e-9):
    """Vergleicht Zahlen, Listen oder Series. None im Soll heißt: NaN erwartet."""
    if isinstance(got, pd.Series):
        got = got.tolist()
    if isinstance(exp, (list, tuple)):
        assert isinstance(got, (list, tuple)) and len(got) == len(exp), f"{was} erwartet Länge {len(exp)}, bekommen {str(got)[:80]}"
        for i, (g, e) in enumerate(zip(got, exp)):
            nah(g, e, f"{was}[{i}]", tol)
        return
    if exp is None:
        assert got is None or (isinstance(got, float) and math.isnan(got)), f"{was} erwartet NaN, bekommen {got!r}"
        return
    assert isinstance(got, (int, float)) and not isinstance(got, bool), f"{was} erwartet eine Zahl, bekommen {type(got).__name__}"
    assert math.isclose(got, exp, rel_tol=tol, abs_tol=tol), f"{was} erwartet ≈{exp!r}, bekommen {got!r}"


def s(werte, start="2026-01-01"):
    """Kleine Test-Series mit Datumsindex."""
    return pd.Series([float(w) for w in werte], index=pd.date_range(start, periods=len(werte)))


def _k():
    return k.lade_kurse(CSV)


def _p(t):
    return k.reihe(_k(), t)


# Ticket 1
def t1_form():
    df = _k()
    assert isinstance(df, pd.DataFrame), f"erwartet DataFrame, bekommen {type(df).__name__}"
    eq(df.shape, (128, 5), "Form (Tage, Ticker):")
    eq(list(df.columns), ["ALPX", "BRVO", "CRNA", "DLTA", "EPSN"], "Spalten:")
    assert isinstance(df.index, pd.DatetimeIndex), f"Index soll DatetimeIndex sein, ist {type(df.index).__name__}"
    eq(df.index.name, "datum", "Name des Index:")


def t1_sortiert():
    df = _k()
    assert df.index.is_monotonic_increasing, "Index ist nicht aufsteigend sortiert"
    nah(df["ALPX"].iloc[:2], [84.0, 83.79], "ALPX Anfang:")
    eq(int(df["BRVO"].isna().sum()), 3, "fehlende Tage BRVO (NaN):")


def t1_reihe():
    p = _p("BRVO")
    ist_series(p, "reihe:")
    eq(len(p), 125, "Länge BRVO ohne Lücken:")
    eq([d.strftime("%Y-%m-%d") for d in p.index[38:41]], ["2026-02-25", "2026-02-26", "2026-03-03"], "BRVO an der Datenlücke:")


pruefe(1, "DataFrame im Breitformat mit DatetimeIndex", t1_form)
pruefe(1, "Sortiert, Lücken sind NaN", t1_sortiert)
pruefe(1, "reihe() entfernt Lücken", t1_reihe)


# Ticket 2
def t2_klein():
    r = k.renditen(s([100, 110, 99]))
    ist_series(r, "renditen:")
    nah(r, [0.1, -0.1], "renditen:")
    eq(str(r.index[0].date()), "2026-01-02", "erster Index der Renditen:")


def t2_luecke():
    r = k.renditen(_p("BRVO"))
    eq(len(r), 124, "Länge BRVO:")
    nah(r.iloc[38:40], [0.03326583743129885, -0.0515117581187009], "Renditen BRVO über die Lücke:")


def t2_kennz():
    z = k.kennzahlen(k.renditen(_p("ALPX")))
    eq(sorted(z), ["mittel", "sharpe", "vola"], "Schlüssel:")
    nah(z["mittel"], 0.0004397883395259848, "mittel:")
    nah(z["vola"], 0.011386207360327192, "vola (Stichprobe):")
    nah(z["sharpe"], 0.6131474014495855, "sharpe:")


pruefe(2, "renditen: kleines Beispiel, Index ab Tag 2", t2_klein)
pruefe(2, "renditen: über Datenlücken wie in Projekt 2", t2_luecke)
pruefe(2, "kennzahlen ALPX (als float)", t2_kennz)

# Ticket 3
pruefe(3, "drawdown_reihe: Beispiel", lambda: nah(k.drawdown_reihe(s([100, 120, 90, 130])), [0.0, 0.0, -0.25, 0.0], "Drawdown:"))
pruefe(3, "max_drawdown: Tiefpunkt vor neuem Hoch", lambda: nah(k.max_drawdown(s([100, 50, 200, 150])), -0.5, "MDD:"))
pruefe(3, "max_drawdown: nur steigend", lambda: nah(k.max_drawdown(s([1, 2, 3])), 0.0, "MDD:"))
pruefe(3, "max_drawdown DLTA", lambda: nah(k.max_drawdown(_p("DLTA")), -0.3120890916409499, "MDD DLTA:"))

# Ticket 4
pruefe(4, "gleitender_durchschnitt: Beispiel", lambda: nah(k.gleitender_durchschnitt(s([1, 2, 3, 4]), 2), [None, 1.5, 2.5, 3.5], "MA:"))
pruefe(4, "gleitender_durchschnitt: n größer als Daten", lambda: nah(k.gleitender_durchschnitt(s([1, 2]), 3), [None, None], "MA:"))
pruefe(4, "gleitender_durchschnitt ALPX, n=5", lambda: nah(k.gleitender_durchschnitt(_p("ALPX"), 5).iloc[:6], [None, None, None, None, 84.038, 83.838], "MA ALPX:", 1e-6))

# Ticket 5
SIG_ALPX = [("2026-01-30", "verkauf"), ("2026-02-13", "kauf"), ("2026-03-03", "verkauf"), ("2026-03-04", "kauf"), ("2026-03-05", "verkauf"),
            ("2026-03-25", "kauf"), ("2026-04-06", "verkauf"), ("2026-04-30", "kauf"), ("2026-05-20", "verkauf"), ("2026-05-22", "kauf")]


def t5_sig():
    sig = k.signale(_p("ALPX"))
    ist_series(sig, "signale:")
    eq([(d.strftime("%Y-%m-%d"), v) for d, v in zip(sig.index, sig)], SIG_ALPX, "Signale:")


def t5_klein():
    p = s([100.0, 110.0, 121.0, 108.9, 119.79])
    sig = pd.Series(["kauf", "verkauf"], index=[p.index[1], p.index[3]])
    v = k.backtest(p, sig)
    ist_series(v, "backtest:")
    nah(v, [1.0, 1.0, 1.1, 0.99, 0.99], "Vermögen:")


def t5_brvo():
    p = _p("BRVO")
    v = k.backtest(p, k.signale(p))
    eq(len(v), 125, "Länge Vermögensreihe BRVO:")
    nah(float(v.iloc[-1]), 0.8882190905006642, "Endvermögen BRVO:", 1e-9)


pruefe(5, "signale ALPX", t5_sig)
pruefe(5, "backtest: kleines Beispiel (Position gilt ab Folgetag)", t5_klein)
pruefe(5, "backtest: ohne Signale bleibt 1.0", lambda: nah(k.backtest(s([1, 2, 3]), pd.Series([], dtype="object")), [1.0, 1.0, 1.0], "Vermögen:"))
pruefe(5, "backtest ALPX Endwert", lambda: nah(float(k.backtest(_p("ALPX"), k.signale(_p("ALPX"))).iloc[-1]), 0.9841258333175809, "Endvermögen:", 1e-9))
pruefe(5, "backtest BRVO mit Datenlücken", t5_brvo)


# Ticket 6
def t6():
    rk = k.ranking(_k())
    assert isinstance(rk, pd.DataFrame), f"erwartet DataFrame, bekommen {type(rk).__name__}"
    eq(list(rk.index), ["EPSN", "BRVO", "ALPX", "CRNA", "DLTA"], "Reihenfolge:")
    eq(rk.index.name, "ticker", "Name des Index:")
    eq(sorted(rk.columns), ["halten", "max_dd", "sharpe", "strategie"], "Spalten:")
    z = rk.loc["DLTA"]
    nah([float(z["sharpe"]), float(z["max_dd"]), float(z["strategie"]), float(z["halten"])],
        [-0.5074498391473914, -0.3120890916409499, 0.2119584675975641, -0.08772241992882557], "DLTA:", 1e-6)


pruefe(6, "ranking", t6)

# Ticket 7: vektorisiert (keine Python-Schleifen in Ticket 1 bis 5)
VERBOTEN = (ast.For, ast.While, ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)
VERBOTENE_METHODEN = {"iterrows", "itertuples", "apply", "applymap"}
FUNKTIONEN = ["lade_kurse", "reihe", "renditen", "kennzahlen", "drawdown_reihe", "max_drawdown",
              "gleitender_durchschnitt", "signale", "backtest"]


def t7():
    fertig, verstoesse = 0, []
    for name in FUNKTIONEN:
        baum = ast.parse(textwrap.dedent(inspect.getsource(getattr(k, name))))
        offen = any(isinstance(n, ast.Raise) and "NotImplementedError" in ast.unparse(n) for n in ast.walk(baum))
        if offen:
            continue
        fertig += 1
        for n in ast.walk(baum):
            if isinstance(n, VERBOTEN):
                verstoesse.append(f"{name}: {type(n).__name__} in Zeile {n.lineno}")
            elif isinstance(n, ast.Attribute) and n.attr in VERBOTENE_METHODEN:
                verstoesse.append(f"{name}: .{n.attr}() in Zeile {n.lineno}")
    if fertig == 0:
        raise NotImplementedError
    assert not verstoesse, "Schleife gefunden: " + "; ".join(verstoesse)
    if fertig < len(FUNKTIONEN):
        raise AssertionError(f"bisher {fertig} von {len(FUNKTIONEN)} Funktionen fertig, diese sind schleifenfrei")


pruefe(7, "Ticket 1 bis 5 ohne Python-Schleifen", t7)

TITEL = {1: "Daten laden", 2: "Renditen und Kennzahlen", 3: "Drawdown", 4: "Gleitender Durchschnitt",
         5: "Signale und Backtest", 6: "Ranking", 7: "Vektorisiert"}
gesamt = gruen = 0
for t in sorted(ergebnis):
    print(f"\nTicket {t}: {TITEL[t]}")
    for status, name, info in ergebnis[t]:
        gesamt += 1
        gruen += status == "✓"
        print(f"  {status} {name}" + (f"  → {info}" if info else ""))
print(f"\n{gruen} von {gesamt} Prüfungen grün.")
