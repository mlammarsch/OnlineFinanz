"""Einmaliger Web-Abruf eines Bank-Icons auf Nutzeraktion (F-KTO-08, N-SEC-05).

Der Abruf geschieht **nur** ueber ``POST /api/banks/{id}/icon/fetch`` (nie beim
Anzeigen) und ausschliesslich vom Host der in den Stammdaten hinterlegten
Website. Die Reihenfolge ist: zuerst ``<link rel="icon">`` bzw.
``apple-touch-icon`` der Startseite auf demselben Host, sonst ``/favicon.ico``.
Die geladenen Bytes laufen durch die bestehende Icon-Pipeline aus F-KTO-11
(Typpruefung am Inhalt, SVG abgelehnt, 128 x 128 PNG in der Datenbank); fuer
Favicons nimmt der Abruf zusaetzlich ICO an (``allow_ico=True``).

Schutzgrenzen (N-SEC-05, SSRF):

- nur ``https`` und nur Port 443,
- Weiterleitungen hoechstens :data:`MAX_REDIRECTS`, ausschliesslich auf den
  gleichen Host, sonst Abbruch,
- Timeout :data:`FETCH_TIMEOUT_SECONDS` je Verbindung,
- Antwort hoechstens :data:`MAX_FETCH_BYTES`,
- DNS wird selbst aufgeloest; **jede** aufgeloeste Adresse muss oeffentlich sein
  (kein privates, Loopback-, Link-Local- oder reserviertes Netz) und der
  Transport verbindet auf die gepruefte IP, nicht auf den Namen (kein zweites,
  unabhaengiges DNS - schuetzt vor DNS-Rebinding zwischen Pruefung und Verbindung).

Es kommt kein neuer HTTP-Client hinzu: der Standard-Transport nutzt die
Standardbibliothek (``socket``/``ssl``/``http.client``). Der Transport und die
DNS-Aufloesung sind injizierbar, damit Tests ohne Netzwerk laufen.

Referenzierte Anforderungen: F-KTO-08 (Web-Abruf nur auf Aktion), F-KTO-10
(Website in den Stammdaten), F-KTO-11 (Bildpipeline), F-CON-02
(Versionspruefung), N-SEC-05 (ausgehende Verbindungen nur zur Bank-Website).
"""

from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import Final, Protocol
from urllib.parse import SplitResult, quote, urljoin, urlsplit, urlunsplit

from sqlalchemy.orm import Session

from finue.services.banks import BankValidationError, BankVersionConflict, get_bank
from finue.services.icons import IconChange, set_bank_icon

__all__ = [
    "FETCH_TIMEOUT_SECONDS",
    "MAX_FETCH_BYTES",
    "MAX_REDIRECTS",
    "BankIconFetchError",
    "FetchRequest",
    "FetchResponse",
    "ForeignRedirect",
    "NoIconFound",
    "NoWebsiteConfigured",
    "ResponseTooLarge",
    "StdlibHttpsTransport",
    "TooManyRedirects",
    "Transport",
    "Unreachable",
    "UnsafeAddress",
    "WebsiteNotUsable",
    "fetch_bank_icon",
    "is_public_ip",
    "resolve_host",
]

#: Hoechstzahl erlaubter Weiterleitungen (F-KTO-08: hoechstens 3).
MAX_REDIRECTS: Final = 3

#: Timeout je ausgehender Verbindung in Sekunden (F-KTO-08: 10 s).
FETCH_TIMEOUT_SECONDS: Final = 10.0

#: Hoechstgroesse einer Antwort in Bytes (F-KTO-08: 512 KB).
MAX_FETCH_BYTES: Final = 512 * 1024

#: HTTP-Status, die eine Weiterleitung ankuendigen.
_REDIRECT_STATUSES: Final = frozenset({301, 302, 303, 307, 308})

_USER_AGENT: Final = "finue/0.1 (Bank-Icon-Abruf, F-KTO-08)"


class BankIconFetchError(RuntimeError):
    """Basisklasse der beim Web-Abruf eines Bank-Icons gemeldeten Fehler."""


class NoWebsiteConfigured(BankIconFetchError):
    """In den Stammdaten ist keine Website hinterlegt."""


class WebsiteNotUsable(BankIconFetchError):
    """Die Website oder eine Weiterleitung ist fuer den Abruf nicht zulaessig."""


class UnsafeAddress(BankIconFetchError):
    """Der Host verweist auf eine nicht oeffentliche Adresse (SSRF-Schutz)."""


class ForeignRedirect(BankIconFetchError):
    """Eine Weiterleitung zeigt auf einen fremden Host."""


class TooManyRedirects(BankIconFetchError):
    """Mehr als :data:`MAX_REDIRECTS` Weiterleitungen."""


