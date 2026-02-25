**Copilot-Generated Testing Instructions for ParserEval**
# Testing-Anleitung für ParserEval

## Übersicht

Das Projekt verwendet **pytest** als Test-Framework für Unit-Tests. Tests wurden zum Großteil KI-generiert. Die Tests befinden sich im `tests/` Verzeichnis und decken die wichtigsten Module ab:

- **Evaluator** (42 Tests) - Alle Evaluierungs-Metriken und Hilfsfunktionen - **88% Coverage**
- **Adapter** (47 Tests) - HTML-Adaption, LaTeX-Normalisierung, Listen-Verarbeitung - **95% Coverage**

**Gesamt: 89 Tests**

## Tests ausführen

### Alle Tests ausführen

```powershell
pytest
```

### Tests mit ausführlicher Ausgabe

```powershell
pytest -v
```

### Spezifische Test-Datei ausführen

```powershell
pytest tests/test_evaluator.py
pytest tests/test_adapter.py
```

### Spezifische Test-Klasse ausführen

```powershell
pytest tests/test_evaluator.py::TestHelperFunctions
```

### Spezifischen Test ausführen

```powershell
pytest tests/test_adapter.py::TestAdapterLatexFunctions::test_hasLatexContent_with_commands
pytest tests/test_evaluator.py::TestHelperFunctions::test_normalize_basic
```
## Test-Struktur
### test_evaluator.py

Die Tests sind in thematische Klassen organisiert:

### 1. `TestHelperFunctions`
Tests für Utility-Funktionen:
- `normalize()` - String-Normalisierung
- `computeMetrics()` - Metriken-Berechnung (Precision, Recall, F1)
- `computeJaccardSimilarity()` - Jaccard-Ähnlichkeit
- `normalizeRow()`, `concatRow()` - Zeilen-Verarbeitung
- `tableToZSSTree()`, `flattenTree()` - Baum-Konvertierung
- `strdist()` - String-Distanz

### 2. `TestEvaluatorTextElements`
Tests für Text-Element-Extraktion:
- Perfekte Übereinstimmung
- Fuzzy-Matching mit kleinen Unterschieden
- Keine Übereinstimmung
- Extra/fehlende Elemente
- Leere Extraktion

### 3. `TestEvaluatorTableElements`
Tests für Tabellen-Extraktion und -Bewertung:
- Tabellen-Extraktion mit Jaccard-Similarity
- Tabellen-Inhalts-Genauigkeit (Row-Matching)
- Tabellen-Struktur-Genauigkeit (Tree-Edit-Distance)

### 4. `TestEvaluatorListElements`
Tests für Listen-Extraktion:
- Perfekte Übereinstimmung
- Teilweise Überlappung
- Keine Übereinstimmung

### 5. `TestEvaluatorCodeEquations`
Tests für Code- und Gleichungs-Extraktion:
- Code-Extraktion mit Fuzzy-Matching
- Gleichungs-Extraktion mit exaktem Matching

### 6. `TestEvaluatorHierarchy`
Tests für Dokumenten-Hierarchie-Bewertung:
- Root-Content-Beziehungen
- Header-Child-Beziehungen
- Multiple Headers
- Tabellen als Child-Elemente
- Listen als Child-Elemente

### test_adapter.py

Tests für die Adapter-Klasse:

### 1. `TestAdapterLatexFunctions`
Tests für LaTeX-Verarbeitung:
- `hasLatexContent()` - Erkennung von LaTeX-Patterns
- `normalizeEquation()` - Normalisierung von LaTeX-Gleichungen
- Entfernung von Delimitern, Tags und Spacing-Commands
- Vereinfachung von \left/\right Delimitern
- Unwrapping von Text-Styling-Commands

### 2. `TestAdapterListFunctions`
Tests für Listen-Verarbeitung:
- `flattenListItem()` - Flattening von verschachtelten Listen
- Unordered Lists (ul)
- Ordered Lists (ol) mit custom Start-Werten
- Gemischte verschachtelte Listen
- `_mergeConsecutiveLists()` - Zusammenführen aufeinanderfolgender Listen
- ID-Reassignment nach Merge

### 3. `TestAdapterMarkdownConversion`
Tests für Markdown-zu-HTML-Konvertierung:
- `markdownToHTML()` - Konvertierung mit MarkdownIt
- Headers, Listen, Tabellen, Code-Blöcke

### 4. `TestAdapterHTMLAdaptation`
Tests für HTML-zu-Struktur-Adaption:
- `adaptHTML()` - Hauptfunktion für Struktur-Extraktion
- Paragraphs, Headers, Tabellen, Listen, Code-Blöcke
- Tabellen mit colspan/rowspan
- Verschachtelte Listen
- Gleichungen mit $$ und \[\] Delimitern
- Sequentielle ID-Vergabe
- Ignorieren leerer Paragraphs

### 5. `TestAdapterIntegration`
Integrationstests für komplette Workflows:
- Markdown → HTML → Struktur Pipeline
- Komplexe Tabellen-Strukturen
- Gemischter Contentte
- Listen als Child-Elemente