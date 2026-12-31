"""Projekt 2: Kursanalyse und einfacher Strategie-Backtest.

Nur Standardbibliothek (pandas/numpy kommen in einem späteren Projekt).
Ausnahme: matplotlib, NUR für das Bonus-Ticket.

Begriffe:
  reihe   = Liste von (datum, schlusskurs), aufsteigend nach Datum, z. B. [("2026-01-02", 84.0), ...]
  preise  = nur die Schlusskurse einer Reihe, z. B. [84.0, 84.5, ...]
"""
import csv
import math
import statistics
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, MaxNLocator

PROJEKT = Path(__file__).resolve().parent.parent
CSV_PFAD = PROJEKT / "data" / "schlusskurse.csv"
PLOT_ORDNER = PROJEKT / "plots"

plt.rcParams.update({
    "font.family": ["Inter", "Segoe UI", "Arial", "sans-serif"],
    "font.size": 10,
    "axes.titlesize": 13, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "grid.linewidth": 0.6,
    "legend.frameon": False,
    "axes.edgecolor": "#888",   # Achsenlinien (Rahmen links/unten)
    "xtick.color": "#444",      # Tick-Striche + Beschriftung x
    "ytick.color": "#444",      # Tick-Striche + Beschriftung y
})


# ── Ticket 1 ─────────────────────────────────────────────────────────────
def lade_kurse(pfad: str | Path) -> dict[str, list[tuple[str, float]]]:
    """CSV (datum,ticker,schluss; unsortiert) -> {ticker: reihe}.

    Jede Reihe aufsteigend nach Datum sortiert, Kurse als float.
    """
    # 1. Defining the output framework: an empty dictionary, elements are added below
    price_data = {}

    # 2. Reading the price data file and assigning its elements to the output framework
    with open(pfad, newline='', encoding="utf-8") as csvfile:
        datareader = csv.DictReader(csvfile, delimiter=',')

        # for each row in the csv-file:
        for row in datareader:

            # Extracting the column elements of each row
            ticker = row["ticker"]
            date = row["datum"]
            close = float(row["schluss"])

            # if ticker is not included in the dict, ticker is added:

            if ticker not in price_data:
                price_data[ticker] = []

            # defining the single list element for the output frame and assigning a variable to it
            ticker_information = (date, close)

            # appending each list element to its respective list in the output frame depending on its ticker
            price_data[ticker].append(ticker_information)

    # 3. Sorting the list elements of each ticker by the date (ascending)
    for tick in price_data:
        price_data[tick].sort()

    return price_data


# ── Ticket 2 ─────────────────────────────────────────────────────────────
def renditen(preise: list[float]) -> list[float]:
    """Einfache Tagesrenditen: r_t = p_t / p_(t-1) - 1. Ergebnis ist um 1 kürzer."""
    price_tp1 = preise[1:]
    price_t_tp1 = list(zip(preise, price_tp1))
    r_ts = []
    for preis_t, preis_tp1 in price_t_tp1:
        r_t = (preis_tp1/preis_t) - 1
        r_ts.append(r_t)

    return r_ts


def kennzahlen(r: list[float]) -> dict[str, float]:
    """{"mittel": Mittelwert, "vola": Standardabweichung (Stichprobe),
        "sharpe": mittel / vola * sqrt(252)}  (Zinssatz 0, annualisiert)"""
    mittelwert = statistics.mean(r)
    volatility = statistics.stdev(r)
    annualized_sharpe = mittelwert / volatility * math.sqrt(252)

    return {"mittel": mittelwert, "vola": volatility, "sharpe": annualized_sharpe}


# ── Ticket 3 ─────────────────────────────────────────────────────────────
def drawdown_reihe(preise: list[float]) -> list[float]:
    """Für eine Preisliste wird eine Drawdownliste erstellt und ausgegeben."""
    dd = []
    max_preise = preise[0]

    for price in preise:

        if price > max_preise:
            max_preise = price

        curr_drawdown = ((price - max_preise) / max_preise)
        dd.append(curr_drawdown)
    return dd


def max_drawdown(preise: list[float]) -> float:
    """Größter prozentualer Rückgang vom bisherigen Höchststand, als negative Zahl.

    [100, 120, 90, 130] -> 90/120 - 1 = -0.25
    Steigt der Kurs nur, ist das Ergebnis 0.0.
    """
    dd_reihe = drawdown_reihe(preise=preise)
    return min(dd_reihe)