class ResponseTooLarge(BankIconFetchError):
    """Die Antwort ueberschreitet :data:`MAX_FETCH_BYTES`."""


class Unreachable(BankIconFetchError):
    """Die Website ist nicht erreichbar (Verbindung, DNS, Timeout)."""


class NoIconFound(BankIconFetchError):
    """Auf der Website wurde kein Icon gefunden."""


@dataclass(frozen=True, slots=True)
class FetchRequest:
    """Eine einzelne, bereits SSRF-gepruefte HTTPS-Anfrage an eine feste IP."""

    host: str
    ip: str
    port: int
    path: str
    timeout: float
    max_bytes: int


@dataclass(frozen=True, slots=True)
class FetchResponse:
    """Antwort einer Anfrage: Status, Kopfzeilen und (begrenzter) Koerper."""

    status: int
    headers: Mapping[str, str]
    body: bytes
    too_large: bool = False


class Transport(Protocol):
    """Transport-Naht: fuehrt eine gepruefte Anfrage aus (auch fuer Tests)."""

    def get(self, request: FetchRequest) -> FetchResponse:
        """Fuehrt die Anfrage aus und liefert die Antwort."""


#: Aufloesung eines Hostnamens in seine IP-Adressen.
Resolver = Callable[[str], Sequence[str]]


def is_public_ip(value: str) -> bool:
    """True, wenn ``value`` eine oeffentliche IP-Adresse ist (SSRF-Schutz).

    Abgelehnt werden private, Loopback-, Link-Local-, Multicast-, reservierte
    und nicht zugeordnete Adressen sowie ``IPv4-mapped`` Adressen solcher Netze.
    """

    host = value.split("%", 1)[0]
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    if (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
    ):
        return False
    return address.is_global


def resolve_host(host: str) -> list[str]:
    """Loest ``host`` in eindeutige IP-Adressen auf (Standard-Resolver)."""

    infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    addresses: list[str] = []
    for info in infos:
        address = str(info[4][0])
        if address not in addresses:
            addresses.append(address)
    return addresses


@dataclass(frozen=True, slots=True)
class _Target:
    """Aufbereitetes Ziel: Host, Startseiten- und Favicon-URL."""

    host: str
    page_url: str
    favicon_url: str


def _parse_website(website: str) -> _Target:
    """Prueft die Website der Bank: nur HTTPS und nur Port 443 (N-SEC-05).

    Raises:
        WebsiteNotUsable: Schema, Host oder Port sind fuer den Abruf unzulaessig.
    """

    parts = urlsplit(website)
    if parts.scheme.lower() != "https":
        raise WebsiteNotUsable("Fuer den Web-Abruf muss die Website der Bank mit https:// beginnen.")
    host = (parts.hostname or "").lower()
    if not host:
        raise WebsiteNotUsable("Die hinterlegte Website der Bank ist keine gueltige URL.")
    try:
        port = parts.port
    except ValueError as exc:
        raise WebsiteNotUsable("Die hinterlegte Website der Bank nennt einen ungueltigen Port.") from exc
    if port not in (None, 443):
        raise WebsiteNotUsable("Der Web-Abruf ist nur ueber den Standard-HTTPS-Port 443 erlaubt.")
    page_url = urlunsplit(("https", host, parts.path or "/", parts.query, ""))
    favicon_url = urlunsplit(("https", host, "/favicon.ico", "", ""))
    return _Target(host=host, page_url=page_url, favicon_url=favicon_url)


def _request_path(parts: SplitResult) -> str:
    """Baut einen ASCII-tauglichen Anfragepfad (Pfad plus Abfrage)."""

    path = quote(parts.path or "/", safe="/%~")
    if parts.query:
        return f"{path}?{quote(parts.query, safe='=&%+~')}"
    return path


