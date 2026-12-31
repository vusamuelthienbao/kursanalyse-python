""" laufzeit.py
Pandas skaliert mit der Länge der Zeitreihe deutlich besser (ab ~1000 Zeilen pro Ticker schneller, bei 8000 ~6×).
Darunter dominiert der feste Overhead pro pandas-Aufruf. Bei kleinen Daten ist das aber irrelevant (< 0,3 s),
dann entscheiden Lesbarkeit und Funktionsumfang, und die sprechen ebenfalls für pandas.
Die Bearbeitungsgeschwindigkeit beider codes skaliert linear bei exponentiell steigender Tickeranzahl (Faktor hält sich relativ konstant bei 1x)
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

import kurse_pd
PROJEKT = Path(__file__).resolve().parent.parent
P2 = PROJEKT.parent / "p2-kursanalyse" / "src"
sys.path.insert(0, str(P2))
import kurse


def erzeuge_kurse(n_ticker: int, n_tage: int, seed: int) -> pd.DataFrame:
    """Erzeugt synthetische Kurse für n_ticker für n_tage durch numpy.
    Annahmen sind Normalverteilung der täglichen Renditen der Preise und
    eine konstante tägliche Volatilität von 0.02"""

    rng = np.random.default_rng(seed=seed)
    rn_r = rng.normal(loc=0.0, scale=0.02, size=(n_tage, n_ticker))
    rn_p = 100 * (1 + rn_r).cumprod(axis=0)

    index = pd.bdate_range(start="2026-01-01", periods=n_tage)

    ticker_names = [f"T{n:03d}" for n in range(n_ticker)]

    df = pd.DataFrame(data=rn_p, index=index, columns=ticker_names)
    return df


def convert_to_dict(df: pd.DataFrame) -> dict[str, list[tuple[str, float]]]:
    """Konvertiere ein pd.DataFrame mit Aufbau:
    Index: time
    Columns: [ticker_n]
    in ein dict was für p2 kurse.ranking lesbar ist.
    """

    dict_out = {}

    for ticker, prices in df.items():

        time_series = prices.index.strftime("%Y-%m-%d")
        price_list = prices.to_list()

        time_price = list(zip(time_series, price_list))

        dict_out[ticker] = time_price

    return dict_out


def messe(funktion: function, daten, wiederholungen=3) -> float:
    """Misst die Zeit, die funktion für einen Durchlauf braucht drei Mal. Das schnellste Ergebnis wird ausgegeben."""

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

        faktor = time_p2 / time_p4 # je größer faktor, desto langsamer p2 im verhältnis zu p4

        row_values = {
            "n_ticker": n_ticker,
            "n_tage": n_tage,
            "p2_s": time_p2,
            "p4_s": time_p4,
            "faktor": faktor
        }

        data.append(row_values)

    df = pd.DataFrame(data)

    return df

def groessen_reihe(start: int, n_elemente: int, n_ticker=None, n_tage=None) -> list[tuple[int, int]]:
    """Erstellen einer Liste aus n_elemente Anzahl von Tuples, wobei Index=0 die Anzahl der Ticker, und Index=1 die Anzahl der
    Tage denotiert. Startwert wird von start definiert. Wird für main() genutzt. Entweder n_ticker oder n_tage vorgegeben und konstant.
    """
    if (n_ticker is None) and (n_tage is None):
        raise ValueError("Neither n_ticker OR n_tage were defined. Either n_ticker OR n_tage")

    elif n_ticker is None:
        liste = [(start * 2 ** n, n_tage) for n in range(n_elemente)]

    elif n_tage is None:
        liste = [(n_ticker, start * 2 ** n) for n in range(n_elemente)]

    else:
        raise ValueError("Both n_ticker AND n_tage were defined. Either ONLY n_ticker or n_tage")

    return liste

def laufzeit_test_out(df: pd.DataFrame) -> None:
    """Gibt ein print - statement der Ergebnisse aus wiederholte_messungen aus.
    Zeilen sind die einzelnen Testläufe, Spalten sind n_ticker, n_tage, p2_s und p4_s (gemessene Zeit des besten Durchlaufs),
    und faktor (>1 bedeutet p4 ist schneller als p2, <1 bedeutet p2 ist schneller als p4)"""
    print(
        df.to_string(
        col_space=15,
        formatters={
            "p2_s": "{:.4f}".format,
            "p4_s": "{:.4f}".format,
            "faktor": "{:.4f}".format
            }
        )
    )


def main():

    liste_ticker_fest = groessen_reihe(start=250, n_elemente=6, n_ticker=100)
    test_results_ticker_fest = wiederholte_messungen(sizes=liste_ticker_fest)
    liste_tage_fest = groessen_reihe(start=10, n_elemente=6, n_tage=1000)
    test_results_tage_fest = wiederholte_messungen(sizes=liste_tage_fest)

    # Erstellen der Output-Tabelle:
    laufzeit_test_out(test_results_ticker_fest)
    laufzeit_test_out(test_results_tage_fest)


if __name__ == "__main__":
    main()
