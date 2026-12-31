# Projekt 4: Kursanalyse mit pandas

**Auftraggeber:** Research-Desk · **Rolle:** du als Entwickler, Claude als Projektleitung und Reviewer
**Zeitbudget:** 4–6 Stunden, verteilt auf 3 Sitzungen · **Schwierigkeit:** ★★★

## 1. Ausgangslage

Projekt 2 läuft, aber der Research-Desk will mehr Ticker und längere Zeiträume auswerten. Schleifen über Listen werden dafür zu langsam und zu lang. Standard im Quant-Umfeld ist pandas: Zeitreihen mit Datumsindex, vektorisierte Rechnungen, fehlende Werte als `NaN`.

**Auftrag:** Projekt 2 mit pandas nachbauen. Gleiche Daten, gleiche Regeln, **gleiche Ergebnisse auf 9 Nachkommastellen**. Der Unterschied liegt im Werkzeug, nicht in der Fachlogik.

## 2. Lieferumfang

- [ ] `src/kurse_pd.py` mit allen Funktionen aus den Tickets
- [ ] `python check.py` zeigt **20 von 20 Prüfungen grün**
- [ ] `python src/kurse_pd.py` gibt die Ranking-Tabelle aus (Ticket 6)
- [ ] Retro: Zeilen, Lesbarkeit und Fehlerquellen im Vergleich zu Projekt 2

## 3. Rahmen

| | |
|---|---|
| Python | deine venv `lernpfad` (pandas 3.1, numpy 2.5) |
| Erlaubt | `pandas`, `math`. Für den Bonus zusätzlich `matplotlib`, `time`. |
| Nicht erlaubt | In Ticket 1 bis 5 **keine Python-Schleifen**: kein `for`, kein `while`, keine Comprehension, kein `iterrows`, `itertuples` oder `apply`. `check.py` prüft das (Ticket 7). In Ticket 6 ist eine Schleife über die Ticker erlaubt. |
| Stil | reine Funktionen (Eingaben nie verändern), keine globalen Variablen |
| Nicht ändern | Funktionsnamen, Parameter, Rückgabetypen und `check.py` |

## 4. Daten (`data/schlusskurse.csv`)

Dieselbe Datei wie in Projekt 2: 637 Zeilen, `datum,ticker,schluss`, unsortiert, 5 synthetische Ticker. `BRVO` hat 3 fehlende Tage (27.02., 02.03., 21.04.).

**Neu ist die Form:** Statt `{ticker: [(datum, kurs), …]}` arbeitest du mit einem DataFrame im **Breitformat**: eine Zeile pro Tag, eine Spalte pro Ticker. Wo BRVO keinen Kurs hat, steht `NaN`.

## 5. Übersetzung Projekt 2 → pandas

| In Projekt 2 | In pandas |
|---|---|
| `csv.DictReader` + dict von Listen | `pd.read_csv(..., parse_dates=...)` + `pivot` |
| Liste `preise` | `pd.Series` mit Datumsindex |
| `None` | `NaN` |
| `preise[i - 1]` | `.shift()` |
| Schleife mit laufendem Hoch | `.cummax()` |
| Slice-Summe für den gleitenden Durchschnitt | `.rolling(n).mean()` |
| Vermögen per Schleife multiplizieren | `(1 + r).cumprod()` |
| `if a and b:` pro Tag | Maske `(a) & (b)` für alle Tage auf einmal |
| `sorted(..., key=lambda d: -d["sharpe"])` | `.sort_values(..., ascending=False)` |

## 6. Tickets

### Ticket 1: Daten laden · ca. 30 Min
`lade_kurse(pfad)` und `reihe(kurse, ticker)`

**Akzeptanz:** Form `(128, 5)`, Index ist ein `DatetimeIndex` namens `datum`, aufsteigend, Spalten alphabetisch. BRVO hat 3 `NaN`. `reihe(kurse, "BRVO")` hat 125 Werte.
**Werkzeuge:** `pd.read_csv(parse_dates=[...])`, `DataFrame.pivot(index=, columns=, values=)`, `sort_index()`, `Series.dropna()`
**Stolperfalle:** Warum braucht es `reihe()` überhaupt? Überleg, was `pct_change()` an den Lücken von BRVO liefern würde, wenn du die Spalte mit `NaN` direkt verwendest.

### Ticket 2: Renditen und Kennzahlen · ca. 30 Min
`renditen(preise)` und `kennzahlen(r)`

**Akzeptanz:** Kleines Beispiel `[0.1, -0.1]` mit Index ab Tag 2. Kennzahlen ALPX identisch zu Projekt 2.
**Werkzeuge:** `pct_change()`, `.iloc[1:]` oder `.dropna()`, `.mean()`, `.std()`, `math.sqrt`
**Stolperfallen:**
- Welchen `ddof` nutzt pandas' `.std()` standardmäßig, und entspricht das `statistics.stdev` aus Projekt 2?
- `.mean()` liefert einen numpy-Typ. Der Docstring verlangt `float`.

