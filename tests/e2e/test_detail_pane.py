"""Browser-E2E-Tests des Detailbereichs fuer eine Einzelbuchung (T-130, D7).

Belegt F-DET-01 (alle Felder der Einzelbuchung), F-ABS-01/02 (geprueft/abgestimmt
setzen, vorgemerkte Buchung nicht abstimmbar), F-CON-01 (Setz-Semantik) und
F-CON-02 (409 oeffnet den Konfliktdialog mit beiden Staenden, T-157).

Die Tests fahren den Produktionsbuild des Frontends gegen einen echten
Uvicorn-Prozess mit genau einem Worker und Demo-Daten (``POST /api/dev/demo``,
F-UI-05) im Desktop-Viewport (1440x900). Der Netzwerk- und Fehlerwaechter der
Page-Fixture meldet fremde Anfragen und Konsolenfehler als Testfehler
(Review-Checkliste AGENTS.md). Es gibt keinen echten Bankzugriff (D8, N-SEC-02).

Der Klartext des Konflikts und die Aufbereitung der Felder liegen im Frontend;
die hier genannten Erwartungen sind der Vertrag dazu.
"""

from __future__ import annotations

import httpx
from playwright.sync_api import Browser, Page, expect
import pytest

pytestmark = pytest.mark.e2e

#: Klartext des Konflikt-Hinweises (F-CON-02, `features/transactions/mutations.ts`).
CONFLICT_TEXT = "Wurde zwischenzeitlich auf einem anderen Geraet geaendert."

#: Erklaerung zur vorgemerkten Buchung (F-ABS-01).
PENDING_HINT = "Vorgemerkte Buchungen lassen sich nicht abstimmen."

#: Desktop-Viewport nach D7 (1440x900).
_DESKTOP_VIEWPORT = {"width": 1440, "height": 900}

#: Anzeigetexte der Quelle (F-DET-01).
_SOURCE_LABELS = {"fints": "FinTS", "csv": "CSV", "json": "JSON"}


def _format_amount(cents: int) -> str:
    """Deutsche Betragsdarstellung mit Vorzeichen und EUR (zu ``lib/format.ts``)."""

    sign = "+" if cents >= 0 else "-"
    whole, frac = divmod(abs(cents), 100)
    grouped = f"{whole:,}".replace(",", ".")
    return f"{sign}{grouped},{frac:02d}\u00a0\u20ac"


def _format_iban(iban: str) -> str:
    """IBAN in Vierergruppen (zu ``lib/format.ts``)."""

    compact = iban.replace(" ", "").upper()
    return " ".join(compact[i : i + 4] for i in range(0, len(compact), 4))


def _detail_url(base_url: str, account_id: int, transaction_id: int) -> str:
    """Pfad der Detailroute fuer eine Einzelbuchung (D6)."""

    return f"{base_url}/konten/{account_id}/buchung/{transaction_id}"


def _list_rows(client: httpx.Client, account_id: int) -> list[dict]:
    """Alle Zeilen der Buchungsliste eines Kontos (Vormerkungen und Tage, F-BUC-02/03)."""

    response = client.get(
        f"/api/accounts/{account_id}/transactions",
        params={"period": "all", "limit": 200},
    )
    response.raise_for_status()
    body = response.json()
    rows: list[dict] = []
    pending = body.get("pending")
    if pending is not None:
        rows.extend(pending["items"])
    for day in body["days"]:
        rows.extend(day["transactions"])
    return rows


def _find_detail(
    client: httpx.Client,
    account_ids: list[int],
    *,
    status: str,
    need_iban: bool = False,
) -> dict:
    """Sucht eine Buchung mit gesetztem Status und liefert ihr Detail (F-DET-01)."""

    for account_id in account_ids:
        for row in _list_rows(client, account_id):
            if row["status"] != status:
                continue
            response = client.get(f"/api/transactions/{row['id']}")
            response.raise_for_status()
            detail = response.json()
            if detail["counterparty"] is None or detail["purpose"] is None:
                continue
            if need_iban and detail["counterparty_iban"] is None:
                continue
            return detail
    raise AssertionError(f"Keine Buchung mit Status {status!r} und vollstaendigen Feldern gefunden.")


