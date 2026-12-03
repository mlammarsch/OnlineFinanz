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
- der Hostname wird IDNA-normalisiert (Punycode); ein ungueltiger Name wird vor
  dem Netz abgelehnt (nie ein ``UnicodeEncodeError``), und eine ungueltige
  Adresse (auch fehlerhafte IPv6-Syntax) in Website, Weiterleitung oder
  Icon-Link fuehrt zu einem kontrollierten Fehler bzw. wird uebersprungen,
- Weiterleitungen hoechstens :data:`MAX_REDIRECTS`, ausschliesslich auf den
  gleichen Host, sonst Abbruch,
- **ein** monotoner Gesamt-Deadline von :data:`FETCH_TIMEOUT_SECONDS` fuer den
  gesamten Abruf (DNS, Verbindung, TLS-Handshake, Kopfzeilen, Koerper und alle
  Weiterleitungen); ein langsam troepfelnder Antwortstrom kann den einen Worker
  nicht binden,
- Antwort hoechstens :data:`MAX_FETCH_BYTES` (close-delimited wie uebrig bleibt
  begrenzt und meldet Ueberschreitung),
- DNS laeuft in einem **ressourcenbegrenzten** Aufloeser (:class:`_BoundedResolver`:
  feste Thread-Zahl, begrenzte Queue) mit der verbleibenden Deadline; **jede**
  aufgeloeste Adresse muss oeffentlich sein (kein privates, Loopback-,
  Link-Local- oder reserviertes Netz) und der Transport verbindet auf die
  gepruefte IP, nicht auf den Namen (kein zweites, unabhaengiges DNS - schuetzt
  vor DNS-Rebinding zwischen Pruefung und Verbindung),
- Aufloesungs-, Kapazitaets-, Verbindungs- und Zeitfehler werden als
  „nicht erreichbar“ gemeldet; der Client-Text enthaelt keine Host-, IP- oder
  Ausnahmedetails.

Es kommt kein neuer HTTP-Client hinzu: der Standard-Transport liest die
HTTP/1.1-Antwort mit der Standardbibliothek (``socket``/``ssl``) und begrenzt
jeden Empfang auf die verbleibende Deadline. Transport und DNS-Aufloesung sind
injizierbar, damit Tests ohne Netzwerk laufen.

