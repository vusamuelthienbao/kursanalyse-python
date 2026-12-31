# Kursanalyse und MA-Crossover-Backtest in Python

Dieselbe Aufgabe zweimal gelöst: Kennzahlen, Signale und ein einfacher Strategie-Backtest für fünf Aktien, einmal nur mit der Python-Standardbibliothek (Projekt 2) und einmal vektorisiert mit pandas (Projekt 4). Beide Versionen liefern identische Ergebnisse, ein Laufzeitvergleich zeigt, ab wann sich pandas lohnt.

![Beispiel-Chart ALPX](docs/chart_ALPX_2026-01-02_2026-06-30.png)

## Inhalt

| Ordner | Projekt | Schwerpunkt |
|---|---|---|
| `p2-kursanalyse/` | Projekt 2: reines Python | Listen, dicts, Schleifen, `csv`, `statistics` |
| `p4-kursanalyse-pandas/` | Projekt 4: pandas | `pivot`, `pct_change`, `rolling`, `cummax`, `shift`, Masken, ohne Schleifen |

Beide Projekte berechnen je Aktie:

- **Tagesrenditen**, **Sharpe Ratio** (annualisiert, Zinssatz 0) und **Max Drawdown**
- **Gleitende Durchschnitte** über 5 und 20 Tage und daraus **Kauf- und Verkaufssignale** (MA-Crossover)
- einen **Backtest** der Strategie gegen Buy & Hold
- ein **Ranking** aller Aktien nach Sharpe Ratio
- eine **Grafik** je Aktie: Kurs mit Signalen, kumulierte Rendite, Drawdown

## Ergebnis

| Ticker | Sharpe | Max. Drawdown | Strategie | Halten |
|---|---:|---:|---:|---:|
| EPSN | 1.86 | -6.5 % | -1.4 % | 13.2 % |
| BRVO | 1.55 | -12.2 % | -11.2 % | 29.2 % |
| ALPX | 0.61 | -12.0 % | -1.6 % | 4.9 % |
| CRNA | 0.02 | -21.2 % | 13.9 % | -1.3 % |
| DLTA | -0.51 | -31.2 % | 21.2 % | -8.8 % |

Die Crossover-Strategie schlägt Buy & Hold hier nur bei den beiden fallenden Aktien. Bei steigenden Kursen verpasst sie durch die verzögerten Signale einen Teil des Anstiegs.

## Laufzeitvergleich (`p4-kursanalyse-pandas/src/laufzeit.py`)

`ranking()` beider Versionen auf zufällig erzeugten Kursen, jeweils die schnellste von 3 Messungen mit `time.perf_counter`. Die Umwandlung der Daten ins Format von Projekt 2 ist nicht Teil der Messung.

**100 Ticker, steigende Anzahl Tage**

| Tage | P2 (s) | P4 (s) | Faktor P2 / P4 |
|---:|---:|---:|---:|
| 250 | 0.069 | 0.237 | 0.29 |
| 500 | 0.129 | 0.259 | 0.50 |
| 1000 | 0.235 | 0.232 | 1.02 |
| 2000 | 0.483 | 0.260 | 1.86 |
| 4000 | 1.081 | 0.311 | 3.48 |
| 8000 | 2.146 | 0.344 | 6.25 |

- Reines Python wächst linear mit der Anzahl der Tage.
- pandas bleibt fast konstant: Die Zeit besteht vor allem aus dem festen Overhead je pandas-Aufruf, die eigentliche Rechnung ist sehr schnell.
- Ab etwa 1000 Tagen je Ticker ist pandas schneller, bei 8000 Tagen gut 6-mal.
- Bei steigender Tickerzahl (1000 Tage) wachsen beide Versionen linear, der Faktor bleibt konstant, weil beide eine Schleife über die Ticker haben.

Die Zeiten hängen vom Rechner ab (gemessen auf einem Laptop mit i5 und 16 GB RAM).

## Annahmen der Strategie

- Kaufsignal: MA 5 kreuzt MA 20 von unten. Verkaufssignal: MA 5 kreuzt MA 20 von oben.
- Das Signal entsteht am Schlusskurs, die Position gilt erst ab dem Folgetag (kein Blick in die Zukunft).
- Keine Transaktionskosten, keine Leerverkäufe, Zinssatz 0.
- Die Kursdaten in `data/schlusskurse.csv` sind **synthetisch** erzeugt.

## Ausführen

Voraussetzung: Python 3.11 oder neuer (entwickelt mit Python 3.15).

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate          # macOS/Linux
python -m pip install -r requirements.txt
```

Aus dem Hauptordner des Repos:

```bash
python p2-kursanalyse/check.py               # Tests Projekt 2
python p2-kursanalyse/src/kurse.py           # Ranking + Charts in p2-kursanalyse/plots/

python p4-kursanalyse-pandas/check.py        # Tests Projekt 4
python p4-kursanalyse-pandas/src/kurse_pd.py # Ranking + Charts in p4-kursanalyse-pandas/plots/
python p4-kursanalyse-pandas/src/laufzeit.py # Laufzeitvergleich (ca. 1 Minute)
```

## Entstehung

Beide Projekte stammen aus einem angeleiteten Python-Lernpfad. Aufgabenstellung (`AUFGABE.md`) und Prüfskripte (`check.py`) waren vorgegeben. Den Code in `src/` habe ich selbst geschrieben, mit Code-Reviews durch einen KI-Tutor, der Hinweise statt fertiger Lösungen gab. Beim Feinschliff vor der Veröffentlichung (Docstrings, Aufräumen) hat der Tutor einzelne Stellen direkt überarbeitet.