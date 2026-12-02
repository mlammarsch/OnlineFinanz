"""Tests fuer den einmaligen Web-Abruf des Bank-Icons (T-166).

Referenziert F-KTO-08 (Web-Abruf nur auf Aktion, Reihenfolge Link-rel dann
``/favicon.ico``, gleicher Host), F-KTO-10 (Website in den Stammdaten), F-KTO-11
(Bildpipeline, SVG abgelehnt, 128 x 128 PNG), F-CON-02 (Versionspruefung, 409)
und N-SEC-05 (nur zur Bank-Website, keine privaten Adressen). Alle Netzfälle
laufen ueber einen gemockten Transport; ``socket`` ist im Test gesperrt, es
findet kein echter Abruf statt. Die Bilder werden im Test erzeugt (D8).
"""

from __future__ import annotations

import socket
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from finue.services import bank_icon_fetch
from finue.services.bank_icon_fetch import (
    FetchRequest,
    FetchResponse,
    StdlibHttpsTransport,
    is_public_ip,
)
from finue.services.icons import IconTypeInvalid

PNG = None  # wird unten gesetzt
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>'
PUBLIC_IP = "93.184.216.34"


def _image_bytes(image_format: str, size: tuple[int, int] = (64, 64)) -> bytes:
    """Erzeugt ein erfundenes Testbild (D8)."""

    mode = "RGB" if image_format == "JPEG" else "RGBA"
    color: tuple[int, ...] = (10, 120, 200) if mode == "RGB" else (10, 120, 200, 255)
    buffer = BytesIO()
    Image.new(mode, size, color).save(buffer, format=image_format)
    return buffer.getvalue()


PNG = _image_bytes("PNG")
ICO = _image_bytes("ICO", (48, 48))


@pytest.fixture(autouse=True)
def _block_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sperrt das Netzwerk global; Tests liefern Transport und Aufloesung selbst."""

    def _blocked(*args: object, **kwargs: object) -> None:
        raise AssertionError("Netzwerkzugriff im Test ist gesperrt.")

    monkeypatch.setattr(socket, "getaddrinfo", _blocked)
    monkeypatch.setattr(socket, "create_connection", _blocked)


def _public_resolver(host: str) -> tuple[str, ...]:
    """Aufloesung eines oeffentlichen Hosts (Testdouble)."""

    return (PUBLIC_IP,)


class FakeTransport:
    """Gemockter Transport: liefert je Pfad eine Antwort oder wirft eine Ausnahme."""

    def __init__(self, routes: dict[str, FetchResponse | Exception]) -> None:
        self.routes = dict(routes)
        self.requests: list[FetchRequest] = []

    def get(self, request: FetchRequest) -> FetchResponse:
        self.requests.append(request)
        result = self.routes.get(request.path)
        if result is None:
            return FetchResponse(status=404, headers={}, body=b"")
        if isinstance(result, Exception):
            raise result
        return result


def _html(body: bytes) -> FetchResponse:
    """Antwort einer HTML-Startseite."""

    return FetchResponse(status=200, headers={"content-type": "text/html"}, body=body)


def _session(client: TestClient):  # type: ignore[no-untyped-def]
    """Oeffnet eine Session auf derselben Datenbank wie die Test-App."""

    return client.app.state.session_factory()


def _create_bank(client: TestClient, **overrides: object) -> int:
    """Legt eine Bank ueber die API an (F-KTO-10)."""

    payload: dict[str, object] = {"blz": "10000000", "name": "Testbank"}
    payload.update(overrides)
    response = client.post("/api/banks", json=payload)
    assert response.status_code == 201, response.text
    return int(response.json()["id"])


def _run(
    client: TestClient,
    bank_id: int,
    *,
    version: int,
    transport: FakeTransport,
    resolver: object = _public_resolver,
):  # type: ignore[no-untyped-def]
    """Ruft den Service mit gemocktem Transport/Aufloeser auf."""

    with _session(client) as session:
        return bank_icon_fetch.fetch_bank_icon(
            session,
            bank_id,
            expected_version=version,
            transport=transport,
            resolver=resolver,  # type: ignore[arg-type]
        )


# ------------------------------------------------------------ Erfolgswege (F-KTO-08)


def test_erfolg_ueber_link_rel(client: TestClient) -> None:
    """F-KTO-08: ein gleicher-Host ``<link rel=icon>`` wird bevorzugt geladen."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {
            "/": _html(b'<html><head><link rel="icon" href="/logo.png"></head></html>'),
            "/logo.png": FetchResponse(status=200, headers={}, body=PNG),
        },
    )

    result = _run(client, bank_id, version=1, transport=transport)

    assert result.has_icon is True
    assert result.version == 2
    assert [request.path for request in transport.requests] == ["/", "/logo.png"]
    assert client.get(f"/api/banks/{bank_id}/icon").status_code == 200