Referenzierte Anforderungen: F-KTO-08 (Web-Abruf nur auf Aktion), F-KTO-10
(Website in den Stammdaten), F-KTO-11 (Bildpipeline), F-CON-02
(Versionspruefung), N-SEC-05 (ausgehende Verbindungen nur zur Bank-Website).
"""

from __future__ import annotations

import ipaddress
import queue
import socket
import ssl
import threading
import time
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

#: Gesamt-Deadline des Abrufs in Sekunden (F-KTO-08: 10 s).
FETCH_TIMEOUT_SECONDS: Final = 10.0

#: Hoechstgroesse einer Antwort in Bytes (F-KTO-08: 512 KB).
MAX_FETCH_BYTES: Final = 512 * 1024

#: HTTP-Status, die eine Weiterleitung ankuendigen.
_REDIRECT_STATUSES: Final = frozenset({301, 302, 303, 307, 308})

_USER_AGENT: Final = "finue/0.1 (Bank-Icon-Abruf, F-KTO-08)"

# Grenzen beim Lesen der Antwort (Schutz vor unbegrenzten Kopfzeilen).
_HEADER_LINE_LIMIT: Final = 8192
_HEADER_COUNT_LIMIT: Final = 200
_READ_CHUNK: Final = 65536

#: Feste Grenzen des DNS-Aufloesers (kein unbeschraenkter Thread/Queue je Request).
_RESOLVER_WORKERS: Final = 4
_RESOLVER_QUEUE_SIZE: Final = 32

#: Monotone Uhr; Tests koennen sie ersetzen (kein echter Zeitverbrauch).
_monotonic: Callable[[], float] = time.monotonic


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
    """Die Website ist nicht erreichbar (DNS, Verbindung, Timeout, Protokoll)."""


class NoIconFound(BankIconFetchError):
    """Auf der Website wurde kein Icon gefunden."""


class _ConnectionClosed(Exception):
    """Die Gegenstelle hat die Verbindung vorzeitig geschlossen."""


class _ProtocolError(Exception):
    """Die Gegenstelle hat keine verwertbare HTTP/1.1-Antwort geliefert."""


@dataclass(frozen=True, slots=True)
class FetchRequest:
    """Eine bereits SSRF-gepruefte HTTPS-Anfrage an eine feste IP.

    ``deadline`` ist ein absoluter Zeitpunkt der monotonen Uhr
    (:func:`_monotonic`); ``timeout`` ist die beim Erstellen verbleibende Spanne.
    """

    host: str
    ip: str
    port: int
    path: str
    timeout: float
    max_bytes: int
    deadline: float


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


class _ReadableSocket(Protocol):
    """Nur die fuer das Antwortlesen noetige Socket-Naht."""

    def settimeout(self, value: float | None) -> None:
        """Setzt den Empfangs-Timeout."""

    def recv(self, bufsize: int) -> bytes:
        """Empfaengt bis zu ``bufsize`` Bytes."""


#: Aufloesung eines Hostnamens in seine IP-Adressen; ``timeout`` ist die
#: verbleibende Gesamt-Deadline (Sekunden).
Resolver = Callable[[str, float], Sequence[str]]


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
    """Loest ``host`` in eindeutige IP-Adressen auf (synchron, ohne Timeout).

    Nur noch ein Hilfsmittel; der Standard-Aufloeser ist :class:`_BoundedResolver`,
    der die Aufloesung zeit- und ressourcenbegrenzt ausfuehrt.
    """

    infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    addresses: list[str] = []
    for info in infos:
        address = str(info[4][0])
        if address not in addresses:
            addresses.append(address)
    return addresses


class _Resolution:
    """Ergebnis einer nebenlaeufigen Namensaufloesung."""

    __slots__ = ("event", "addresses", "error")

    def __init__(self) -> None:
        self.event = threading.Event()
        self.addresses: list[str] | None = None
        self.error: BaseException | None = None


class _BoundedResolver:
    """Zeit- und ressourcenbegrenzter DNS-Aufloeser (feste Threads, begrenzte Queue).

    ``socket.getaddrinfo`` ist synchron und ohne Timeout. Der Aufruf darf den
    einen App-Worker (D3) daher nicht unbegrenzt binden: eine **feste** Zahl von
    Worker-Threads verarbeitet eine **begrenzte** Queue. Ein Aufruf wartet nur
    bis zur verbleibenden Deadline; ist die Queue voll oder vergeht die Zeit,
    meldet der Aufruf „nicht erreichbar“ (kein unbeschraenkter Thread und keine
    unbeschraenkte Queue je Request).
    """

    def __init__(self, *, workers: int = _RESOLVER_WORKERS, queue_size: int = _RESOLVER_QUEUE_SIZE) -> None:
        self._queue: queue.Queue[tuple[str, _Resolution]] = queue.Queue(maxsize=max(queue_size, 1))
        self._workers = [
            threading.Thread(target=self._worker, name="bank-icon-resolver", daemon=True)
            for _ in range(max(workers, 1))
        ]
        for worker in self._workers:
            worker.start()

    def __call__(self, host: str, timeout: float) -> Sequence[str]:
        """Loest ``host`` auf, hoechstens ``timeout`` Sekunden; sonst ``Unreachable``."""

        if timeout <= 0.0:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.")
        box = _Resolution()
        try:
            self._queue.put_nowait((host, box))
        except queue.Full as exc:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.") from exc
        if not box.event.wait(timeout):
            raise Unreachable("Die Website der Bank ist nicht erreichbar.")
        if box.error is not None:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.") from box.error
        return box.addresses or []

    def _worker(self) -> None:
        while True:
            host, box = self._queue.get()
            try:
                infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            except Exception as exc:  # noqa: BLE001 - an den Aufrufer weiterreichen
                box.error = exc
            else:
                addresses: list[str] = []
                for info in infos:
                    address = str(info[4][0])
                    if address not in addresses:
                        addresses.append(address)
                box.addresses = addresses
            finally:
                box.event.set()


def _normalize_host(host: str) -> str:
    """Normalisiert einen Hostnamen IDNA-sicher auf ASCII (Punycode).

    Der Host wird kleingeschrieben und per IDNA in ASCII ueberfuehrt, damit
    Vergleich, DNS, SNI und Host-Header denselben ASCII-Namen nutzen. Ein
    ungueltiger Name wird **vor** dem Netz als :class:`WebsiteNotUsable`
    abgelehnt (nie ein ``UnicodeEncodeError``).

    Raises:
        WebsiteNotUsable: Der Name ist leer oder kein gueltiger Hostname.
    """

    candidate = host.strip().lower()
    if not candidate:
        raise WebsiteNotUsable("Die Website der Bank nennt keinen gueltigen Host.")
    try:
        ascii_host = candidate.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise WebsiteNotUsable("Der Host der Bank-Website ist kein gueltiger Name.") from exc
    if not ascii_host:
        raise WebsiteNotUsable("Der Host der Bank-Website ist kein gueltiger Name.")
    return ascii_host


def _remaining(deadline: float) -> float:
    """Verbleibende Spanne bis ``deadline`` (kann negativ sein)."""

    return deadline - _monotonic()


@dataclass(frozen=True, slots=True)
class _Target:
    """Aufbereitetes Ziel: Host, Startseiten- und Favicon-URL."""

    host: str
    page_url: str
    favicon_url: str


def _parse_website(website: str) -> _Target:
    """Prueft die Website der Bank: nur HTTPS und nur Port 443 (N-SEC-05).

    Raises:
        WebsiteNotUsable: Schema, Host oder Port sind fuer den Abruf unzulaessig
            (auch bei ungueltiger IPv6-Syntax in der gespeicherten Website).
    """

    try:
        parts = urlsplit(website)
        scheme = parts.scheme.lower()
        raw_host = parts.hostname
        port = parts.port
    except ValueError as exc:
        raise WebsiteNotUsable("Die hinterlegte Website der Bank ist keine gueltige URL.") from exc
    if scheme != "https":
        raise WebsiteNotUsable("Fuer den Web-Abruf muss die Website der Bank mit https:// beginnen.")
    if not raw_host:
        raise WebsiteNotUsable("Die hinterlegte Website der Bank ist keine gueltige URL.")
    if port not in (None, 443):
        raise WebsiteNotUsable("Der Web-Abruf ist nur ueber den Standard-HTTPS-Port 443 erlaubt.")
    host = _normalize_host(raw_host)
    page_url = urlunsplit(("https", host, parts.path or "/", parts.query, ""))
    favicon_url = urlunsplit(("https", host, "/favicon.ico", "", ""))
    return _Target(host=host, page_url=page_url, favicon_url=favicon_url)


def _request_path(parts: SplitResult) -> str:
    """Baut einen ASCII-tauglichen Anfragepfad (Pfad plus Abfrage)."""

    path = quote(parts.path or "/", safe="/%~")
    if parts.query:
        return f"{path}?{quote(parts.query, safe='=&%+~')}"
    return path


def _fetch(url: str, target: _Target, transport: Transport, resolver: Resolver, deadline: float) -> FetchResponse:
    """Ruft ``url`` ab und folgt dabei Weiterleitungen (SSRF-sicher).

    Jede Weiterleitung wird erneut geprueft: HTTPS, gleicher Host, Port 443 und
    eine oeffentliche aufgeloeste IP. Der Transport verbindet auf die gepruefte
    IP, nicht auf den Namen. Es gilt durchgaengig dieselbe ``deadline``.

    Raises:
        WebsiteNotUsable: Schema, Host oder Port einer Weiterleitung sind unzulaessig.
        ForeignRedirect: Eine Weiterleitung zeigt auf einen fremden Host.
        UnsafeAddress: Eine aufgeloeste Adresse ist nicht oeffentlich.
        TooManyRedirects: Mehr als :data:`MAX_REDIRECTS` Weiterleitungen.
        ResponseTooLarge: Die Antwort ueberschreitet :data:`MAX_FETCH_BYTES`.
        Unreachable: Nicht aufloesbar, nicht erreichbar oder Deadline erreicht.
    """

    current = url
    redirects = 0
    while True:
        if _remaining(deadline) <= 0.0:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.")
        try:
            parts = urlsplit(current)
            scheme = parts.scheme.lower()
            raw_host = parts.hostname
            port = parts.port
        except ValueError as exc:
            raise WebsiteNotUsable("Die Website der Bank nennt eine ungueltige Adresse.") from exc
        if scheme != "https":
            raise WebsiteNotUsable("Weiterleitungen muessen auf https bleiben.")
        if not raw_host:
            raise WebsiteNotUsable("Eine Weiterleitung nennt keinen Host.")
        host = _normalize_host(raw_host)
        if host != target.host:
            raise ForeignRedirect("Die Website der Bank leitet auf einen anderen Host weiter.")
        if port not in (None, 443):
            raise WebsiteNotUsable("Der Web-Abruf ist nur ueber den Standard-HTTPS-Port 443 erlaubt.")

        resolve_budget = _remaining(deadline)
        if resolve_budget <= 0.0:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.")
        try:
            addresses = resolver(host, resolve_budget)
        except OSError as exc:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.") from exc
        if not addresses:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.")
        for address in addresses:
            if not is_public_ip(address):
                raise UnsafeAddress("Die Bank-Website verweist auf eine nicht oeffentliche Adresse.")

        remaining = _remaining(deadline)
        if remaining <= 0.0:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.")
        response = transport.get(
            FetchRequest(
                host=host,
                ip=addresses[0],
                port=443,
                path=_request_path(parts),
                timeout=remaining,
                max_bytes=MAX_FETCH_BYTES,
                deadline=deadline,
            ),
        )
        if response.too_large:
            raise ResponseTooLarge("Die Antwort der Bank-Website ist groesser als 512 KB.")
        location = response.headers.get("location")
        if response.status in _REDIRECT_STATUSES and location:
            redirects += 1
            if redirects > MAX_REDIRECTS:
                raise TooManyRedirects("Die Bank-Website leitet zu oft weiter (hoechstens 3).")
            try:
                current = urljoin(current, location)
            except ValueError as exc:
                raise WebsiteNotUsable("Die Bank-Website leitet auf eine ungueltige Adresse weiter.") from exc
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
    Verweis auf einen fremden Host, ein anderes Schema oder eine ungueltige
    Adresse (z. B. fehlerhafte IPv6-Syntax) wird uebersprungen (dann greift der
    ``/favicon.ico``-Rueckfall).
    """

    parser = _IconLinkParser()
    parser.feed(body.decode("utf-8", "replace"))
    parser.close()
    for href in [*parser.icon_hrefs, *parser.apple_hrefs]:
        try:
            candidate = urljoin(page_url, href)
            parts = urlsplit(candidate)
            scheme = parts.scheme.lower()
            raw_host = parts.hostname
            port = parts.port
        except ValueError:
            continue
        if scheme != "https":
            continue
        try:
            candidate_host = _normalize_host(raw_host or "")
        except WebsiteNotUsable:
            continue
        if candidate_host != host or port not in (None, 443):
            continue
        return urlunsplit(("https", host, parts.path or "/", parts.query, ""))
    return None


