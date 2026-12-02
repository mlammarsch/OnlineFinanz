# T-157 Nachbesserung: Touch-Mindesthoehe des Referenz-Eingabefelds (F-MOB-02)

Verifier-Befund (einziger offener Punkt): das Eingabefeld der externen Referenz in
`frontend/src/features/detail/ExternalRefEditor.tsx` trug nur `min-h-10` (40 px)
und damit im Touch-Modus eine Trefferflaeche unter F-MOB-02 (mindestens 48 x 48 px).
Das Notizfeld (`NoteEditor.tsx`) war mit `min-h-20` unauffaellig; alle uebrigen
Textfelder der App fuehren `touch:min-h-12` (48 px). Der Zustand der Buchung in
`TransactionDetail.tsx` traegt bereits `touch:min-h-12`.

## Aenderung (nur diese Datei)

`frontend/src/features/detail/ExternalRefEditor.tsx`, Zeile 128 - Klasse
`touch:min-h-12` am `<input>` ergaenzt:

```diff
-          className={`min-h-10 w-full rounded-control border border-line bg-surface-1 px-3 text-input text-text-primary ${focusRing}`}
+          className={`min-h-10 w-full rounded-control border border-line bg-surface-1 px-3 text-input text-text-primary touch:min-h-12 ${focusRing}`}
```

Desktop bleibt bei 40 px (`min-h-10`); nur bei `pointer: coarse` greift die
Mindesthoehe von 48 px. Kein Token neu, keine Farbe/Radius/Abstand fest
eingetragen (F-DES-09).

## Verifikation (2026-12-01)

| Befehl | Ergebnis |
|---|---|
| `python scripts/validate.py frontend` | bestanden (lint, typecheck, Vitest, build) |
| `uv run pytest tests/e2e/m6/test_detail_conflict.py -m e2e -q` | 5 passed, 1 warning (30.86 s) |
| `uv run pytest "tests/e2e/test_detail_pane.py::test_konflikt_409_oeffnet_dialog_und_haelt_eingabe_f_con_02" -m e2e -q` | 1 passed, 1 warning (6.22 s) |

Die M5-Datei `tests/e2e/test_detail_pane.py` wurde nicht geaendert; der betroffene
Konflikttest lief als Regression mit.