def test_rueckfall_auf_favicon_ico(client: TestClient) -> None:
    """F-KTO-08: ohne Link-rel greift ``/favicon.ico``."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {
            "/": _html(b"<html><head><title>ohne Icon-Link</title></head></html>"),
            "/favicon.ico": FetchResponse(status=200, headers={}, body=PNG),
        },
    )

    result = _run(client, bank_id, version=1, transport=transport)

    assert result.has_icon is True
    assert [request.path for request in transport.requests] == ["/", "/favicon.ico"]


def test_link_auf_fremdem_host_wird_uebersprungen(client: TestClient) -> None:
    """F-KTO-08: ein Icon-Link auf fremden Host wird nicht geladen (Rueckfall)."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {
            "/": _html(b'<html><head><link rel="icon" href="https://cdn.other.example/i.png"></head></html>'),
            "/favicon.ico": FetchResponse(status=200, headers={}, body=PNG),
        },
    )

    result = _run(client, bank_id, version=1, transport=transport)

    assert result.has_icon is True
    assert [request.path for request in transport.requests] == ["/", "/favicon.ico"]


def test_ico_wird_ueber_die_pipeline_als_png_gespeichert(client: TestClient) -> None:
    """F-KTO-08/F-KTO-11: ein ICO-Favicon wird angenommen und als PNG gespeichert."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {
            "/": _html(b"<html></html>"),
            "/favicon.ico": FetchResponse(status=200, headers={}, body=ICO),
        },
    )

    result = _run(client, bank_id, version=1, transport=transport)

    assert result.has_icon is True
    stored = client.get(f"/api/banks/{bank_id}/icon").content
    with Image.open(BytesIO(stored)) as image:
        assert image.format == "PNG"


def test_upload_lehnt_ico_weiterhin_ab(client: TestClient) -> None:
    """F-KTO-11: der Upload bleibt bei PNG/JPEG/WebP, ICO wird dort abgelehnt."""

    bank_id = _create_bank(client)

    response = client.put(f"/api/banks/{bank_id}/icon", params={"version": 1}, content=ICO)

    assert response.status_code == 422
    assert response.json()["code"] == "domain_error"


# ---------------------------------------------------------- Sicherheitsgrenzen


def test_weiterleitung_auf_fremden_host(client: TestClient) -> None:
    """F-KTO-08/N-SEC-05: eine Weiterleitung auf einen fremden Host bricht ab."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {"/": FetchResponse(status=302, headers={"location": "https://evil.example/x"}, body=b"")},
    )

    with pytest.raises(bank_icon_fetch.ForeignRedirect):
        _run(client, bank_id, version=1, transport=transport)

    assert _bank_has_icon(client, bank_id) is False


