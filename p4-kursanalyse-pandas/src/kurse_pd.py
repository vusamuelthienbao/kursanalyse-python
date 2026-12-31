"""Projekt 4: Kursanalyse und Strategie-Backtest mit pandas.

Gleiche Daten, gleiche Kennzahlen, gleiche Ergebnisse wie Projekt 2, aber
vektorisiert: In den Tickets 1 bis 5 keine Python-Schleifen (for, while,
Comprehensions, iterrows, itertuples, apply). check.py prüft das.

Begriffe:
  kurse   = DataFrame im Breitformat: Index = Datum (DatetimeIndex, aufsteigend),
            eine Spalte je Ticker, Werte = Schlusskurse, fehlende Tage = NaN
  preise  = Series einer Aktie ohne NaN, Index = Datum, z. B. reihe(kurse, "ALPX")
"""
import math
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter, MaxNLocator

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


PROJEKT = Path(__file__).resolve().parent.parent
CSV_PFAD = PROJEKT / "data" / "schlusskurse.csv"
PLOT_ORDNER = PROJEKT / "plots"


# ── Ticket 1 ─────────────────────────────────────────────────────────────
def lade_kurse(pfad: str | Path) -> pd.DataFrame:
    """CSV (datum,ticker,schluss; unsortiert) -> DataFrame im Breitformat.

    Index: DatetimeIndex namens "datum", aufsteigend. Spalten: Ticker, alphabetisch.
    Fehlende Tage eines Tickers bleiben NaN.
    """
    df = (
        pd.read_csv(pfad, sep=",", parse_dates=["datum"])
        .pivot(columns="ticker", index="datum", values="schluss")
        .sort_index(axis=1, ascending=True)
    )

    return df


def reihe(kurse: pd.DataFrame, ticker: str) -> pd.Series:
    """Kursreihe eines Tickers ohne fehlende Tage (wie die Listen in Projekt 2)."""
    serie = kurse[ticker].dropna()
    return serie


# ── Ticket 2 ─────────────────────────────────────────────────────────────
def renditen(preise: pd.Series) -> pd.Series:
    """Einfache Tagesrenditen r_t = p_t / p_(t-1) - 1. Um 1 kürzer, Index ab dem 2. Tag."""
    rendite = preise.pct_change(periods=1).dropna()
    return rendite


def kennzahlen(r: pd.Series) -> dict[str, float]:
    """{"mittel": Mittelwert, "vola": Standardabweichung (Stichprobe),
        "sharpe": mittel / vola * sqrt(252)}  (Zinssatz 0, annualisiert). Werte als float."""

    mittel = r.mean()
    vola = r.std(ddof=1)
    sharpe = mittel / vola * math.sqrt(252)

    kz = {
        "mittel": float(mittel),
        "vola": float(vola),
        "sharpe": float(sharpe),
    }

    return kz


# ── Ticket 3 ─────────────────────────────────────────────────────────────
def drawdown_reihe(preise: pd.Series) -> pd.Series:
    """Abstand zum bisherigen Höchststand an jedem Tag, als negative Zahl oder 0.

    [100, 120, 90, 130] -> [0.0, 0.0, -0.25, 0.0]
    """
    kummax = preise.cummax()
    dd = (preise - kummax) / kummax
    return dd


def max_drawdown(preise: pd.Series) -> float:
    """Größter Rückgang vom bisherigen Höchststand. [100, 120, 90, 130] -> -0.25"""
    dd = float(drawdown_reihe(preise).min())  # min, da Drawdowns negativ sind
    return dd


# ── Ticket 4 ─────────────────────────────────────────────────────────────
def gleitender_durchschnitt(preise: pd.Series, n: int) -> pd.Series:
    """Gleitender Durchschnitt über n Tage, gleiche Länge, die ersten n-1 Werte NaN."""
    gl_ds = preise.rolling(window=n, min_periods=n).mean()
    return gl_ds


# ── Ticket 5 ─────────────────────────────────────────────────────────────
def signale(preise: pd.Series, kurz: int = 5, lang: int = 20) -> pd.Series:
    """Kreuzungen der beiden gleitenden Durchschnitte, Regeln wie in Projekt 2.

    "kauf":    an Tag t gilt  MA_kurz > MA_lang, an Tag t-1 galt  MA_kurz <= MA_lang
    "verkauf": an Tag t gilt  MA_kurz < MA_lang, an Tag t-1 galt  MA_kurz >= MA_lang
    Rückgabe: Series nur mit den Signaltagen, Index = Datum, Werte "kauf" | "verkauf".
    """
    gl_dsk = gleitender_durchschnitt(preise=preise, n=kurz)
    gl_dsl = gleitender_durchschnitt(preise=preise, n=lang)

    gl_dsks1 = gl_dsk.shift(1)
    gl_dsls1 = gl_dsl.shift(1)

    kauf = (gl_dsk > gl_dsl) & (gl_dsks1 <= gl_dsls1)
    verkauf = (gl_dsk < gl_dsl) & (gl_dsks1 >= gl_dsls1)

    sig = pd.Series(None, index=preise.index, dtype=str)
    sig.loc[kauf] = "kauf"
    sig.loc[verkauf] = "verkauf"

    return sig.dropna()