def _download_icon(target: _Target, transport: Transport, resolver: Resolver, deadline: float) -> bytes:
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
        page = _fetch(target.page_url, target, transport, resolver, deadline)
    except Unreachable as exc:
        page_error = exc
    else:
        got_response = True
        if 200 <= page.status < 300 and page.body:
            icon_url = _find_icon_link(page.body, target.page_url, target.host)
            if icon_url is not None:
                try:
                    icon = _fetch(icon_url, target, transport, resolver, deadline)
                except Unreachable:
                    pass
                else:
                    got_response = True
                    if 200 <= icon.status < 300 and icon.body:
                        return icon.body

    try:
        favicon = _fetch(target.favicon_url, target, transport, resolver, deadline)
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
    """Baut die HTTP/1.1-Anfrage fuer den Standard-Transport (ASCII)."""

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


class _DeadlineReader:
    """Empfaengt Bytes mit einem monotonen Gesamt-Deadline.

    Jeder ``recv`` bekommt nur die verbleibende Spanne als Timeout. Ein langsam
    troepfelnder Strom fuehrt daher nach spaetestens ``deadline`` zu einem
    ``TimeoutError``; die Zeit zwischen zwei Empfaengen setzt den Timeout nicht
    zurueck.
    """

    def __init__(self, sock: _ReadableSocket, deadline: float) -> None:
        self._sock = sock
        self._deadline = deadline
        self._buffer = bytearray()

    def _fill(self) -> None:
        remaining = _remaining(self._deadline)
        if remaining <= 0.0:
            raise TimeoutError("Zeitueberschreitung")
        self._sock.settimeout(remaining)
        data = self._sock.recv(_READ_CHUNK)
        if not data:
            raise _ConnectionClosed()
        self._buffer += data

    def read_line(self, limit: int) -> bytes:
        """Liest eine CRLF-terminierte Zeile (ohne CRLF); leer bei Blank-Zeile."""

        while True:
            index = self._buffer.find(b"\r\n")
            if index >= 0:
                line = bytes(self._buffer[:index])
                del self._buffer[: index + 2]
                return line
            if len(self._buffer) > limit:
                raise _ProtocolError("Kopfzeile zu lang.")
            self._fill()

    def read_exact(self, size: int) -> bytes:
        """Liest genau ``size`` Bytes."""

        while len(self._buffer) < size:
            self._fill()
        data = bytes(self._buffer[:size])
        del self._buffer[:size]
        return data

    def read_until_close(self, limit: int) -> bytes:
        """Liest bis Verbindungsende, hoechstens ``limit`` Bytes."""

        out = bytearray()
        while True:
            if self._buffer:
                out += self._buffer
                self._buffer.clear()
                if len(out) >= limit:
                    return bytes(out[:limit])
            try:
                self._fill()
            except _ConnectionClosed:
                return bytes(out)