def test_zu_viele_weiterleitungen(client: TestClient) -> None:
    """F-KTO-08: mehr als drei gleicher-Host-Weiterleitungen werden abgelehnt."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {
            "/": FetchResponse(status=302, headers={"location": "/a"}, body=b""),
            "/a": FetchResponse(status=302, headers={"location": "/b"}, body=b""),
            "/b": FetchResponse(status=302, headers={"location": "/c"}, body=b""),
            "/c": FetchResponse(status=302, headers={"location": "/d"}, body=b""),
        },
    )

    with pytest.raises(bank_icon_fetch.TooManyRedirects):
        _run(client, bank_id, version=1, transport=transport)


def test_http_statt_https_wird_abgelehnt(client: TestClient) -> None:
    """N-SEC-05: der Abruf ist nur ueber https erlaubt."""

    bank_id = _create_bank(client, website="http://bank.example")
    transport = FakeTransport({})

    with pytest.raises(bank_icon_fetch.WebsiteNotUsable):
        _run(client, bank_id, version=1, transport=transport)

    assert transport.requests == []


def test_private_adresse_wird_blockiert(client: TestClient) -> None:
    """N-SEC-05: eine private/Loopback-Adresse fuehrt zum Abbruch ohne Verbindung."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport({"/": _html(b"<html></html>")})

    with pytest.raises(bank_icon_fetch.UnsafeAddress):
        _run(client, bank_id, version=1, transport=transport, resolver=lambda host: ("127.0.0.1",))

    assert transport.requests == []


@pytest.mark.parametrize(
    "address",
    ["127.0.0.1", "10.0.0.1", "192.168.1.1", "169.254.1.1", "0.0.0.0", "::1", "fc00::1", "fe80::1", "100.64.0.1"],
)
def test_is_public_ip_lehnt_nicht_oeffentliche_ab(address: str) -> None:
    """N-SEC-05: private, Loopback-, Link-Local- und reservierte Adressen sind unzulaessig."""

    assert is_public_ip(address) is False


def test_is_public_ip_akzeptiert_oeffentliche() -> None:
    """N-SEC-05: eine oeffentliche Adresse gilt als zulaessig."""

    assert is_public_ip(PUBLIC_IP) is True


def test_zu_grosse_antwort_wird_abgelehnt(client: TestClient) -> None:
    """F-KTO-08: eine Antwort ueber 512 KB wird als 413-Grund abgelehnt."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {
            "/": _html(b"<html></html>"),
            "/favicon.ico": FetchResponse(status=200, headers={}, body=PNG, too_large=True),
        },
    )

    with pytest.raises(bank_icon_fetch.ResponseTooLarge):
        _run(client, bank_id, version=1, transport=transport)


def test_svg_wird_abgelehnt(client: TestClient) -> None:
    """F-KTO-11: ein SVG-Favicon wird ueber die Pipeline mit Klartext abgelehnt."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {
            "/": _html(b"<html></html>"),
            "/favicon.ico": FetchResponse(status=200, headers={}, body=SVG),
        },
    )

    with pytest.raises(IconTypeInvalid) as error:
        _run(client, bank_id, version=1, transport=transport)

    assert "SVG" in str(error.value)


def test_kein_bild_gefunden(client: TestClient) -> None:
    """F-KTO-08: Startseite ohne Icon und 404 auf ``/favicon.ico`` = kein Bild."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {
            "/": _html(b"<html></html>"),
            "/favicon.ico": FetchResponse(status=404, headers={}, body=b""),
        },
    )

    with pytest.raises(bank_icon_fetch.NoIconFound):
        _run(client, bank_id, version=1, transport=transport)


def test_nicht_erreichbar(client: TestClient) -> None:
    """F-KTO-08: sind Startseite und Favicon nicht erreichbar, ist der Abruf nicht erreichbar."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {
            "/": bank_icon_fetch.Unreachable("Zeitueberschreitung"),
            "/favicon.ico": bank_icon_fetch.Unreachable("Zeitueberschreitung"),
        },
    )

    with pytest.raises(bank_icon_fetch.Unreachable):
        _run(client, bank_id, version=1, transport=transport)


