"""Tests der Bankfehler-Mapping-API (T-164).

Referenziert F-SYN-05 (Bankcode -> Klartext, unbekannte Codes zeigen den
Originaltext), F-SYN-06 (wiederholbare Codes wirken aus der Pflege), F-SYN-09
(Pflege in der UI: Code, optionale BLZ, Klartext, Handlungsempfehlung,
wiederholbar, Standardkennzeichnung, Reset ohne Verlust eigener Eintraege,
eigene Eintraege haben Vorrang) sowie F-CON-01/F-CON-02 (Versionspruefung, 409
mit aktuellem Stand) und N-SEC-02 (keine Geheimnisse in Antwort oder Ereignis).
Alle Daten sind erfunden; es gibt keine echten Bankzugriffe (D8).
"""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from finue.services.bank_error_defaults import DEFAULT_BANK_ERRORS, DefaultBankError, seed_defaults
from finue.services.bank_errors import resolve_error

#: Felder des Mapping-DTO; mehr darf nicht nach aussen gelangen (N-SEC-02).
_VIEW_FIELDS = {
    "id",
    "code",
    "blz",
    "message",
    "recommendation",
    "retryable",
    "is_default",
    "modified",
    "version",
}


def _seed(client: TestClient) -> None:
    """Laedt die mitgelieferten Standardeintraege in die Test-Datenbank (F-SYN-09)."""

    with client.app.state.session_factory() as session:
        seed_defaults(session)


def _session(client: TestClient) -> Session:
    """Oeffnet eine Session auf derselben Datenbank wie die Test-App."""

    session: Session = client.app.state.session_factory()
    return session


def _default(code: str) -> DefaultBankError:
    """Liefert den mitgelieferten Standard zu einem Code."""

    matches = [entry for entry in DEFAULT_BANK_ERRORS if entry.code == code]
    assert len(matches) == 1
    return matches[0]