# ── Ticket 4 ─────────────────────────────────────────────────────────────
def gleitender_durchschnitt(preise: list[float], n: int) -> list[float | None]:
    """Gleitender Durchschnitt über n Tage, gleiche Länge wie preise.

    Die ersten n-1 Einträge sind None (nicht genug Daten).
    [1, 2, 3, 4], n=2 -> [None, 1.5, 2.5, 3.5]
    """
    mov_avgs = []
    for index, _ in enumerate(preise):
        if index < n-1:
            mov_avgs.append(None)
        else:
            moving_average = sum(preise[index - n + 1: index + 1])/n
            mov_avgs.append(moving_average)

    return mov_avgs


# ── Ticket 5 ─────────────────────────────────────────────────────────────
def signale(reihe: list[tuple[str, float]], kurz: int = 5, lang: int = 20) -> list[tuple[str, str]]:
    """Kreuzungen der beiden gleitenden Durchschnitte.

    "kauf":    an Tag t gilt  MA_kurz > MA_lang, an Tag t-1 galt  MA_kurz <= MA_lang
    "verkauf": an Tag t gilt  MA_kurz < MA_lang, an Tag t-1 galt  MA_kurz >= MA_lang
    Nur Tage, an denen beide Durchschnitte an t und t-1 existieren.
    Rückgabe: [(datum, "kauf" | "verkauf"), ...] in zeitlicher Reihenfolge.
    """
    # 0. Initial data manipulation - getting input data into the right formats
    prices = []
    days = []
    for day, price in reihe:
        prices.append(price)
        days.append(day)

    ma_s = gleitender_durchschnitt(prices, kurz)
    ma_l = gleitender_durchschnitt(prices, lang)

    ma_comp = list(zip(ma_s, ma_l))

    # 1. Signaling logic - creating signals for each day if conditions are met

    signal_output = []
    for index, (mas, mal) in enumerate(ma_comp):
        day = days[index]
        if index != 0:
            index_m1 = index - 1
            mas_m1 = ma_comp[index_m1][0]
            mal_m1 = ma_comp[index_m1][1]

            if None not in (mas, mal, mas_m1, mal_m1):
                # SIGNALING LOGIC
                # 1. kauf
                if mas > mal and mas_m1 <= mal_m1:
                    signal_output.append((day, "kauf"))

                # 2. verkauf
                elif mas < mal and mas_m1 >= mal_m1:
                    signal_output.append((day, "verkauf"))

    return signal_output


def backtest(reihe: list[tuple[str, float]], sig: list[tuple[str, str]]) -> list[float]:
    """Vermögensverlauf der Strategie, Start 1.0, gleiche Länge wie reihe.

    Position (0 oder 1) wird am Schluss eines Signaltages gesetzt und gilt
    für die Rendite des FOLGETAGES (kein Blick in die Zukunft):
        verm[0] = 1.0
        verm[t] = verm[t-1] * (1 + position_nach_tag[t-1] * r_t)
    Vor dem ersten Kaufsignal ist die Position 0.
    """

    # signal_dict is a dictionary with keys as signal days and vals as buy or sell signal-type
    signal_dict = dict(sig)

    # initial value of investment
    verm = [1.0]
    # initial state of investment (not invested)
    investment_state = [0]

    for index, (date, price) in enumerate(reihe[1:], start=1):

        last_price = reihe[index - 1][1]
        r_t = (price - last_price) / last_price

        verm.append(verm[index-1] * (1 + investment_state[index-1] * r_t))

        # buy/sell - signal is available
        if date in signal_dict:
            state = 1 if signal_dict[date] == "kauf" else 0
            investment_state.append(state)

        # if no buy or sell signal, quantity shares stays constant
        else:
            state = investment_state[index - 1]
            investment_state.append(state)

    return verm


# ── Ticket 6 ─────────────────────────────────────────────────────────────
def ranking(kurse: dict[str, list[tuple[str, float]]]) -> list[dict]:
    """Je Ticker ein dict: ticker, sharpe, max_dd, strategie (Endvermögen des Backtests - 1),
    halten (letzter Kurs / erster Kurs - 1). Sortiert nach sharpe absteigend."""

    ranking_output = []

    for stock, day_price in kurse.items():

        stock_price = []

        for _, price in day_price:
            stock_price.append(price)

        # 1. sharpe - kennzahl
        stock_rendite = renditen(stock_price)
        # mittel, vola, sharpe
        stock_kennzahlen = kennzahlen(stock_rendite)
        stock_sharpe = stock_kennzahlen["sharpe"]

        # 2. drawdown - kennzahl
        stock_max_drawdown = max_drawdown(stock_price)

        # 3. strategie - kennzahl

        stock_signale = signale(kurse[stock])
        stock_backtest = backtest(kurse[stock], stock_signale)
        stock_strategie = stock_backtest[-1] - 1

        # 4. halten - kennzahl
        stock_halten = stock_price[-1] / stock_price[0] - 1

        stock_dict = {
            "ticker": stock,
            "sharpe": stock_sharpe,
            "max_dd": stock_max_drawdown,
            "strategie": stock_strategie,
            "halten": stock_halten
        }

        ranking_output.append(stock_dict)

    # sorting dicts by sharpe descending
    return sorted(ranking_output, key=lambda d: d["sharpe"], reverse=True)