def test_ohne_website_kein_abruf(client: TestClient) -> None:
    """F-KTO-08: ohne hinterlegte Website gibt es keinen Abruf (Klartext)."""

    bank_id = _create_bank(client)
    transport = FakeTransport({})

    with pytest.raises(bank_icon_fetch.NoWebsiteConfigured):
        _run(client, bank_id, version=1, transport=transport)

    assert transport.requests == []


def test_standard_transport_meldet_timeout_als_nicht_erreichbar(monkeypatch: pytest.MonkeyPatch) -> None:
    """F-KTO-08: ein Verbindungs-Timeout wird als nicht erreichbar gemeldet."""

    def _timeout(*args: object, **kwargs: object) -> None:
        raise TimeoutError("Zeitueberschreitung")

    monkeypatch.setattr(socket, "create_connection", _timeout)
    transport = StdlibHttpsTransport()

    with pytest.raises(bank_icon_fetch.Unreachable):
        transport.get(
            FetchRequest(
                host="bank.example",
                ip=PUBLIC_IP,
                port=443,
                path="/",
                timeout=1.0,
                max_bytes=1024,
            ),
        )


def _bank_has_icon(client: TestClient, bank_id: int) -> bool:
    """Liest ``has_icon`` einer Bank ueber die API."""

    return bool(client.get(f"/api/banks/{bank_id}").json()["has_icon"])


# ------------------------------------------------------------ Route (F-CON-02, 409)


def test_route_laedt_icon_und_meldet_ereignis(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """F-KTO-08/F-CON-04: die Route laedt das Icon und meldet ``bank.changed``."""

    bank_id = _create_bank(client, website="https://bank.example")
    transport = FakeTransport(
        {
            "/": _html(b'<link rel="icon" href="/i.png">'),
            "/i.png": FetchResponse(status=200, headers={}, body=PNG),
        },
    )
    monkeypatch.setattr(bank_icon_fetch, "_default_transport", transport)
    monkeypatch.setattr(bank_icon_fetch, "_default_resolver", _public_resolver)
    events: list[object] = []
    client.app.state.services.event_bus.subscribe(events.append)

    response = client.post(f"/api/banks/{bank_id}/icon/fetch", params={"version": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["has_icon"] is True
    assert body["version"] == 2
    assert body["icon_url"] == f"/api/banks/{bank_id}/icon"
    assert [getattr(event, "type", None) for event in events] == ["bank.changed"]


def test_route_versionskonflikt_liefert_409(client: TestClient) -> None:
    """F-CON-02: ein veralteter Stand liefert 409 mit dem aktuellen Stand (ohne Abruf)."""

    bank_id = _create_bank(client, website="https://bank.example")
    assert client.put(f"/api/banks/{bank_id}/icon", params={"version": 1}, content=PNG).status_code == 200

    response = client.post(f"/api/banks/{bank_id}/icon/fetch", params={"version": 1})

    assert response.status_code == 409
    body = response.json()
    assert body["code"] == "conflict"
    assert body["current"]["id"] == bank_id
    assert body["current"]["version"] == 2


def test_route_ohne_website_liefert_422(client: TestClient) -> None:
    """F-KTO-08: ohne Website liefert die Route Klartext (422)."""

    bank_id = _create_bank(client)

    response = client.post(f"/api/banks/{bank_id}/icon/fetch", params={"version": 1})

    assert response.status_code == 422
    assert response.json()["code"] == "domain_error"
    assert "keine Website" in response.json()["message"]


def test_route_unbekannte_bank_liefert_404(client: TestClient) -> None:
    """F-KTO-10: eine unbekannte Bank liefert 404."""

    response = client.post("/api/banks/9999/icon/fetch", params={"version": 1})

    assert response.status_code == 404


def test_route_version_unter_eins_liefert_422(client: TestClient) -> None:
    """F-CON-02: eine ungueltige Version (0) ist ein Eingabefehler, kein 500."""

    bank_id = _create_bank(client, website="https://bank.example")

    response = client.post(f"/api/banks/{bank_id}/icon/fetch", params={"version": 0})

    assert response.status_code == 422
