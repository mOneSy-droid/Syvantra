"""
Live Spectate Bridge — backend half only (spec §15.8A). The CS2-server-side
receiver (a SourceMod "Syvantra Admin Bridge" plugin, Pawn) is explicitly
out of scope for this codebase (§Bosqich 13+/16 — separate dev environment,
needs a real CS2 dedicated server). This module only needs to (a) issue the
RCON command and (b) generate the steam://connect link; it must degrade
safely with no real server present, which is what MockRconService is for.
"""
import abc
import logging
import socket
import struct

from django.conf import settings

logger = logging.getLogger(__name__)

SERVERDATA_EXECCOMMAND = 2
SERVERDATA_AUTH = 3


class RconError(Exception):
    pass


class BaseRconService(abc.ABC):
    @abc.abstractmethod
    def spectate_player(self, steam_id: str) -> dict:
        """Issue `spectate_player <steamid>` on the CS2 server. Returns a
        dict describing the outcome (never raises for "server unreachable"
        in mock mode — real implementation may raise RconError)."""

    @abc.abstractmethod
    def ban_player(self, steam_id: str, minutes: int, reason: str) -> dict:
        """Issue a real engine-level ban by SteamID (spec §11's "steam
        clienti qaytib ulana olmasin" requirement) — used by
        apps.moderation.anticheat when an automated anti-cheat suspension
        fires and the user has a linked steam_id on file. This blocks
        reconnection at the server itself, not just inside our own app."""

    def connect_link(self, host: str, port: int) -> str:
        return f"steam://connect/{host}:{port}"


class MockRconService(BaseRconService):
    """Used whenever RCON_ENABLED=False (the default — no real CS2 server
    is reachable in this environment). Lets Live Monitoring / Investigation
    Report be built, wired, and unit-tested end to end without a server."""

    def __init__(self):
        self.issued_commands: list[str] = []

    def spectate_player(self, steam_id: str) -> dict:
        command = f"spectate_player {steam_id}"
        self.issued_commands.append(command)
        logger.info("[MockRconService] would send: %s", command)
        return {"ok": True, "mock": True, "command": command}

    def ban_player(self, steam_id: str, minutes: int, reason: str) -> dict:
        command = f"banid {minutes} {steam_id} kick"
        self.issued_commands.append(command)
        self.issued_commands.append("writeid")
        logger.info("[MockRconService] would send: %s (reason: %s)", command, reason)
        return {"ok": True, "mock": True, "command": command}


class SourceRconService(BaseRconService):
    """Minimal Source RCON protocol client (Valve's documented binary
    protocol) — talks to a real CS2 dedicated server. Only used when
    RCON_ENABLED=True and RCON_HOST/RCON_PASSWORD are configured.
    """

    def __init__(self, host: str, port: int, password: str, timeout: float = 3.0):
        self.host = host
        self.port = port
        self.password = password
        self.timeout = timeout

    def _send_packet(self, sock, request_id: int, packet_type: int, body: str) -> bytes:
        payload = struct.pack("<ii", request_id, packet_type) + body.encode("utf-8") + b"\x00\x00"
        packet = struct.pack("<i", len(payload)) + payload
        sock.sendall(packet)
        raw_size = sock.recv(4)
        if len(raw_size) < 4:
            raise RconError("RCON serveridan javob kelmadi")
        size = struct.unpack("<i", raw_size)[0]
        return sock.recv(size)

    def _execute(self, command: str) -> str:
        with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
            self._send_packet(sock, 1, SERVERDATA_AUTH, self.password)
            response = self._send_packet(sock, 2, SERVERDATA_EXECCOMMAND, command)
            return response[8:-2].decode("utf-8", errors="ignore")

    def spectate_player(self, steam_id: str) -> dict:
        try:
            output = self._execute(f"spectate_player {steam_id}")
            return {"ok": True, "mock": False, "output": output}
        except (OSError, RconError) as exc:
            raise RconError(f"RCON buyrug'i muvaffaqiyatsiz: {exc}") from exc

    def ban_player(self, steam_id: str, minutes: int, reason: str) -> dict:
        try:
            output = self._execute(f"banid {minutes} {steam_id} kick")
            self._execute("writeid")
            return {"ok": True, "mock": False, "output": output}
        except (OSError, RconError) as exc:
            raise RconError(f"RCON ban buyrug'i muvaffaqiyatsiz: {exc}") from exc


def get_rcon_service() -> BaseRconService:
    if not settings.RCON_ENABLED or not settings.RCON_HOST:
        return MockRconService()
    return SourceRconService(settings.RCON_HOST, settings.RCON_PORT, settings.RCON_PASSWORD)