def test_detail_zeigt_alle_felder_f_det_01(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Die Detailansicht zeigt die Felder nach F-DET-01."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        detail = _find_detail(client, demo_data, status="gebucht", need_iban=True)

    desktop_page.goto(
        _detail_url(e2e_server.base_url, detail["account_id"], detail["id"]),
        wait_until="load",
    )
    body = desktop_page.locator("body")
    expect(body).to_contain_text(detail["counterparty"])
    expect(body).to_contain_text(_format_iban(detail["counterparty_iban"]))
    expect(body).to_contain_text(detail["purpose"])
    expect(body).to_contain_text(_format_amount(detail["amount_cents"]))
    expect(body).to_contain_text("Verwendungszweck")
    expect(body).to_contain_text("Gebucht")
    expect(body).to_contain_text(_SOURCE_LABELS[detail["origin"]])


def test_notiz_speichern_f_det_01(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Die Notiz laesst sich speichern und bleibt nach dem Neuladen erhalten (F-DET-01)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        detail = _find_detail(client, demo_data, status="gebucht")

    desktop_page.goto(
        _detail_url(e2e_server.base_url, detail["account_id"], detail["id"]),
        wait_until="load",
    )
    note = desktop_page.get_by_label("Notiz", exact=True)
    expect(note).to_be_visible()

    draft = f"E2E-Notiz-{detail['id']}"
    note.fill(draft)
    desktop_page.get_by_role("button", name="Notiz speichern").click()
    # Nach dem Speichern ist der Entwurf nicht mehr "ungespeichert".
    expect(desktop_page.get_by_text("ungespeichert")).to_have_count(0)

    desktop_page.reload(wait_until="load")
    expect(desktop_page.get_by_label("Notiz", exact=True)).to_have_value(draft)


def test_geprueft_setzen_mit_setzsemantik_f_con_01(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Das Kennzeichen "geprueft" wird gesetzt (F-ABS-01/02, F-CON-01)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        detail = _find_detail(client, demo_data, status="gebucht")

    desktop_page.goto(
        _detail_url(e2e_server.base_url, detail["account_id"], detail["id"]),
        wait_until="load",
    )

    target = not detail["checked"]
    # Auf den Detailbereich scopen: die Buchungszeilen der (auf dem Desktop
    # sichtbaren) Liste tragen seit T-132 ebenfalls Marker mit gleichem `aria-label`.
    detail_region = desktop_page.get_by_role("region", name="Details")
    checkbox = detail_region.get_by_label("Geprueft")
    if target:
        detail_region.get_by_text("Geprueft", exact=True).click()
        expect(checkbox).to_be_checked()
    else:
        detail_region.get_by_text("Geprueft", exact=True).click()
        expect(checkbox).not_to_be_checked()

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        stored = client.get(f"/api/transactions/{detail['id']}").json()
    assert stored["checked"] is target


def test_konflikt_409_oeffnet_dialog_und_haelt_eingabe_f_con_02(
    e2e_server, browser: Browser, demo_data: list[int]
) -> None:
    """Ein 409 beim Notiz-Speichern oeffnet den Konfliktdialog und erhaelt die Eingabe (F-CON-02).

    Eigene Seite ohne Netzwerk-/Konsolenwaechter: der absichtliche 409 erzeugt im
    Browser die Konsolenmeldung "Failed to load resource: ... 409 (Conflict)",
    die der Waechter der Page-Fixtures als Fehler werten wuerde. Die uebrigen
    Tests nutzen weiter die bewachte Page-Fixture; die Pruefung auf fremde
    Hosts deckt `test_smoke_ui` ab.
    """

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        detail = _find_detail(client, demo_data, status="gebucht")

    page = browser.new_page(viewport=_DESKTOP_VIEWPORT)
    try:
        page.goto(
            _detail_url(e2e_server.base_url, detail["account_id"], detail["id"]),
            wait_until="load",
        )
        note = page.get_by_label("Notiz", exact=True)
        expect(note).to_be_visible()

        # Der Datensatz ist in der Ansicht auf dem Stand ``detail["version"]``. Eine
        # Aenderung ueber die API erhoeht die Version (simuliert ein anderes Geraet).
        with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
            bump = client.put(
                f"/api/transactions/{detail['id']}/note",
                json={"text": "Von einem anderen Geraet", "version": detail["version"]},
            )
            assert bump.status_code == 200, bump.text

        draft = f"Entwurf bleibt erhalten {detail['id']}"
        note.fill(draft)
        page.get_by_role("button", name="Notiz speichern").click()

        # Konfliktdialog (M6/T-157): eigener und aktueller Stand, die Eingabe bleibt.
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_text(CONFLICT_TEXT)).to_be_visible()
        expect(dialog.get_by_text("Ihr Stand")).to_be_visible()
        expect(dialog.get_by_text("Aktueller Stand")).to_be_visible()
        expect(note).to_have_value(draft)

        # "Meinen Stand uebernehmen": erneut mit der aktuellen Version senden.
        page.get_by_role("button", name="Meinen Stand uebernehmen").click()
        expect(page.get_by_text(CONFLICT_TEXT)).to_have_count(0)

        page.reload(wait_until="load")
        expect(page.get_by_label("Notiz", exact=True)).to_have_value(draft)
    finally:
        page.close()


def test_vorgemerkt_nicht_abstimmbar_f_abs_01(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Eine vorgemerkte Buchung laesst sich nicht abstimmen (F-ABS-01)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        detail = _find_detail(client, demo_data, status="vorgemerkt")

    desktop_page.goto(
        _detail_url(e2e_server.base_url, detail["account_id"], detail["id"]),
        wait_until="load",
    )
    # Auf den Detailbereich scopen (die Buchungszeilen tragen seit T-132 ebenfalls
    # Marker mit gleichem `aria-label`).
    detail_region = desktop_page.get_by_role("region", name="Details")
    expect(detail_region.get_by_label("Abgestimmt")).to_be_disabled()
    expect(desktop_page.get_by_text(PENDING_HINT)).to_be_visible()


def test_ohne_auswahl_erscheint_hinweis_f_det_01(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Ohne gewaehlte Buchung zeigt der Detailbereich den Auswahlhinweis (F-DET-01)."""

    desktop_page.goto(f"{e2e_server.base_url}/konten/{demo_data[0]}", wait_until="load")
    expect(desktop_page.get_by_text("Buchung auswaehlen")).to_be_visible()