def _fetch(url: str, target: _Target, transport: Transport, resolver: Resolver) -> FetchResponse:
    """Ruft ``url`` ab und folgt dabei Weiterleitungen (SSRF-sicher).

    Jede Weiterleitung wird erneut geprueft: HTTPS, gleicher Host, Port 443 und
    eine oeffentliche aufgeloeste IP. Der Transport verbindet auf die gepruefte
    IP, nicht auf den Namen.

    Raises:
        WebsiteNotUsable: Schema, Host oder Port einer Weiterleitung sind unzulaessig.
        ForeignRedirect: Eine Weiterleitung zeigt auf einen fremden Host.
        UnsafeAddress: Eine aufgeloeste Adresse ist nicht oeffentlich.
        TooManyRedirects: Mehr als :data:`MAX_REDIRECTS` Weiterleitungen.
        ResponseTooLarge: Die Antwort ueberschreitet :data:`MAX_FETCH_BYTES`.
        Unreachable: Der Host ist nicht aufloesbar.
    """

    current = url
    redirects = 0
    while True:
        parts = urlsplit(current)
        if parts.scheme.lower() != "https":
            raise WebsiteNotUsable("Weiterleitungen muessen auf https bleiben.")
        host = (parts.hostname or "").lower()
        if not host:
            raise WebsiteNotUsable("Eine Weiterleitung nennt keinen Host.")
        if host != target.host:
            raise ForeignRedirect("Die Website der Bank leitet auf einen anderen Host weiter.")
        try:
            port = parts.port
        except ValueError as exc:
            raise WebsiteNotUsable("Eine Weiterleitung nennt einen ungueltigen Port.") from exc
        if port not in (None, 443):
            raise WebsiteNotUsable("Der Web-Abruf ist nur ueber den Standard-HTTPS-Port 443 erlaubt.")

        addresses = resolver(host)
        if not addresses:
            raise Unreachable("Der Host der Bank-Website ist nicht aufloesbar.")
        for address in addresses:
            if not is_public_ip(address):
                raise UnsafeAddress("Die Bank-Website verweist auf eine nicht oeffentliche Adresse.")

        response = transport.get(
            FetchRequest(
                host=host,
                ip=addresses[0],
                port=443,
                path=_request_path(parts),
                timeout=FETCH_TIMEOUT_SECONDS,
                max_bytes=MAX_FETCH_BYTES,
            ),
        )
        if response.too_large:
            raise ResponseTooLarge("Die Antwort der Bank-Website ist groesser als 512 KB.")
        location = response.headers.get("location")
        if response.status in _REDIRECT_STATUSES and location:
            redirects += 1
            if redirects > MAX_REDIRECTS:
                raise TooManyRedirects("Die Bank-Website leitet zu oft weiter (hoechstens 3).")
            current = urljoin(current, location)
            continue
        return response