def _parse_content_length(value: str) -> int:
    """Parst eine Content-Length-Kopfzeile."""

    try:
        length = int(value.strip())
    except ValueError as exc:
        raise _ProtocolError("Ungueltige Content-Length.") from exc
    if length < 0:
        raise _ProtocolError("Ungueltige Content-Length.")
    return length


def _read_chunked(reader: _DeadlineReader, max_bytes: int) -> tuple[bytes, bool]:
    """Dekodiert einen chunked-Koerper, begrenzt auf ``max_bytes``."""

    body = bytearray()
    while True:
        size_field = reader.read_line(_HEADER_LINE_LIMIT).split(b";", 1)[0].strip()
        try:
            size = int(size_field, 16)
        except ValueError as exc:
            raise _ProtocolError("Ungueltige Chunk-Groesse.") from exc
        if size < 0:
            raise _ProtocolError("Ungueltige Chunk-Groesse.")
        if size == 0:
            for _ in range(_HEADER_COUNT_LIMIT):
                if not reader.read_line(_HEADER_LINE_LIMIT):
                    break
            return bytes(body), False
        if len(body) + size > max_bytes:
            return bytes(body), True
        body += reader.read_exact(size)
        reader.read_exact(2)


def _read_body(reader: _DeadlineReader, status: int, headers: Mapping[str, str], max_bytes: int) -> tuple[bytes, bool]:
    """Liest den Koerper anhand der Framing-Kopfzeilen (begrenzt)."""

    if status in (204, 304) or 100 <= status < 200:
        return b"", False
    if "chunked" in headers.get("transfer-encoding", "").lower():
        return _read_chunked(reader, max_bytes)
    if "content-length" in headers:
        length = _parse_content_length(headers["content-length"])
        if length > max_bytes:
            return b"", True
        return reader.read_exact(length), False
    data = reader.read_until_close(max_bytes + 1)
    return data[:max_bytes], len(data) > max_bytes