### Ticket 3: Drawdown · ca. 20 Min
`drawdown_reihe(preise)` und `max_drawdown(preise)`

**Akzeptanz:** `[100, 120, 90, 130]` ergibt `[0, 0, -0.25, 0]` bzw. `-0.25`. DLTA identisch zu Projekt 2.
**Werkzeuge:** `cummax()`, Division zweier Series, `.min()`
**Vorgehen:** Vergleich mit deiner Schleife aus dem Chart-Bonus von Projekt 2. Was übernimmt `cummax()`?

### Ticket 4: Gleitender Durchschnitt · ca. 15 Min
`gleitender_durchschnitt(preise, n)`

**Akzeptanz:** gleiche Länge, die ersten `n-1` Werte `NaN`, ALPX identisch zu Projekt 2.
**Werkzeuge:** `rolling(n)`, `.mean()`
**Stolperfalle:** Was liefert `rolling` mit `min_periods=1`, und warum wäre das hier falsch?

### Ticket 5: Signale und Backtest · ca. 90 Min ⟵ Kern des Projekts
`signale(preise, kurz, lang)` und `backtest(preise, sig)`

**Akzeptanz:** 10 Signale für ALPX wie in Projekt 2, kleines Beispiel exakt, Endvermögen ALPX ≈ 0,9841 und BRVO ≈ 0,8882.
**Werkzeuge:**
- Signale: `shift()` für den Vortag, Vergleiche ergeben **boolesche Series**, verknüpft mit `&`. Signaltage auswählen mit einer Maske.
- Backtest: `Series.map({...})`, `reindex(...)`, `ffill()`, `fillna(...)`, `shift(1)`, `cumprod()`

**Stolperfallen:**
- `and` funktioniert nicht zwischen Series, nur `&`, und jeder Vergleich braucht eigene Klammern. Warum?
- Was ergibt ein Vergleich mit `NaN`? Prüf, ob du die Regel „beide Durchschnitte existieren an t und t-1“ dadurch geschenkt bekommst.
- **Kein Blick in die Zukunft:** In Projekt 2 hast du die Position von gestern mit der Rendite von heute multipliziert. Welche Zeile in pandas sorgt für genau diese Verschiebung, und was passiert ohne sie?

### Ticket 6: Ranking und Ausgabe · ca. 45 Min
`ranking(kurse)` und `main()`

**Akzeptanz:** DataFrame, Index `ticker`, Spalten `sharpe`, `max_dd`, `strategie`, `halten`, sortiert nach Sharpe absteigend. Werte identisch zu Projekt 2.
**Werkzeuge:** Schleife über `kurse.columns`, dict von dicts, `pd.DataFrame.from_dict(..., orient="index")`, `sort_values`. Ausgabe: `to_string(formatters={...})` oder `.map("{:.1%}".format)` auf den Prozentspalten.
**Fachliche Frage zur Retro:** Die Ergebnisse sind gleich wie in Projekt 2. Was hat pandas also eigentlich verbessert, und wo liegt die neue Fehlerquelle?

### Ticket 7: Vektorisiert · ohne Zusatzaufwand
`check.py` sucht in den Funktionen aus Ticket 1 bis 5 nach Schleifen. Grün wird es erst, wenn alle fertig und schleifenfrei sind.

### Bonus A: Chart mit pandas · ca. 30 Min
Dein 3-Panel-Chart aus Projekt 2, gebaut mit `Series.plot(ax=...)` und `fill_between`. Ziel: höchstens halb so viele Zeilen wie die Version aus Projekt 2. Alle Daten kommen aus den Funktionen oben.

### Bonus B: Laufzeitvergleich · ca. 30 Min
500 synthetische Ticker mit 2.500 Tagen (z. B. Zufallsrenditen mit `numpy.random.default_rng(42)`). Miss mit `time.perf_counter()`, wie lange `ranking` in Projekt 2 und in Projekt 4 braucht. Was ist der Faktor?

## 7. Definition of Done

- [ ] `check.py`: 20/20 grün
- [ ] Keine Funktion verändert ihre Eingabe
- [ ] Kein Signal und keine Rendite nutzt Daten aus der Zukunft
- [ ] Ranking-Tabelle lesbar ausgegeben, Prozente mit 1 Nachkommastelle
- [ ] Code an Claude zum Review geschickt

## 8. Arbeitsweise mit Claude

- **Erst denken, dann prüfen:** Rechne für jedes Ticket zuerst ein Mini-Beispiel von Hand oder im Notebook (`s = pd.Series([...])`), bevor du `check.py` startest. Notier die Zahl deiner Prüfläufe pro Ticket, Ziel im Schnitt unter 3.
- **Festgehangen?** Schick mir Ticket, Code und Fehlermeldung. Du bekommst einen Hinweis, keine Lösung.
- **Review** je Ticket, **Retro** am Ende.