def _create(client: TestClient, **overrides: object) -> dict[str, object]:
    """Legt einen eigenen Eintrag ueber die API an (F-SYN-09)."""

    payload: dict[str, object] = {
        "code": "CUSTOM",
        "blz": "10010010",
        "message": "Eigener Klartext",
        "recommendation": "Eigene Empfehlung",
    }
    payload.update(overrides)
    response = client.post("/api/bank-errors", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _entry_id(client: TestClient, code: str) -> int:
    """Liest die ID des ersten Eintrags zu einem Code aus der Liste."""

    items = client.get("/api/bank-errors", params={"code": code}).json()["items"]
    assert items, f"Kein Eintrag fuer {code}"
    return int(items[0]["id"])


# --------------------------------------------------------------- CRUD und Liste


def test_startup_seed_liefert_defaults(client: TestClient) -> None:
    """F-SYN-09: der App-Start seedet die Standardeintraege, ohne 404."""

    response = client.get("/api/bank-errors")
    assert response.status_code == 200
    items = response.json()["items"]
    codes = {item["code"] for item in items}
    assert {"9800", "9010", "3938"} <= codes
    assert all(item["is_default"] is True for item in items)


def test_startup_seed_ist_idempotent_ueber_create_app(tmp_path: Path) -> None:
    """F-SYN-09: zwei App-Starts auf derselben DB erzeugen keine Duplikate."""

    from finue.config import Settings
    from finue.main import create_app

    settings = Settings(database_url=f"sqlite:///{(tmp_path / 'startup.db').as_posix()}", data_dir=tmp_path)

    with TestClient(create_app(settings)) as first:
        items = first.get("/api/bank-errors", params={"limit": 200}).json()["items"]
    assert {"9800", "9010"} <= {item["code"] for item in items}
    assert len({(item["code"], item["blz"]) for item in items}) == len(items)

    with TestClient(create_app(settings)) as second:
        again = second.get("/api/bank-errors", params={"limit": 200}).json()["items"]

    assert len(again) == len(items)
    assert len({(item["code"], item["blz"]) for item in again}) == len(again)


def test_anlegen_auflisten_und_filter(client: TestClient) -> None:
    """F-SYN-09: eigene Eintraege werden angelegt, mit ``code``/``blz`` gefiltert."""

    created = _create(client, code="CUSTOM", blz="10010010", retryable=True)

    assert set(created) == _VIEW_FIELDS
    assert created["code"] == "CUSTOM"
    assert created["blz"] == "10010010"
    assert created["is_default"] is False
    assert created["modified"] is False
    assert created["retryable"] is True
    assert created["version"] == 1

    listed = client.get("/api/bank-errors", params={"code": "CUSTOM"}).json()["items"]
    assert [item["id"] for item in listed] == [created["id"]]

    by_blz = client.get("/api/bank-errors", params={"blz": "10010010"}).json()["items"]
    assert [item["id"] for item in by_blz] == [created["id"]]

    none = client.get("/api/bank-errors", params={"code": "CUSTOM", "blz": "99999999"}).json()
    assert none["items"] == []


def test_anlegen_ohne_blz_ist_allgemein(client: TestClient) -> None:
    """F-SYN-09: ohne BLZ gilt der Eintrag bankuebergreifend (blz bleibt null)."""

    created = _create(client, code="GENERAL", blz=None)
    assert created["blz"] is None

    # Ein leerer blz-Filter selektiert die allgemeinen Eintraege.
    general = client.get("/api/bank-errors", params={"blz": ""}).json()["items"]
    assert created["id"] in [item["id"] for item in general]


def test_patch_mit_versionspruefung(client: TestClient) -> None:
    """F-CON-02: PATCH prueft die Version und liefert 409 mit aktuellem Stand."""

    created = _create(client)
    error_id = created["id"]

    updated = client.patch(
        f"/api/bank-errors/{error_id}",
        json={"version": 1, "message": "Neuer Klartext", "retryable": True},
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["message"] == "Neuer Klartext"
    assert body["retryable"] is True
    assert body["version"] == 2

    conflict = client.patch(f"/api/bank-errors/{error_id}", json={"version": 1, "message": "Zu spaet"})
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "conflict"
    assert conflict.json()["current"]["version"] == 2
    assert conflict.json()["current"]["message"] == "Neuer Klartext"


def test_patch_standard_code_und_blz_gesperrt(client: TestClient) -> None:
    """F-SYN-09: bei Standardeintraegen sind code/blz gesperrt, damit Reset wirkt."""

    error_id = _entry_id(client, "9800")

    other_blz = client.patch(f"/api/bank-errors/{error_id}", json={"version": 1, "blz": "10010010"})
    assert other_blz.status_code == 422
    assert other_blz.json()["code"] == "domain_error"
    assert "Code und BLZ" in other_blz.json()["message"]

    other_code = client.patch(f"/api/bank-errors/{error_id}", json={"version": 1, "code": "9801"})
    assert other_code.status_code == 422

    # Der Standard bleibt unveraendert und zuruecksetzbar.
    assert client.post(f"/api/bank-errors/{error_id}/reset").status_code == 200


def test_patch_standard_text_bleibt_editierbar(client: TestClient) -> None:
    """F-SYN-09/F-SYN-06: Klartext, Empfehlung und wiederholbar sind editierbar."""

    error_id = _entry_id(client, "9800")

    changed = client.patch(
        f"/api/bank-errors/{error_id}",
        json={"version": 1, "message": "Neuer Klartext", "recommendation": "Neu", "retryable": False},
    )
    assert changed.status_code == 200
    body = changed.json()
    assert body["message"] == "Neuer Klartext"
    assert body["code"] == "9800"
    assert body["blz"] is None
    assert body["modified"] is True
    assert body["retryable"] is False


def test_delete_nur_eigene_eintraege(client: TestClient) -> None:
    """F-SYN-09: eigene Eintraege sind loeschbar; die Liste ist danach leer."""

    created = _create(client, code="DELETE-ME")
    response = client.delete(f"/api/bank-errors/{created['id']}", params={"version": 1})
    assert response.status_code == 204
    assert client.get("/api/bank-errors", params={"code": "DELETE-ME"}).json()["items"] == []


def test_delete_versionskonflikt(client: TestClient) -> None:
    """F-CON-02: Loeschen mit veralteter Version liefert 409 mit Stand."""

    created = _create(client, code="DELETE-CONFLICT")
    client.patch(f"/api/bank-errors/{created['id']}", json={"version": 1, "message": "v2"})

    response = client.delete(f"/api/bank-errors/{created['id']}", params={"version": 1})

    assert response.status_code == 409
    assert response.json()["current"]["version"] == 2


def test_scope_konflikt_409(client: TestClient) -> None:
    """F-SYN-09: ein belegter Scope (code+blz) liefert 409 im Klartext mit Stand."""

    _seed(client)
    response = client.post(
        "/api/bank-errors",
        json={"code": "9800", "blz": None, "message": "Doppelt", "recommendation": "Doppelt"},
    )

    assert response.status_code == 409
    body = response.json()
    assert body["code"] == "conflict"
    assert "existiert bereits" in body["message"]
    assert body["current"]["code"] == "9800"
    assert body["current"]["is_default"] is True


def test_scope_konflikt_beim_umhaengen(client: TestClient) -> None:
    """F-SYN-09: ein PATCH auf einen belegten Scope wird als 409 abgewiesen."""

    first = _create(client, code="SCOPE", blz="10010010")
    second = _create(client, code="SCOPE", blz="20020020")

    response = client.patch(f"/api/bank-errors/{second['id']}", json={"version": 1, "blz": "10010010"})

    assert response.status_code == 409
    assert response.json()["current"]["id"] == first["id"]


def test_unbekannte_id_404(client: TestClient) -> None:
    """F-CON-02: unbekannte IDs liefern in allen schreibenden Routen 404."""

    assert client.patch("/api/bank-errors/9999", json={"version": 1, "message": "x"}).status_code == 404
    assert client.delete("/api/bank-errors/9999", params={"version": 1}).status_code == 404
    assert client.post("/api/bank-errors/9999/reset").status_code == 404


def test_paginierung(client: TestClient) -> None:
    """F-MCP-11: die Liste begrenzt mit ``limit`` und liefert einen Cursor."""

    for index in range(3):
        _create(client, code=f"PAGE-{index}")

    first = client.get("/api/bank-errors", params={"limit": 2}).json()
    assert len(first["items"]) == 2
    assert first["next_cursor"] is not None

    assert client.get("/api/bank-errors", params={"limit": 0}).status_code == 422


# ------------------------------------------------------------- Standard/Reset


def test_reset_setzt_standard_zurueck(client: TestClient) -> None:
    """F-SYN-09: Reset stellt Text/Empfehlung/wiederholbar des Standards wieder her."""

    _seed(client)
    error_id = _entry_id(client, "9800")

    changed = client.patch(
        f"/api/bank-errors/{error_id}",
        json={"version": 1, "message": "Vom Nutzer geaendert", "retryable": False},
    )
    assert changed.status_code == 200
    assert changed.json()["modified"] is True
    assert changed.json()["retryable"] is False

    reset = client.post(f"/api/bank-errors/{error_id}/reset")
    assert reset.status_code == 200
    body = reset.json()
    shipped = _default("9800")
    assert body["message"] == shipped.message
    assert body["recommendation"] == shipped.recommendation
    assert body["retryable"] is True
    assert body["modified"] is False
    assert body["version"] == 3


def test_reset_verweigert_eigene_eintraege(client: TestClient) -> None:
    """F-SYN-09: eigene Eintraege sind nicht zuruecksetzbar (422 Klartext)."""

    created = _create(client, code="OWN-RESET")
    response = client.post(f"/api/bank-errors/{created['id']}/reset")

    assert response.status_code == 422
    assert response.json()["code"] == "domain_error"
    assert response.json()["message"] == "Standardeintraege lassen sich nur zuruecksetzen."


def test_delete_verweigert_standardeintrag(client: TestClient) -> None:
    """F-SYN-09: Standardeintraege liefern beim Loeschen 422 im Klartext."""

    _seed(client)
    error_id = _entry_id(client, "9800")

    response = client.delete(f"/api/bank-errors/{error_id}", params={"version": 1})

    assert response.status_code == 422
    assert response.json()["message"] == "Standardeintraege lassen sich nur zuruecksetzen."
    # Der Standard bleibt erhalten.
    assert client.get("/api/bank-errors", params={"code": "9800"}).json()["items"]


# ------------------------------------------------ Vorrang und Wiederholbarkeit


def test_eigener_eintrag_hat_vorrang(client: TestClient) -> None:
    """F-SYN-09: eigener BLZ-Eintrag schlaegt den allgemeinen Standard (resolve_error)."""

    _seed(client)
    own = _create(client, code="9800", blz="10010010", message="Eigener BLZ-Klartext", retryable=False)

    with _session(client) as session:
        specific = resolve_error(session, "9800", "10010010", "Original")
        other = resolve_error(session, "9800", "20020020", "Original")

    assert specific.source == "eigen"
    assert specific.message == own["message"]
    assert other.source == "default"
    assert other.message == _default("9800").message


def test_blz_spezifisch_vor_allgemein(client: TestClient) -> None:
    """F-SYN-09: innerhalb eigener Eintraege gewinnt die BLZ-Bindung."""

    general = _create(client, code="ORDER", blz=None, message="Allgemein")
    specific = _create(client, code="ORDER", blz="10010010", message="Nur BLZ")

    with _session(client) as session:
        hit = resolve_error(session, "ORDER", "10010010", "Original")
        fallback = resolve_error(session, "ORDER", "20020020", "Original")

    assert hit.message == specific["message"]
    assert fallback.message == general["message"]


def test_wiederholbarkeit_wirkt_aus_der_pflege(client: TestClient) -> None:
    """F-SYN-06/F-SYN-09: 'wiederholbar' wirkt in resolve_error; Reset nimmt es zurueck."""

    _seed(client)
    error_id = _entry_id(client, "9010")

    with _session(client) as session:
        assert resolve_error(session, "9010", None, "Original").retryable is True

    client.patch(f"/api/bank-errors/{error_id}", json={"version": 1, "retryable": False})
    with _session(client) as session:
        assert resolve_error(session, "9010", None, "Original").retryable is False

    # Ein eigener Eintrag mit Wiederholbarkeit schlaegt ebenfalls durch.
    own = _create(client, code="RETRY-ME", blz=None, retryable=True)
    with _session(client) as session:
        assert resolve_error(session, "RETRY-ME", None, "Original").retryable is True

    client.post(f"/api/bank-errors/{error_id}/reset")
    with _session(client) as session:
        assert resolve_error(session, "9010", None, "Original").retryable is True
    assert own["retryable"] is True


# --------------------------------------------------------- Ereignis und Leckage


def test_ereignis_bank_error_changed_nur_ids(client: TestClient) -> None:
    """F-CON-04/N-SEC-02: jede Aenderung meldet ``bank_error.changed`` mit nur der ID."""

    events: list[object] = []
    client.app.state.services.event_bus.subscribe(events.append)

    created = _create(client, code="EVENT")
    error_id = created["id"]
    client.patch(f"/api/bank-errors/{error_id}", json={"version": 1, "message": "neu"})
    client.delete(f"/api/bank-errors/{error_id}", params={"version": 2})
    _seed(client)
    default_id = _entry_id(client, "9800")
    client.post(f"/api/bank-errors/{default_id}/reset")

    relevant = [event for event in events if getattr(event, "type", None) == "bank_error.changed"]
    assert len(relevant) == 4
    for event in relevant:
        ids = getattr(event, "ids")
        assert len(ids) == 1
        assert ids[0][0] == "bank_error"
    assert relevant[0].get("bank_error") == error_id
    assert relevant[-1].get("bank_error") == default_id


def test_antwort_enthaelt_keine_zugangsdaten(client: TestClient) -> None:
    """N-SEC-01..03: Antwort und Fehler tragen nur die Mapping-Felder, keine Zugangsdaten."""

    created = _create(client, code="LEAK", message="FANTASIE-KLARTEXT")
    assert set(created) == _VIEW_FIELDS

    forbidden = {"pin", "tan", "login", "password", "benutzerkennung", "kennwort"}
    assert not (set(created) & forbidden)

    # Auch der Scope-Konflikt liefert kein Geheimnis, nur den Stand.
    _seed(client)
    conflict = client.post(
        "/api/bank-errors",
        json={"code": "9800", "message": "x", "recommendation": "y"},
    )
    assert conflict.status_code == 409
    assert not (set(conflict.json().get("current", {})) & forbidden)


def test_api_schicht_ohne_rohes_sql() -> None:
    """N-DB-01: die API-Schicht nutzt keine rohen SQL-Statements."""

    source = (Path(__file__).resolve().parents[2] / "backend/finue/api/bank_errors.py").read_text(encoding="utf-8")
    lowered = source.lower()
    assert "session.execute" not in lowered
    assert ".execute(" not in lowered
