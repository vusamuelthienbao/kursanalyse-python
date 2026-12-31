"""Laufzeitvergleich: ranking() aus Projekt 2 (reines Python) gegen Projekt 4 (pandas).

Ergebnis:
- Mehr Tage je Ticker: pandas skaliert deutlich besser (ab ~1000 Tagen schneller, bei 8000 ~6x).
  Darunter dominiert der feste Overhead pro pandas-Aufruf.
- Mehr Ticker bei 1000 Tagen: Beide Versionen wachsen linear mit der Tickerzahl,
  da beide eine Schleife über die Ticker haben. Der Faktor bleibt etwa konstant.
- Bei kleinen Daten ist der Unterschied irrelevant (< 0,3 s). Dann entscheiden
  Lesbarkeit und Funktionsumfang, und die sprechen ebenfalls für pandas.

Die Zeiten hängen vom Rechner ab, die Werte oben stammen von einem Laptop (i5, 16 GB).
"""
import sys
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

import kurse_pd

PROJEKT = Path(__file__).resolve().parent.parent
P2 = PROJEKT.parent / "p2-kursanalyse" / "src"
sys.path.insert(0, str(P2))
import kurse  # noqa: E402  (Import erst nach dem sys.path-Eintrag möglich)


def erzeuge_kurse(n_ticker: int, n_tage: int, seed: int) -> pd.DataFrame:
    """Erzeugt synthetische Kurse für n_ticker für n_tage durch numpy.
    Annahmen sind Normalverteilung der täglichen Renditen der Preise und
    eine konstante tägliche Volatilität von 0.02."""

    rng = np.random.default_rng(seed=seed)
    rn_r = rng.normal(loc=0.0, scale=0.02, size=(n_tage, n_ticker))
    rn_p = 100 * (1 + rn_r).cumprod(axis=0)

    index = pd.bdate_range(start="2026-01-01", periods=n_tage)

    ticker_names = [f"T{n:03d}" for n in range(n_ticker)]

    df = pd.DataFrame(data=rn_p, index=index, columns=ticker_names)
    return df


def convert_to_dict(df: pd.DataFrame) -> dict[str, list[tuple[str, float]]]:
    """Wandelt das Breitformat (Index = Datum, Spalten = Ticker) in das Format von
    Projekt 2 um: {ticker: [(datum, kurs), ...]}.
    """

    dict_out = {}

    for ticker, prices in df.items():

        time_series = prices.index.strftime("%Y-%m-%d")
        price_list = prices.to_list()

        time_price = list(zip(time_series, price_list))

        dict_out[ticker] = time_price

    return dict_out


def messe(funktion: Callable, daten: pd.DataFrame | dict, wiederholungen: int = 3) -> float:
    """Misst die Laufzeit von funktion(daten) mehrmals und gibt die schnellste in Sekunden zurück."""

    time_count = []

    for _ in range(wiederholungen):
        start = time.perf_counter()
        funktion(daten)
        end = time.perf_counter()
        zeit = end - start
        time_count.append(zeit)

    return min(time_count)


def wiederholte_messungen(sizes: list[tuple[int, int]]) -> pd.DataFrame:
    """Je tupel mit n_ticker, n_tage wird der Zeitlauftest für p2: kurse.ranking und p4: kurse_pd.ranking ausgeführt.
    Die Zeit zum Ausführen der Funktion ranking() wird 3 Mal gemessen, wobei der niedrigste Wert der drei Durchläufe
    gespeichert wird. Output ist ein pd.DataFrame mit den Spalten (n_ticker, n_tage, p2_s, p4_s, faktor). Ein Faktor < 1
    bedeutet, dass p2 schneller als p4 durchlief. Ein Faktor > 1 bedeutet, dass p4 schneller als p2 durchlief.
    """
    data = []

    for n_ticker, n_tage in sizes:

        test_df = erzeuge_kurse(n_ticker=n_ticker, n_tage=n_tage, seed=1)
        test_dict = convert_to_dict(test_df)

        time_p2 = messe(funktion=kurse.ranking, daten=test_dict)
        time_p4 = messe(funktion=kurse_pd.ranking, daten=test_df)

        faktor = time_p2 / time_p4  # je größer, desto schneller ist p4 im Verhältnis zu p2

        row_values = {
            "n_ticker": n_ticker,
            "n_tage": n_tage,
            "p2_s": time_p2,
            "p4_s": time_p4,
            "faktor": faktor,
        }

        data.append(row_values)

    df = pd.DataFrame(data)

    return df


def groessen_reihe(
    start: int, n_elemente: int, n_ticker: int | None = None, n_tage: int | None = None
) -> list[tuple[int, int]]:
    """Liste von (n_ticker, n_tage) mit n_elemente Stufen, die sich jeweils verdoppeln.

    Genau eines von n_ticker oder n_tage wird fest vorgegeben, das andere wächst ab start.
    """
    if (n_ticker is None) and (n_tage is None):
        raise ValueError("Entweder n_ticker oder n_tage angeben, nicht keins von beiden.")

    elif n_ticker is None:
        liste = [(start * 2 ** n, n_tage) for n in range(n_elemente)]

    elif n_tage is None:
        liste = [(n_ticker, start * 2 ** n) for n in range(n_elemente)]

    else:
        raise ValueError("Entweder n_ticker oder n_tage angeben, nicht beide.")

    return liste


def laufzeit_test_out(df: pd.DataFrame) -> None:
    """Gibt die Ergebnisse von wiederholte_messungen() als Tabelle aus.

    faktor > 1: p4 ist schneller, faktor < 1: p2 ist schneller.
    """
    print(
        df.to_string(
            col_space=15,
            formatters={
                "p2_s": "{:.4f}".format,
                "p4_s": "{:.4f}".format,
                "faktor": "{:.2f}".format,
            },
        )
    )


def main() -> None:
    """Zwei Messreihen: Ticker fest und Tage steigend, dann Tage fest und Ticker steigend."""
    liste_ticker_fest = groessen_reihe(start=250, n_elemente=6, n_ticker=100)
    test_results_ticker_fest = wiederholte_messungen(sizes=liste_ticker_fest)
    liste_tage_fest = groessen_reihe(start=10, n_elemente=6, n_tage=1000)
    test_results_tage_fest = wiederholte_messungen(sizes=liste_tage_fest)

    # Erstellen der Output-Tabelle:
    laufzeit_test_out(test_results_ticker_fest)
    laufzeit_test_out(test_results_tage_fest)


if __name__ == "__main__":
    main()