def position(preise: pd.Series, sig: pd.Series) -> pd.Series:
    """Position der Strategie je Tag, gleicher Index wie preise.

    1 = investiert, 0 = nicht investiert. Ein Signal wirkt ab dem Folgetag (shift(1)).
    """
    s = pd.Series(None, index=preise.index, dtype=float)
    s.iloc[0] = 0
    s.loc[sig[sig == "kauf"].index] = 1
    s.loc[sig[sig == "verkauf"].index] = 0
    inv_state = s.shift(1).ffill()
    return inv_state


def backtest(preise: pd.Series, sig: pd.Series) -> pd.Series:
    """Vermögensverlauf der Strategie, Start 1.0, gleicher Index wie preise.

    Position (0 oder 1) wird am Schluss eines Signaltages gesetzt und gilt
    für die Rendite des FOLGETAGES. Vor dem ersten Kaufsignal ist die Position 0.
    """
    r = renditen(preise=preise)

    inv_state = position(preise=preise, sig=sig)

    g_daily = ((r * inv_state) + 1).fillna(1)
    wealth = g_daily.cumprod()
    return wealth


# ── Ticket 6 ─────────────────────────────────────────────────────────────
def ranking(kurse: pd.DataFrame) -> pd.DataFrame:
    """Je Ticker eine Zeile, Index = Ticker (Name "ticker"),
    Spalten: sharpe, max_dd, strategie (Endvermögen - 1), halten (letzter / erster Kurs - 1).
    Sortiert nach sharpe absteigend. Eine Schleife über die Ticker ist hier erlaubt."""
    ks = {}

    for kurs in kurse.columns:
        ks[kurs] = info_kennzahlen(preise=reihe(kurse, ticker=kurs))

    df = pd.DataFrame.from_dict(data=ks, orient='index').sort_values(by="sharpe", axis=0, ascending=False)
    df.index.name = "ticker"
    return df


def info_kennzahlen(preise: pd.Series) -> dict[str, float]:
    """Kennzahlen einer Aktie: sharpe, max_dd, strategie (Endvermögen - 1), halten."""

    r_t = renditen(preise=preise)
    kzl = kennzahlen(r=r_t)
    v_t = backtest(preise=preise, sig=signale(preise))

    sharpe = kzl["sharpe"]
    max_dd = max_drawdown(preise=preise)
    strategie = float(v_t.iloc[-1] - 1)
    halten = float(preise.iloc[-1] / preise.iloc[0] - 1)

    out = {
        "sharpe": sharpe,
        "max_dd": max_dd,
        "strategie": strategie,
        "halten": halten
    }

    return out


def get_chart_information(preise: pd.Series) -> pd.DataFrame:
    """Alle Reihen für plot_chart() in einem DataFrame, Index = Datum.

    Spalten: p_t, dd_s, ma5, ma20, price_buy, price_sell, inv_state, wealth, dd_h, r_scum, r_hcum.
    price_buy und price_sell sind nur an Signaltagen gefüllt, sonst NaN.
    """

    ma5 = gleitender_durchschnitt(preise=preise, n=5)
    ma20 = gleitender_durchschnitt(preise=preise, n=20)

    sig = signale(preise=preise, kurz=5, lang=20)

    price_buy = preise[sig[sig == "kauf"].index]
    price_sell = preise[sig[sig == "verkauf"].index]

    inv_state = position(preise=preise, sig=sig)

    wealth = backtest(preise=preise, sig=sig)

    dd_s = drawdown_reihe(preise=wealth)
    dd_h = drawdown_reihe(preise=preise)

    r_scum = wealth - 1
    r_hcum = preise / preise.iloc[0] - 1

    information = pd.DataFrame(
        data={
            "p_t": preise,
            "dd_s": dd_s,
            "ma5": ma5,
            "ma20": ma20,
            "price_buy": price_buy,
            "price_sell": price_sell,
            "inv_state": inv_state,
            "wealth": wealth,
            "dd_h": dd_h,
            "r_scum": r_scum,
            "r_hcum": r_hcum,
        }
    )

    return information


