"""
Windows PC/SC (winscard.dll) NFC Reader integration for ZeitTrack / Nudge.
Supports contactless NFC readers such as ACS ACR1552 1S CL Reader without external C dependencies.
"""

import ctypes
from ctypes import wintypes
import time
from typing import List, Optional, Dict, Any

from PyQt6.QtCore import QThread, pyqtSignal

# WinSCard constants
SCARD_SCOPE_USER = 0
SCARD_SCOPE_SYSTEM = 2

SCARD_SHARE_SHARED = 2
SCARD_PROTOCOL_T0 = 0x0001
SCARD_PROTOCOL_T1 = 0x0002
SCARD_LEAVE_CARD = 0

SCARD_STATE_UNAWARE = 0x00000000
SCARD_STATE_CHANGED = 0x00000002
SCARD_STATE_UNKNOWN = 0x00000004
SCARD_STATE_UNAVAILABLE = 0x00000008
SCARD_STATE_EMPTY = 0x00000010
SCARD_STATE_PRESENT = 0x00000020
SCARD_STATE_MUTE = 0x00000200

SCARD_S_SUCCESS = 0x00000000
SCARD_E_TIMEOUT = 0x8010000A
SCARD_E_NO_READERS_AVAILABLE = 0x8010002E
SCARD_E_NO_SERVICE = 0x8010001D


class SCARD_READERSTATEW(ctypes.Structure):
    _fields_ = [
        ("szReader", wintypes.LPCWSTR),
        ("pvUserData", ctypes.c_void_p),
        ("dwCurrentState", wintypes.DWORD),
        ("dwEventState", wintypes.DWORD),
        ("cbAtr", wintypes.DWORD),
        ("rgbAtr", ctypes.c_ubyte * 36),
    ]


class SCARD_IO_REQUEST(ctypes.Structure):
    _fields_ = [
        ("dwProtocol", wintypes.DWORD),
        ("cbPciLength", wintypes.DWORD),
    ]


def _load_winscard():
    try:
        sc = ctypes.WinDLL("winscard.dll")
        return sc
    except Exception:
        return None


def list_pcsc_readers() -> List[str]:
    """Return list of currently connected PC/SC SmartCard/NFC reader names."""
    sc = _load_winscard()
    if not sc:
        return []

    ctx = ctypes.c_void_p()
    res = sc.SCardEstablishContext(SCARD_SCOPE_SYSTEM, None, None, ctypes.byref(ctx))
    if (res & 0xFFFFFFFF) != SCARD_S_SUCCESS:
        res = sc.SCardEstablishContext(SCARD_SCOPE_USER, None, None, ctypes.byref(ctx))
        if (res & 0xFFFFFFFF) != SCARD_S_SUCCESS:
            return []

    try:
        cnt = wintypes.DWORD(0)
        res = sc.SCardListReadersW(ctx, None, None, ctypes.byref(cnt))
        if (res & 0xFFFFFFFF) != SCARD_S_SUCCESS or cnt.value <= 1:
            return []

        buf = ctypes.create_unicode_buffer(cnt.value)
        res = sc.SCardListReadersW(ctx, None, buf, ctypes.byref(cnt))
        if (res & 0xFFFFFFFF) != SCARD_S_SUCCESS:
            return []

        raw = ctypes.wstring_at(buf, cnt.value)
        return [r for r in raw.split("\0") if r]
    finally:
        sc.SCardReleaseContext(ctx)


def select_preferred_reader(readers: List[str], preferred: str = "") -> Optional[str]:
    """Select preferred reader, prioritizing contactless PICC/NFC interfaces over SAM slots."""
    if not readers:
        return None
    if preferred and preferred in readers:
        return preferred

    # Priority 1: Contactless PICC reader (explicitly excluding SAM slots)
    for r in readers:
        up = r.upper()
        if "SAM" not in up and ("PICC" in up or "NFC" in up or "CL " in up or "CONTACTLESS" in up):
            return r

    # Priority 2: Any reader that isn't a SAM slot
    for r in readers:
        if "SAM" not in r.upper():
            return r

    return readers[0]


def check_reader_connection(preferred: str = "") -> Dict[str, Any]:
    """Check PC/SC service and connected NFC readers."""
    sc = _load_winscard()
    if not sc:
        return {
            "available": False,
            "readers": [],
            "selected_reader": None,
            "error": "winscard.dll not available",
        }

    ctx = ctypes.c_void_p()
    res = sc.SCardEstablishContext(SCARD_SCOPE_SYSTEM, None, None, ctypes.byref(ctx))
    scope_used = "SYSTEM"
    if (res & 0xFFFFFFFF) != SCARD_S_SUCCESS:
        res = sc.SCardEstablishContext(SCARD_SCOPE_USER, None, None, ctypes.byref(ctx))
        scope_used = "USER"

    err_code = res & 0xFFFFFFFF
    if err_code != SCARD_S_SUCCESS:
        return {
            "available": False,
            "readers": [],
            "selected_reader": None,
            "error": f"SCardEstablishContext error: 0x{err_code:08X}",
        }

    try:
        cnt = wintypes.DWORD(0)
        res = sc.SCardListReadersW(ctx, None, None, ctypes.byref(cnt))
        err_code = res & 0xFFFFFFFF
        if err_code == SCARD_E_NO_READERS_AVAILABLE or cnt.value <= 1:
            return {
                "available": False,
                "readers": [],
                "selected_reader": None,
                "error": "No PC/SC readers found",
            }
        if err_code != SCARD_S_SUCCESS:
            return {
                "available": False,
                "readers": [],
                "selected_reader": None,
                "error": f"SCardListReadersW error: 0x{err_code:08X}",
            }

        buf = ctypes.create_unicode_buffer(cnt.value)
        sc.SCardListReadersW(ctx, None, buf, ctypes.byref(cnt))
        readers = [r for r in ctypes.wstring_at(buf, cnt.value).split("\0") if r]
        selected = select_preferred_reader(readers, preferred)

        return {
            "available": bool(selected),
            "readers": readers,
            "selected_reader": selected,
            "scope": scope_used,
            "error": None,
        }
    finally:
        sc.SCardReleaseContext(ctx)


