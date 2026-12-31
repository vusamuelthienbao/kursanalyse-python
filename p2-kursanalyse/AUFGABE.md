# Projekt 2: Kursanalyse und Strategie-Backtest

**Auftraggeber:** Research-Desk · **Rolle:** du als Entwickler, Claude als Projektleitung und Reviewer
**Zeitbudget:** 5–7 Stunden, verteilt auf 3–4 Sitzungen · **Schwierigkeit:** ★★★

## 1. Ausgangslage

Das Research-Team will für fünf Aktien schnell sehen, wie sie im ersten Halbjahr gelaufen sind: Rendite, Risiko, schlimmster Einbruch. Außerdem soll geprüft werden, ob eine einfache Trendfolge-Strategie (Kreuzung zweier gleitender Durchschnitte) besser gewesen wäre als Kaufen und Halten.

**Auftrag:** Ein Python-Skript, das die Schlusskurse einliest, Kennzahlen berechnet, die Strategie ohne Blick in die Zukunft backtestet und ein Ranking ausgibt.

## 2. Lieferumfang

- [ ] `src/kurse.py` mit allen Funktionen aus den Tickets
- [ ] `python check.py` zeigt **18 von 18 Prüfungen grün**
- [ ] `python src/kurse.py` gibt die Ranking-Tabelle aus (Ticket 6)
- [ ] Bonus: Chart Kurs + beide Durchschnitte + Signale für einen Ticker

## 3. Rahmen

| | |
|---|---|
| Python | 3.10 oder neuer |
| Erlaubt | Standardbibliothek: `csv`, `math`, `statistics`. Für den Bonus zusätzlich `matplotlib`. |
| Nicht erlaubt | `pandas`, `numpy`. Dasselbe Projekt bauen wir später in pandas nach, dann siehst du den Unterschied. |
| Stil | reine Funktionen (keine Eingabe verändern), keine globalen Variablen, Hilfsfunktionen sind erlaubt |
| Nicht ändern | Funktionsnamen, Parameter, Rückgabeformen und `check.py` |

## 4. Daten (`data/schlusskurse.csv`)

- 637 Zeilen, Spalten `datum,ticker,schluss`, Komma-getrennt, ISO-Datum, Punkt als Dezimaltrennzeichen
- 5 erfundene Ticker: `ALPX`, `BRVO`, `CRNA`, `DLTA`, `EPSN`, Handelstage 02.01.–30.06.2026
- **Unsortiert.** `BRVO` hat 3 fehlende Tage.
- Synthetisch erzeugt (Zufallspfade), keine echten Marktdaten

## 5. Tickets

### Ticket 1: Daten laden · ca. 30 Min
`lade_kurse(pfad)` liefert `{ticker: [(datum, kurs), …]}`, aufsteigend sortiert

**Akzeptanz:** 128 Tage je Ticker, BRVO 125. Kurse sind `float`, alle Reihen sortiert.
**Werkzeuge:** `csv.DictReader`, `setdefault(...).append(...)` (Muster dict von Listen), `sorted()` auf Tupeln
**Stolperfalle:** ISO-Daten (`2026-01-02`) sortieren als String korrekt. Warum klappt das bei `02.01.2026` nicht?

### Ticket 2: Renditen und Kennzahlen · ca. 45 Min
`renditen(preise)` und `kennzahlen(r)`

**Akzeptanz:** `renditen([100, 110, 99])` ergibt `[0.1, -0.1]`. Sharpe-Ratio annualisiert mit `sqrt(252)`.
**Werkzeuge:** `range(1, len(preise))` oder `zip(preise, preise[1:])`, `statistics.mean`, `statistics.stdev`, `math.sqrt`
**Stolperfalle:** `stdev` (Stichprobe) ist nicht dasselbe wie `pstdev` (Grundgesamtheit). Gefordert ist `stdev`.

### Ticket 3: Maximaler Drawdown · ca. 30 Min
`max_drawdown(preise)`

**Akzeptanz:** `[100, 120, 90, 130]` ergibt `-0.25`, nur steigende Kurse ergeben `0.0`.
**Werkzeuge:** eine Schleife mit zwei laufenden Variablen (bisheriges Hoch, schlimmster Rückgang), `max`, `min`
**Vorgehen:** Spiel das Beispiel `[100, 50, 200, 150]` von Hand durch. Welche Werte haben deine zwei Variablen nach jedem Schritt?

### Ticket 4: Gleitender Durchschnitt · ca. 30 Min
`gleitender_durchschnitt(preise, n)`

**Akzeptanz:** gleiche Länge wie die Eingabe, die ersten `n-1` Werte sind `None`.
**Werkzeuge:** **Slicing** `preise[i - n + 1 : i + 1]`, `sum()`, `len()`
**Stolperfalle:** Prüfe mit `[1, 2, 3, 4]` und `n=2` von Hand, welche Indizes dein Slice an Position `i = 1` erwischt.

### Ticket 5: Signale und Backtest · ca. 90 Min ⟵ Kern des Projekts
`signale(reihe, kurz, lang)` und `backtest(reihe, sig)`

**Akzeptanz:** 10 Signale für ALPX (siehe `check.py`). Das kleine Backtest-Beispiel stimmt exakt, das Endvermögen ALPX ist ≈ 0,9841.
**Werkzeuge:** zweimal `gleitender_durchschnitt`, Vergleich von Tag `t` mit `t-1`, `dict(sig)` für schnellen Datumszugriff
**Wichtig, kein Blick in die Zukunft:** Ein Signal am Schluss von Tag `t` beeinflusst erst die Rendite von `t+1`. Rechne das 5-Tage-Beispiel aus `check.py` zuerst von Hand. Wann änderst du die Position, vor oder nach der Vermögensberechnung des Tages?

### Ticket 6: Ranking und Ausgabe · ca. 45 Min
`ranking(kurse)` und `main()`

**Akzeptanz:** sortiert nach Sharpe absteigend, Felder `ticker`, `sharpe`, `max_dd`, `strategie`, `halten`.
**Werkzeuge:** alle bisherigen Funktionen, `sorted(key=...)`, f-Strings wie `f"{x:>7.1%}"` für eine bündige Tabelle
**Fachliche Frage zur Retro:** Bei welchen Tickern schlägt die Strategie Kaufen und Halten, und warum ist das nach einem halben Jahr mit fünf Aktien noch kein Beweis?

### Bonus: Chart · ca. 30 Min
Für einen Ticker: Kurs, beide gleitenden Durchschnitte, Kauf- und Verkaufspunkte als Marker. Als `chart_<ticker>.png` speichern.
**Werkzeuge:** `matplotlib.pyplot`: `plot`, `scatter`, `legend`, `savefig`

## 6. Definition of Done

- [ ] `check.py`: 18/18 grün
- [ ] Keine Funktion verändert ihre Eingabe
- [ ] Keine Rendite oder kein Signal nutzt Daten aus der Zukunft
- [ ] Ranking-Tabelle lesbar ausgegeben
- [ ] Code an Claude zum Review geschickt

## 7. Arbeitsweise mit Claude

- **Festgehangen?** Schick mir Ticket, Code und Fehlermeldung. Du bekommst einen Hinweis, keine Lösung.
- **Review** je Ticket, **Retro** am Ende, wie in Projekt 1.
- Projekt 2 baut auf Projekt 1 auf (dict von Listen, Sortieren). Am besten in dieser Reihenfolge bearbeiten.