def _read_http_message(sock: _ReadableSocket, max_bytes: int, deadline: float) -> FetchResponse:
    """Liest eine HTTP/1.1-Antwort mit Gesamt-Deadline und begrenztem Koerper.

    Raises:
        TimeoutError: Die Deadline wurde (auch bei langsamem Strom) erreicht.
        _ProtocolError: Keine verwertbare HTTP/1.1-Antwort.
        _ConnectionClosed: Verbindung vor dem Ende der Antwort geschlossen.
    """

    reader = _DeadlineReader(sock, deadline)
    status_line = reader.read_line(_HEADER_LINE_LIMIT)
    parts = status_line.split(b" ", 2)
    if len(parts) < 2 or not parts[1].isdigit():
        raise _ProtocolError("Ungueltige Statuszeile.")
    status = int(parts[1])

    headers: dict[str, str] = {}
    for _ in range(_HEADER_COUNT_LIMIT):
        line = reader.read_line(_HEADER_LINE_LIMIT)
        if not line:
            break
        name, separator, value = line.partition(b":")
        if not separator:
            continue
        headers[name.decode("latin-1").strip().lower()] = value.decode("latin-1").strip()
    else:
        raise _ProtocolError("Zu viele Kopfzeilen.")

    body, too_large = _read_body(reader, status, headers, max_bytes)
    return FetchResponse(status=status, headers=headers, body=body[:max_bytes], too_large=too_large)