def chart_daten(kurse: dict[str, list[tuple[str, float]]], stock: str) -> dict[str, list]:
    """Berechnet alle Reihen, die plot_stock() für die Grafik eines Tickers braucht."""

    timestamps, close_prices = zip(*kurse[stock])

    timestamps_iso = [datetime.fromisoformat(t) for t in timestamps]
    ma_short = gleitender_durchschnitt(close_prices, 5)
    ma_long = gleitender_durchschnitt(close_prices, 20)

    sig = signale(kurse[stock])
    all_signals = dict(sig)
    preis_je_tag = dict(kurse[stock])
    timestamps_buy_signals = [timestamp for timestamp, signal_art in all_signals.items() if signal_art == "kauf"]
    timestamps_sell_signals = [timestamp for timestamp, signal_art in all_signals.items() if signal_art == "verkauf"]

    timestamps_buy_signals_iso = [datetime.fromisoformat(t) for t in timestamps_buy_signals]
    timestamps_sell_signals_iso = [datetime.fromisoformat(t) for t in timestamps_sell_signals]

    price_buy_signals = [preis_je_tag[timestamp] for timestamp in timestamps_buy_signals]
    price_sell_signals = [preis_je_tag[timestamp] for timestamp in timestamps_sell_signals]

    # change of investment always on the next day (t+1) visible
    investment_state = [0]
    for t in timestamps:
        if t in all_signals:
            state = 1 if all_signals[t] == "kauf" else 0
            investment_state.append(state)
        else:
            state = investment_state[-1]
            investment_state.append(state)
    investment_state = investment_state[:-1]

    # cumulative return buy and hold
    cr_bh = []
    for p in close_prices:
        cr = (p / close_prices[0] - 1)
        cr_bh.append(cr)

    # cumulative return strategy
    cr_s = []
    vermoegen = backtest(kurse[stock], sig=sig)
    for v in vermoegen:
        cr = (v / vermoegen[0] - 1)
        cr_s.append(cr)

    # drawdown buy and hold
    dd_bh = drawdown_reihe(close_prices)
    # drawdown strategy
    dd_s = drawdown_reihe(vermoegen)

    output_dict = {
        "time": timestamps_iso,
        "price": close_prices,
        "mas": ma_short,
        "mal": ma_long,
        "price_buy": price_buy_signals,
        "price_sell": price_sell_signals,
        "time_buy_iso": timestamps_buy_signals_iso,
        "time_sell_iso": timestamps_sell_signals_iso,
        "investment_state": investment_state,
        "cumulative_return_bh": cr_bh,
        "cumulative_return_s": cr_s,
        "drawdown_bh": dd_bh,
        "drawdown_s": dd_s
    }
    return output_dict