def plot_chart(preise: pd.Series, ticker: str, info_series: pd.DataFrame, info_kzl: dict[str, float]) -> None:
    """Plottet die Übersichtsgrafik für einen Ticker und speichert sie in plots/."""

    start_date = preise.index[0].strftime("%Y-%m-%d")
    end_date = preise.index[-1].strftime("%Y-%m-%d")
    max_price = preise.max()
    min_price = preise.min()

    sharpe = info_kzl["sharpe"]
    max_dd = info_kzl["max_dd"]
    strategie = info_kzl["strategie"]
    buy_and_hold = info_kzl["halten"]

    fig, ax = plt.subplots(
        3, 1,
        sharex=True, layout='constrained',
        figsize=(12, 8.5), gridspec_kw={"height_ratios": [3, 1.6, 1]}
    )

    ax[0].set_ylabel("Preis")
    ax[0].set_title(f"{ticker} · MA-Crossover 5/20 vs. Buy & Hold · {start_date} - {end_date}")

    # price over time
    ax[0].plot(info_series.index, info_series["p_t"], color="#1f2933", lw=1.4, label="Kurs")
    # short ma - 5 days
    ax[0].plot(info_series.index, info_series["ma5"], color="#2b6cb0", lw=1.0, label="MA 5")
    # long ma - 20 days
    ax[0].plot(info_series.index, info_series["ma20"], color="#a0aec0", lw=1.4, label="MA 20")

    # buy and sell signals
    ax[0].scatter(
        info_series.index, info_series["price_buy"],
        marker="^", label="Kauf", color="#2f855a",
        edgecolors="white", s=70, zorder=5
    )
    ax[0].scatter(
        info_series.index, info_series["price_sell"],
        marker="v", label="Verkauf", color="#c53030",
        edgecolors="white", s=70, zorder=5
    )

    # investment state
    ax[0].fill_between(
        info_series.index, min_price, max_price,
        where=info_series["inv_state"] == 1, step="post",
        color="#2f855a", alpha=0.07, linewidth=0,
        zorder=0, label="investiert"
    )

    ax[0].text(
        0.99, 0.04,
        f"{'Sharpe (Aktie)':<16}{sharpe:>7.2f}"
        f"\n{'Max. DD':<16}{max_dd:>7.1%}"
        f"\n{'Strategie':<16}{strategie:>7.1%}"
        f"\n{'Halten':<16}{buy_and_hold:>7.1%}",
        transform=ax[0].transAxes,
        ha="right", va="bottom",
        family="monospace", fontsize=9, multialignment="left",
        bbox=dict(boxstyle="round,pad=0.5", fc="white", ec="#cbd5e0")
    )

    # 2. chart: cumulative return of strategy and buy & hold
    ax[1].yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax[1].yaxis.set_major_locator(MaxNLocator(8))   # Maximale Anzahl der Achsenwerte
    ax[1].set_ylabel("Kum. Rendite in Prozent")
    ax[1].plot(info_series.index, info_series["r_hcum"], color="#718096", lw=1.2, ls="--", label="Buy & Hold")
    ax[1].plot(info_series.index, info_series["r_scum"], color="#2b6cb0", lw=1.6, label="Strategie")
    ax[1].axhline(0, color="#444", lw=0.7)

    # 3. chart: drawdown strategy and buy & hold
    ax[2].set_xlabel("Datum")
    ax[2].set_ylabel("Drawdown in Prozent")
    ax[2].yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax[2].yaxis.set_major_locator(MaxNLocator(8))   # Maximale Anzahl der Achsenwerte
    ax[2].plot(info_series.index, info_series["dd_h"], color="#718096", ls="--", label="Buy & Hold")
    ax[2].fill_between(
        info_series.index, info_series["dd_s"], 0,
        color="#c53030", alpha=0.30, linewidth=0, label="Strategie"
    )

    for number in range(3):
        ax[number].legend()

    fig.text(
        0.01, -0.01,
        "Quelle: Synthetisch erstellte Daten "
        "- Signal am Schlusskurs, Position ab Folgetag; keine Transaktionskosten, Zins 0.",
        fontsize=8, color="#718096", ha="left", va="top"
    )
    PLOT_ORDNER.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_ORDNER / f"chart_{ticker}_{start_date}_{end_date}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Gesamtlauf: laden, Ranking berechnen, als Tabelle ausgeben (Prozent mit 1 Nachkommastelle)."""
    # 1. Laden der csv
    data = lade_kurse(pfad=CSV_PFAD)

    # 2. Berechnung des Rankings
    df = ranking(data)

    # 3. Erstellen der Output-Tabelle
    print(
        df.to_string(
            col_space=15,
            formatters={
                "sharpe": "{:.2f}".format,
                "max_dd": "{:.1%}".format,
                "strategie": "{:.1%}".format,
                "halten": "{:.1%}".format,
            },
        )
    )

    # 4. Bonus: Charts
    for ticker in df.index:
        p_t = reihe(data, ticker=ticker)
        info_series = get_chart_information(preise=p_t)
        info_kzl = info_kennzahlen(preise=p_t)
        plot_chart(p_t, ticker=ticker, info_series=info_series, info_kzl=info_kzl)


if __name__ == "__main__":
    main()