class NFCReaderWorker(QThread):
    """
    Background worker thread monitoring a PC/SC NFC reader via winscard.dll.
    Emits `tag_scanned(uid)` once per tap (debounced until tag removal).
    """

    tag_scanned = pyqtSignal(str)
    status_changed = pyqtSignal(bool, str)  # (is_connected, reader_name_or_message)

    def __init__(self, preferred_reader: str = "", parent=None):
        super().__init__(parent)
        self.preferred_reader = preferred_reader
        self._running = True
        self._last_connected = None
        self._last_reader_name = ""

    def set_preferred_reader(self, reader_name: str):
        self.preferred_reader = reader_name

    def stop(self):
        self._running = False
        self.wait(1500)

    def _emit_status(self, connected: bool, info: str):
        if self._last_connected != connected or self._last_reader_name != info:
            self._last_connected = connected
            self._last_reader_name = info
            self.status_changed.emit(connected, info)

    def _read_uid_from_card(self, sc, ctx, reader_name: str) -> Optional[str]:
        card_handle = ctypes.c_void_p()
        active_protocol = wintypes.DWORD(0)

        res = sc.SCardConnectW(
            ctx,
            reader_name,
            SCARD_SHARE_SHARED,
            SCARD_PROTOCOL_T0 | SCARD_PROTOCOL_T1,
            ctypes.byref(card_handle),
            ctypes.byref(active_protocol),
        )
        if (res & 0xFFFFFFFF) != SCARD_S_SUCCESS:
            return None

        try:
            # Standard PC/SC Get Data (UID) APDU: FF CA 00 00 00
            apdu = (ctypes.c_ubyte * 5)(0xFF, 0xCA, 0x00, 0x00, 0x00)
            recv_buf = (ctypes.c_ubyte * 64)()
            recv_len = wintypes.DWORD(64)

            pci_send = SCARD_IO_REQUEST()
            pci_send.dwProtocol = active_protocol.value if active_protocol.value else SCARD_PROTOCOL_T1
            pci_send.cbPciLength = ctypes.sizeof(SCARD_IO_REQUEST)

            res = sc.SCardTransmit(
                card_handle,
                ctypes.byref(pci_send),
                apdu,
                5,
                None,
                recv_buf,
                ctypes.byref(recv_len),
            )
            if (res & 0xFFFFFFFF) != SCARD_S_SUCCESS or recv_len.value < 2:
                return None

            data = list(recv_buf[: recv_len.value])
            sw1, sw2 = data[-2], data[-1]
            if sw1 == 0x90 and sw2 == 0x00 and len(data) > 2:
                uid_bytes = data[:-2]
                return ":".join(f"{b:02X}" for b in uid_bytes)
            return None
        finally:
            sc.SCardDisconnect(card_handle, SCARD_LEAVE_CARD)

    def run(self):
        sc = _load_winscard()
        if not sc:
            self._emit_status(False, "winscard.dll unavailable")
            return

        while self._running:
            ctx = ctypes.c_void_p()
            res = sc.SCardEstablishContext(SCARD_SCOPE_SYSTEM, None, None, ctypes.byref(ctx))
            if (res & 0xFFFFFFFF) != SCARD_S_SUCCESS:
                res = sc.SCardEstablishContext(SCARD_SCOPE_USER, None, None, ctypes.byref(ctx))

            if (res & 0xFFFFFFFF) != SCARD_S_SUCCESS:
                self._emit_status(False, "PC/SC service unavailable")
                time.sleep(2.0)
                continue

            try:
                readers = list_pcsc_readers()
                reader_name = select_preferred_reader(readers, self.preferred_reader)
                if not reader_name:
                    self._emit_status(False, "No NFC reader detected")
                    time.sleep(2.0)
                    continue

                self._emit_status(True, reader_name)

                state = SCARD_READERSTATEW()
                state.szReader = reader_name
                state.dwCurrentState = SCARD_STATE_UNAWARE
                card_was_present = False

                while self._running:
                    # Check if preferred reader changed
                    if self.preferred_reader and self.preferred_reader != reader_name:
                        break

                    res = sc.SCardGetStatusChangeW(ctx, 500, ctypes.byref(state), 1)
                    err = res & 0xFFFFFFFF

                    if err == SCARD_E_TIMEOUT:
                        continue
                    if err != SCARD_S_SUCCESS:
                        # Reader unplugged or service restarted
                        break

                    event_state = state.dwEventState
                    state.dwCurrentState = event_state & ~SCARD_STATE_CHANGED

                    if event_state & SCARD_STATE_UNAVAILABLE:
                        break

                    is_present = bool(event_state & SCARD_STATE_PRESENT)
                    if is_present and not card_was_present:
                        card_was_present = True
                        # Small settle delay for RF field
                        time.sleep(0.05)
                        uid = self._read_uid_from_card(sc, ctx, reader_name)
                        if uid:
                            self.tag_scanned.emit(uid)
                    elif not is_present:
                        card_was_present = False
            finally:
                sc.SCardReleaseContext(ctx)

            if self._running:
                time.sleep(1.0)