def plot_stock(stock_kurse: dict[str, list[tuple[str, float]]], stock: str, kzs: list[dict]) -> None:
    """Plottet die Übersichtsgrafik für einen Ticker und speichert sie in plots/.

    kzs ist das Ergebnis von ranking() und muss einen Eintrag für stock enthalten.
    """
    kz = next((s for s in kzs if s["ticker"] == stock), None)
    if kz is None:
        raise ValueError(f"Keine Kennzahlen für {stock} in kzs")
    sharpe = kz["sharpe"]
    max_dd = kz["max_dd"]
    strategie = kz["strategie"]
    buy_and_hold = kz["halten"]

    data = chart_daten(stock_kurse, stock)
    start_date = str(data["time"][0])[0:10]
    end_date = str(data["time"][-1])[0:10]
    max_price = max(data["price"])
    min_price = min(data["price"])

    # 1. chart: stock price, mas, signals, investment state
    fig, ax = plt.subplots(
        3, 1,
        sharex=True,
        layout='constrained',
        figsize=(12, 8.5),
        gridspec_kw={"height_ratios": [3, 1.6, 1]}
    )

    ax[0].set_ylabel("Preis")
    ax[0].set_title(f"{stock} · MA-Crossover 5/20 vs. Buy & Hold · {start_date} - {end_date}")

    # price over time
    ax[0].plot(data["time"], data["price"], color="#1f2933", lw=1.4, label="Kurs")
    # short ma - 5 days
    ax[0].plot(data["time"], data["mas"], color="#2b6cb0", lw=1.0, label="MA 5")
    # long ma - 20 days
    ax[0].plot(data["time"], data["mal"], color="#a0aec0", lw=1.4, label="MA 20")

    # buy and sell signals
    ax[0].scatter(
        data["time_buy_iso"], data["price_buy"],
        marker="^", label="Kauf",
        color="#2f855a", edgecolors="white",
        s=70, zorder=5
    )
    ax[0].scatter(
        data["time_sell_iso"], data["price_sell"],
        marker="v", label="Verkauf",
        color="#c53030", edgecolors="white",
        s=70, zorder=5
    )

    # investment state
    ax[0].fill_between(
        data["time"], min_price, max_price,
        where=[n == 1 for n in data["investment_state"]],
        step="post", color="#2f855a", alpha=0.07,
        linewidth=0, zorder=0, label="investiert"
    )

    ax[0].text(
        0.99, 0.04,
        f"{'Sharpe (Aktie)':<16}{sharpe:>7.2f}\n{'Max. DD':<16}{max_dd:>7.1%}"
        f"\n{'Strategie':<16}{strategie:>7.1%}\n{'Halten':<16}{buy_and_hold:>7.1%}",
        transform=ax[0].transAxes,
        ha="right", va="bottom",
        family="monospace", fontsize=9, multialignment="left",
        bbox=dict(boxstyle="round,pad=0.5", fc="white", ec="#cbd5e0")
    )

    # 2. chart: cumulative return of strategy and buy & hold
    ax[1].yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax[1].yaxis.set_major_locator(MaxNLocator(8))   # Maximale Anzahl der Achsenwerte
    ax[1].set_ylabel("Kum. Rendite in Prozent")
    ax[1].plot(data["time"], data["cumulative_return_bh"], color="#718096", lw=1.2, ls="--", label="Buy & Hold")
    ax[1].plot(data["time"], data["cumulative_return_s"], color="#2b6cb0", lw=1.6, label="Strategie")
    ax[1].axhline(0, color="#444", lw=0.7)

    # 3. chart: drawdown strategy and buy & hold
    ax[2].set_xlabel("Datum")
    ax[2].set_ylabel("Drawdown in Prozent")
    ax[2].yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax[2].yaxis.set_major_locator(MaxNLocator(8))   # Maximale Anzahl der Achsenwerte
    ax[2].plot(data["time"], data["drawdown_bh"], color="#718096", ls="--", label="Buy & Hold")
    ax[2].fill_between(
        data["time"], data["drawdown_s"], 0,
        color="#c53030", alpha=0.30,
        linewidth=0, label="Strategie"
    )

    for number in range(3):
        ax[number].legend()

    fig.text(
        0.01, -0.01,
        "Quelle: Synthetisch erstellte Daten - Signal am Schlusskurs, "
        "Position ab Folgetag; keine Transaktionskosten, Zins 0.",
        fontsize=8, color="#718096", ha="left", va="top"
    )

    PLOT_ORDNER.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_ORDNER / f"chart_{stock}_{start_date}_{end_date}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def ask(prompt: str, default: str) -> str:
    """Fragt einen Wert im Terminal ab, Enter übernimmt den Default."""
    value = input(f"{prompt} [{default}]: ").strip()
    return value or default


def main() -> None:
    """Gesamtlauf: laden, Ranking berechnen, als Tabelle ausgeben (Prozent mit 1 Nachkommastelle)."""

    # 1. Load csv
    i_file_path = ask("file-path", str(CSV_PFAD))
    kurse = lade_kurse(i_file_path)

    # 2. Calculate Ranking
    stocks_ranked = ranking(kurse)

    # 3. Create Ranking table
    # 3.1 Columns and Separator
    print(
        f"{'Ticker':<15}{'Sharpe':>15}{'Max. Drawdown':>15}"
        f"{'Strategie':>15}{'Halten':>15}"
    )
    print("-" * 75)

    # 3.2 Whole rows through a loop
    for stock in stocks_ranked:
        print(
            f"{stock['ticker']:<15}{stock['sharpe']:>15.2f}"
            f"{stock['max_dd']:>15.1%}{stock['strategie']:>15.1%}"
            f"{stock['halten']:>15.1%}"
        )

    # 4. Bonus: Charts
    for single_stock in stocks_ranked:
        plot_stock(kurse, single_stock["ticker"], kzs=stocks_ranked)


if __name__ == "__main__":
    main()