class _IconLinkParser(HTMLParser):
    """Sammelt ``<link>``-Verweise auf Icons aus dem Kopf der Startseite."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.icon_hrefs: list[str] = []
        self.apple_hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "link":
            return
        values = {name.lower(): value for name, value in attrs}
        rel = (values.get("rel") or "").lower().split()
        href = values.get("href")
        if not href:
            return
        if "apple-touch-icon" in rel or "apple-touch-icon-precomposed" in rel:
            self.apple_hrefs.append(href)
        elif "icon" in rel:
            self.icon_hrefs.append(href)


def _find_icon_link(body: bytes, page_url: str, host: str) -> str | None:
    """Liefert den ersten same-host Icon-Verweis der Startseite (sonst ``None``).

    ``rel="icon"``/``shortcut icon`` hat Vorrang vor ``apple-touch-icon``. Ein
    Verweis auf einen fremden Host oder ein anderes Schema wird uebersprungen
    (dann greift der ``/favicon.ico``-Rueckfall).
    """

    parser = _IconLinkParser()
    parser.feed(body.decode("utf-8", "replace"))
    parser.close()
    for href in [*parser.icon_hrefs, *parser.apple_hrefs]:
        candidate = urljoin(page_url, href)
        parts = urlsplit(candidate)
        if parts.scheme.lower() != "https":
            continue
        if (parts.hostname or "").lower() != host:
            continue
        try:
            port = parts.port
        except ValueError:
            continue
        if port not in (None, 443):
            continue
        return candidate
    return None


def _download_icon(target: _Target, transport: Transport, resolver: Resolver) -> bytes:
    """Laedt die Icon-Bytes: erst Startseiten-Verweis, sonst ``/favicon.ico``.

    Sicherheitsfehler (fremder Host, nicht oeffentliche Adresse, zu grosse
    Antwort, zu viele Weiterleitungen, unzulaessiges Schema) werden sofort
    durchgereicht; nur Erreichbarkeitsfehler loesen den Rueckfall aus.

    Raises:
        BankIconFetchError: siehe :func:`_fetch`; zusaetzlich ``NoIconFound``,
            wenn keine Antwort ein verwendbares Bild liefert.
    """

    got_response = False
    page_error: BankIconFetchError | None = None
    try:
        page = _fetch(target.page_url, target, transport, resolver)
    except Unreachable as exc:
        page_error = exc
    else:
        got_response = True
        if 200 <= page.status < 300 and page.body:
            icon_url = _find_icon_link(page.body, target.page_url, target.host)
            if icon_url is not None:
                try:
                    icon = _fetch(icon_url, target, transport, resolver)
                except Unreachable:
                    pass
                else:
                    got_response = True
                    if 200 <= icon.status < 300 and icon.body:
                        return icon.body

    try:
        favicon = _fetch(target.favicon_url, target, transport, resolver)
    except Unreachable:
        pass
    else:
        got_response = True
        if 200 <= favicon.status < 300 and favicon.body:
            return favicon.body

    if not got_response:
        raise Unreachable("Die Website der Bank ist nicht erreichbar.") from page_error
    raise NoIconFound("Es wurde kein Icon gefunden.")


def _build_request(request: FetchRequest) -> bytes:
    """Baut die HTTP/1.1-Anfrage fuer den Standard-Transport."""

    head = (
        f"GET {request.path} HTTP/1.1\r\n"
        f"Host: {request.host}\r\n"
        f"User-Agent: {_USER_AGENT}\r\n"
        "Accept: text/html,image/*;q=0.8,*/*;q=0.1\r\n"
        "Accept-Encoding: identity\r\n"
        "Connection: close\r\n"
        "\r\n"
    )
    return head.encode("ascii")


def _read_response(sock: ssl.SSLSocket, max_bytes: int) -> FetchResponse:
    """Liest die HTTP-Antwort von ``sock`` und begrenzt den Koerper."""

    response = http.client.HTTPResponse(sock)
    try:
        response.begin()
        status = response.status
        headers = {name.lower(): value for name, value in response.getheaders()}
        body = response.read(max_bytes + 1)
    finally:
        response.close()
    too_large = len(body) > max_bytes
    return FetchResponse(status=status, headers=headers, body=body[:max_bytes], too_large=too_large)


class StdlibHttpsTransport:
    """Standard-Transport ueber die Standardbibliothek (kein neues Paket).

    Verbindet auf die **gepruefte IP** (nicht auf den Namen), setzt SNI und
    Zertifikatspruefung auf den Hostnamen und liest die Antwort begrenzt.
    """

    def __init__(self, *, ssl_context: ssl.SSLContext | None = None) -> None:
        self._context = ssl_context if ssl_context is not None else ssl.create_default_context()

    def get(self, request: FetchRequest) -> FetchResponse:
        """Fuehrt die Anfrage aus; Verbindungsfehler werden als ``Unreachable`` gemeldet."""

        try:
            with socket.create_connection((request.ip, request.port), timeout=request.timeout) as raw:
                with self._context.wrap_socket(raw, server_hostname=request.host) as tls:
                    tls.settimeout(request.timeout)
                    tls.sendall(_build_request(request))
                    return _read_response(tls, request.max_bytes)
        except (OSError, http.client.HTTPException, TimeoutError) as exc:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.") from exc


_default_resolver: Resolver = resolve_host
_default_transport: Transport = StdlibHttpsTransport()


def fetch_bank_icon(
    session: Session,
    bank_id: int,
    *,
    expected_version: int,
    transport: Transport | None = None,
    resolver: Resolver | None = None,
) -> IconChange:
    """Laedt das Bank-Icon einmalig von der hinterlegten Website (F-KTO-08).

    Prueft zuerst die Bankversion (F-CON-02, vor jedem Netzwerkzugriff), laedt
    dann die Icon-Bytes (siehe :func:`_download_icon`) und uebergibt sie der
    bestehenden Icon-Pipeline (F-KTO-11, ICO erlaubt).

    Args:
        session: Offene Datenbanksession.
        bank_id: ID der Bank.
        expected_version: Erwartete Bankversion (F-CON-02).
        transport: Optionaler Transport (Tests); sonst die Standardbibliothek.
        resolver: Optionale DNS-Aufloesung (Tests); sonst ``socket.getaddrinfo``.

    Raises:
        BankValidationError: ``expected_version`` ist keine positive Ganzzahl.
        BankNotFound: Die Bank existiert nicht.
        BankVersionConflict: ``expected_version`` ist veraltet (409).
        NoWebsiteConfigured: Es ist keine Website hinterlegt.
        BankIconFetchError: Der Abruf ist fehlgeschlagen oder unsafe.
        IconError: Das geladene Bild ist zu gross oder hat kein zulaessiges Format.
    """

    if not isinstance(expected_version, int) or isinstance(expected_version, bool) or expected_version < 1:
        raise BankValidationError("expected_version muss eine positive Ganzzahl sein.")

    bank = get_bank(session, bank_id)
    if bank.version != expected_version:
        raise BankVersionConflict(bank_id, expected_version, bank.version)

    website = bank.website
    if not website:
        raise NoWebsiteConfigured("Fuer diese Bank ist keine Website hinterlegt.")

    target = _parse_website(website)
    icon_bytes = _download_icon(
        target,
        transport if transport is not None else _default_transport,
        resolver if resolver is not None else _default_resolver,
    )
    return set_bank_icon(session, bank_id, expected_version=expected_version, data=icon_bytes, allow_ico=True)
