"""Tests der lesenden Bankzugangsliste ``GET /api/bank-accesses`` (T-144).

Referenzierte Anforderungen:

- F-SYN-01/08: Die UI erkennt den PIN-Bedarf je Zugang vorab. Die Route liefert
  je Zugang ``store_pin`` und ``has_stored_pin`` sowie die IDs der aktiven
  FinTS-Konten (``account_ids``) und die Version.
- F-SYN-02: ``account_ids`` sind die per Sync erreichbaren Konten
  (``source='fints'``, nicht archiviert; F-KTO-06).
- N-SEC-01..03: Die Antwort traegt **keinen** PIN, **keine** Benutzerkennung und
  **keine** Dialogdaten; der Leckagescan prueft das.

Es gibt keine echten Bankzugriffe (D8): Nur die Datenbank wird gelesen. Die
IBANs sind gueltige, aber frei erfundene Testwerte; PIN/TAN-Marker sind keine
echten Geheimnisse.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from finue.config import Settings
from finue.main import create_app
from finue.services.pin_crypto import create_dev_key_file

# Offensichtliche, erfundene Testmuster - keine echten Geheimnisse (D8).
PIN_MARKER = "PIN-GEHEIM-0815"
TAN_MARKER = "TAN-GEHEIM-4711"
LOGIN_MARKER = "LOGIN-TESTKZ-0001"
BLZ = "10000000"

# Erwartete Feldmenge der Liste (DoD T-144).
EXPECTED_FIELDS = {
    "id",
    "name",
    "bank_id",
    "bank_name",
    "blz",
    "store_pin",
    "has_stored_pin",
    "account_ids",
    "version",
}


def _valid_iban(country: str, bban: str) -> str:
    """Erzeugt eine IBAN mit gueltiger Pruefziffer aus frei erfundener BBAN (D8)."""

    rearranged = bban + country + "00"
    digits = "".join(str(ord(char) - 55) if char.isalpha() else char for char in rearranged)
    check = 98 - (int(digits) % 97)
    return f"{country}{check:02d}{bban}"


VALID_IBAN_GIRO = _valid_iban("DE", "500105170123456789")
VALID_IBAN_CARD = _valid_iban("DE", "100500000987654321")


def _make_app(tmp_path: Path, *, name: str = "bank_access_list") -> FastAPI:
    """App mit eigener Datenbank und Schluesseldatei (store_pin=true moeglich)."""

    key_file = create_dev_key_file(tmp_path / f"{name}-key")
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{(tmp_path / (name + '.db')).as_posix()}",
        data_dir=tmp_path,
        key_file=key_file,
    )
    return create_app(settings, clock=None, sync_client_factory=None)


def _create_access(
    client: TestClient,
    *,
    store_pin: bool,
    pin: str | None,
    long_name: str = "Erfundene Testbank",
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "blz": BLZ,
        "login_name": LOGIN_MARKER,
        "store_pin": store_pin,
        "bank_name": long_name,
    }
    if pin is not None:
        body["pin"] = pin
    response = client.post("/api/bank-accesses", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def _create_fints_accounts(client: TestClient, access_id: int, ibans: tuple[str, ...]) -> list[dict[str, Any]]:
    response = client.post(
        f"/api/bank-accesses/{access_id}/accounts",
        json={"accounts": [{"iban": iban, "name": f"Konto {index}"} for index, iban in enumerate(ibans)]},
    )
    assert response.status_code == 200, response.text
    created: list[dict[str, Any]] = response.json()["created"]
    return created


def _list_items(client: TestClient, **params: Any) -> dict[str, Any]:
    response = client.get("/api/bank-accesses", params=params)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


# -- Felder und PIN-Kennzeichen ----------------------------------------------------


def test_liste_liefert_die_geforderten_felder(tmp_path: Path) -> None:
    """Die Liste traegt genau die DoD-Felder je Zugang (F-SYN-01/08)."""

    app = _make_app(tmp_path)
    with TestClient(app) as client:
        access = _create_access(client, store_pin=True, pin=PIN_MARKER)
        accounts = _create_fints_accounts(client, access["id"], (VALID_IBAN_GIRO, VALID_IBAN_CARD))

        body = _list_items(client)

    assert len(body["items"]) == 1
    item = body["items"][0]
    assert set(item.keys()) == EXPECTED_FIELDS
    assert item["id"] == access["id"]
    assert item["name"] == "Erfundene Testbank"
    assert item["bank_name"] == "Erfundene Testbank"
    assert item["blz"] == BLZ
    assert item["bank_id"] == access["bank_id"]
    assert item["version"] == access["version"]
    assert item["account_ids"] == sorted(account["id"] for account in accounts)


def test_store_pin_false_und_true_kennzeichen(tmp_path: Path) -> None:
    """store_pin und has_stored_pin spiegeln den PIN-Bedarf je Zugang (F-SYN-08)."""

    app = _make_app(tmp_path)
    with TestClient(app) as client:
        stored = _create_access(client, store_pin=True, pin=PIN_MARKER)
        interactive = _create_access(client, store_pin=False, pin=None)
        items = {item["id"]: item for item in _list_items(client)["items"]}

    assert items[stored["id"]]["store_pin"] is True
    assert items[stored["id"]]["has_stored_pin"] is True
    assert items[interactive["id"]]["store_pin"] is False
    assert items[interactive["id"]]["has_stored_pin"] is False


def test_account_ids_nur_aktive_fints_konten(tmp_path: Path) -> None:
    """account_ids fuehren nur aktive FinTS-Konten, keine archivierten/Datei-Konten (F-SYN-02, F-KTO-06)."""

    app = _make_app(tmp_path)
    with TestClient(app) as client:
        access = _create_access(client, store_pin=False, pin=None)
        accounts = _create_fints_accounts(client, access["id"], (VALID_IBAN_GIRO, VALID_IBAN_CARD))

        # Ein FinTS-Konto archivieren (F-KTO-06): es verschwindet aus account_ids.
        archived = client.post(
            f"/api/accounts/{accounts[1]['id']}/archive",
            json={"version": accounts[1]["version"]},
        )
        assert archived.status_code == 200, archived.text

        # Ein Datei-Konto (source='datei', ohne Bankzugang) darf nie erscheinen.
        offline = client.post("/api/accounts", json={"name": "Erfundenes Offline-Konto"})
        assert offline.status_code == 201, offline.text

        item = _list_items(client)["items"][0]

    assert item["account_ids"] == [accounts[0]["id"]]


def test_leckagescan_ohne_pin_tan_und_benutzerkennung(tmp_path: Path) -> None:
    """N-SEC-01..03: PIN, TAN und Benutzerkennung erscheinen nicht in der Antwort."""

    app = _make_app(tmp_path)
    with TestClient(app) as client:
        access = _create_access(client, store_pin=True, pin=PIN_MARKER)
        _create_fints_accounts(client, access["id"], (VALID_IBAN_GIRO,))
        response = client.get("/api/bank-accesses")
        assert response.status_code == 200, response.text

    text = response.text
    assert PIN_MARKER not in text
    assert TAN_MARKER not in text
    assert LOGIN_MARKER not in text
    assert "login_name" not in text
    assert "pin_encrypted" not in text
    # Die Feldnamen tragen nur Kennzeichen, nie Werte.
    item = response.json()["items"][0]
    assert item["has_stored_pin"] is True
    assert not isinstance(item["store_pin"], str)


# -- Paginierung (F-MCP-11) --------------------------------------------------------


def test_limit_und_cursor(tmp_path: Path) -> None:
    """Die Liste ist paginiert: limit schneidet, der Cursor blaettert weiter (F-MCP-11)."""

    app = _make_app(tmp_path)
    with TestClient(app) as client:
        first = _create_access(client, store_pin=False, pin=None, long_name="Bank Eins")
        second = _create_access(client, store_pin=False, pin=None, long_name="Bank Zwei")
        third = _create_access(client, store_pin=False, pin=None, long_name="Bank Drei")

        page1 = _list_items(client, limit=2)
        assert page1["next_cursor"] is not None
        page2 = _list_items(client, limit=2, cursor=page1["next_cursor"])

    assert [item["id"] for item in page1["items"]] == [first["id"], second["id"]]
    assert [item["id"] for item in page2["items"]] == [third["id"]]
    assert page2["next_cursor"] is None