class StdlibHttpsTransport:
    """Standard-Transport ueber die Standardbibliothek (kein neues Paket).

    Verbindet auf die **gepruefte IP** (nicht auf den Namen), setzt SNI und
    Zertifikatspruefung auf den Hostnamen und liest die Antwort mit einem
    monotonen Gesamt-Deadline.
    """

    def __init__(self, *, ssl_context: ssl.SSLContext | None = None) -> None:
        self._context = ssl_context if ssl_context is not None else ssl.create_default_context()

    def get(self, request: FetchRequest) -> FetchResponse:
        """Fuehrt die Anfrage aus; Fehler werden als ``Unreachable`` gemeldet."""

        remaining = _remaining(request.deadline)
        if remaining <= 0.0:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.")
        try:
            with socket.create_connection((request.ip, request.port), timeout=remaining) as raw:
                # Auch der TLS-Handshake nutzt nur die verbleibende Restzeit.
                raw.settimeout(_remaining(request.deadline))
                with self._context.wrap_socket(raw, server_hostname=request.host) as tls:
                    tls.settimeout(_remaining(request.deadline))
                    tls.sendall(_build_request(request))
                    return _read_http_message(tls, request.max_bytes, request.deadline)
        except (OSError, TimeoutError, _ConnectionClosed, _ProtocolError) as exc:
            raise Unreachable("Die Website der Bank ist nicht erreichbar.") from exc


_default_resolver: Resolver = _BoundedResolver()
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
    dann die Icon-Bytes unter **einer** Gesamt-Deadline (siehe
    :func:`_download_icon`) und uebergibt sie der bestehenden Icon-Pipeline
    (F-KTO-11, ICO erlaubt).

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
    deadline = _monotonic() + FETCH_TIMEOUT_SECONDS
    icon_bytes = _download_icon(
        target,
        transport if transport is not None else _default_transport,
        resolver if resolver is not None else _default_resolver,
        deadline,
    )
    return set_bank_icon(session, bank_id, expected_version=expected_version, data=icon_bytes, allow_ico=True)
