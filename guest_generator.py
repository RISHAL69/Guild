# -*- coding: utf-8 -*-
"""
PRN_CODEX BR RANK GLORY — Termux Colorful Guest Account Generator
Developer : PRN CODEX
Platform  : Termux / Android

Colors : every account gets a fresh color theme (border/labels cycle)
Flow   : original guest_generator sequential flow (no proxies, no external node)
"""

import hmac
import hashlib
import re
import httpx
import requests
import string
import random
import json
import time
import os
import sys
import uuid
import threading
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, Optional, List, Any, Tuple

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
import urllib3
import socket
import webbrowser

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
try:
    import urllib3.util.connection as _u3_conn
    _u3_conn.allowed_gai_family = lambda: socket.AF_INET
except Exception:
    pass

# ==================== COLORS (256-color palette) ====================
class C:
    R       = "\033[0m"
    RESET   = "\033[0m"
    B       = "\033[1m"
    BOLD    = "\033[1m"
    D       = "\033[38;5;242m"
    DIM     = "\033[38;5;242m"
    GREY    = "\033[38;5;242m"
    RED     = "\033[38;5;196m"
    GREEN   = "\033[38;5;49m"
    ORG     = "\033[38;5;208m"
    YEL     = "\033[38;5;220m"
    YELLOW  = "\033[38;5;220m"
    BYEL    = "\033[1;38;5;220m"
    BGRN    = "\033[1;38;5;49m"
    MINT    = "\033[38;5;121m"
    CYN     = "\033[38;5;51m"
    CYAN    = "\033[38;5;51m"
    BCYN    = "\033[1;38;5;45m"
    BLU     = "\033[38;5;39m"
    BLUE    = "\033[38;5;39m"
    MAG     = "\033[38;5;201m"
    MAGENTA = "\033[38;5;201m"
    BMAG    = "\033[1;38;5;171m"
    WHT     = "\033[38;5;252m"
    WHITE   = "\033[38;5;252m"
    BWHT    = "\033[1;38;5;255m"
    BG_GRN  = "\033[48;5;28m\033[1;38;5;255m"
    BG_GREEN= "\033[48;5;28m\033[1;38;5;255m"
    BG_CYN  = "\033[48;5;24m\033[1;38;5;255m"
    BG_CYAN = "\033[48;5;24m\033[1;38;5;255m"
    BG_MAG  = "\033[48;5;127m\033[1;38;5;255m"
    BG_MAGENTA = "\033[48;5;127m\033[1;38;5;255m"
    BG_RED  = "\033[48;5;124m\033[1;38;5;255m"
    BG_GLD  = "\033[48;5;136m\033[1;38;5;255m"
    BG_ORG  = "\033[48;5;130m\033[1;38;5;255m"
    BG_BLU  = "\033[48;5;25m\033[1;38;5;255m"
    BG_BLUE = "\033[48;5;25m\033[1;38;5;255m"


def col(text, *codes):
    return "".join(codes) + str(text) + C.R

def rgb(r, g, b):
    """Truecolor RGB foreground."""
    return f"\033[38;2;{r};{g};{b}m"

def rgb_bg(r, g, b):
    """Truecolor RGB background."""
    return f"\033[48;2;{r};{g};{b}m"

def rgb_text(text, r, g, b, bold=False):
    pre = C.B if bold else ""
    return f"{pre}{rgb(r,g,b)}{text}{C.R}"

def rainbow_text(text):
    """Cycle RGB rainbow across characters."""
    colors = [
        (255, 0, 0), (255, 80, 0), (255, 160, 0), (255, 255, 0),
        (0, 255, 0), (0, 200, 255), (0, 120, 255), (120, 0, 255),
        (200, 0, 255), (255, 0, 180),
    ]
    out = []
    for i, ch in enumerate(text):
        if ch == " ":
            out.append(ch)
            continue
        r, g, b = colors[i % len(colors)]
        out.append(f"{rgb(r,g,b)}{ch}")
    return "".join(out) + C.R



_ANSI_RE = re.compile(r'\033\[[0-9;]*m')

def _vlen(s: str) -> int:
    return len(_ANSI_RE.sub('', s))

def _pad_visible(s: str, width: int) -> str:
    return s + " " * max(0, width - _vlen(s))

_PRINT_LOCK = threading.Lock()
_STOP_GLOBAL = threading.Event()

# ==================== CARD COLOR ROTATION ====================
_CARD_COLORS = [
    {"border": C.BCYN, "label": C.CYN,  "badge_bg": C.BG_CYN},
    {"border": C.BGRN, "label": C.MINT, "badge_bg": C.BG_GRN},
    {"border": C.BYEL, "label": C.YEL,  "badge_bg": C.BG_GLD},
    {"border": C.BMAG, "label": C.MAG,  "badge_bg": C.BG_MAG},
    {"border": C.ORG,  "label": C.ORG,  "badge_bg": C.BG_ORG},
    {"border": C.BLU,  "label": C.BLU,  "badge_bg": C.BG_BLU},
]
_card_color_idx = 0
_card_color_lock = threading.Lock()

def _next_card_color():
    global _card_color_idx
    with _card_color_lock:
        c = _CARD_COLORS[_card_color_idx % len(_CARD_COLORS)]
        _card_color_idx += 1
        return c

# ==================== CONFIG ====================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "account.json")
GEN_FILE = os.path.join(CURRENT_DIR, "PRN_CODEX.json")
ACCOUNT_TXT_FILE = os.path.join(CURRENT_DIR, "account.txt")

# All 16 Free Fire servers
ALL_SERVERS = [
    ("BD",  "Bangladesh"),
    ("IND", "India"),
    ("SG",  "Singapore"),
    ("ID",  "Indonesia"),
    ("TH",  "Thailand"),
    ("VN",  "Vietnam"),
    ("MY",  "Malaysia"),
    ("PH",  "Philippines"),
    ("PK",  "Pakistan"),
    ("ME",  "Middle East"),
    ("CIS", "CIS"),
    ("EU",  "Europe"),
    ("US",  "North America"),
    ("SAC", "South America"),
    ("BR",  "Brazil"),
    ("TW",  "Taiwan"),
]
SERVER_CODES = [c for c, _ in ALL_SERVERS]


def region_account_file(region: str) -> str:
    """Per-server credentials file: account_bd.json, account_ind.json, ..."""
    return os.path.join(CURRENT_DIR, f"account_{region.lower()}.json")


def region_full_file(region: str) -> str:
    """Per-server full data file: PRN_CODEX_bd.json, ..."""
    return os.path.join(CURRENT_DIR, f"PRN_CODEX_{region.lower()}.json")


def region_txt_file(region: str) -> str:
    """Per-server txt: account_bd.txt, ..."""
    return os.path.join(CURRENT_DIR, f"account_{region.lower()}.txt")


def ascii_cut(title: str = "", width: int = 62):
    """Decorative RGB ASCII cut / separator."""
    bar = "─" * width
    if title:
        t = f" ✦ {title} ✦ "
        pad = max(0, width - len(t))
        left = pad // 2
        right = pad - left
        line = "─" * left + t + "─" * right
        print(rainbow_text(f"  ╔{bar}╗"))
        print(rgb_text("  ║", 0, 220, 255) + rgb_text(line.center(width), 255, 100, 200, bold=True) + rgb_text("║", 0, 220, 255))
        print(rainbow_text(f"  ╚{bar}╝"))
    else:
        print(rainbow_text(f"  ╠{bar}╣"))


class Config:
    ACCOUNTS_FILE = ACCOUNTS_FILE
    API_HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
    API_SECRET_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
    AES_KEY = b"4>!?DMF*4U+:T$.4"
    AES_IV = b"tru1*eN!tIC.b}j~"
    CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
    APP_ID = 100067
    RELEASE_VER = "OB56"
    GAME_VERSION = "1.135.3"
    GAME_VERSION_CODE = "2019121489"
    GA_SV = "1794926872"
    UNITY_VERSION = "2018.4.12f1"
    URL_GUEST_REGISTER = "https://100067.connect.garena.com/api/v2/oauth/guest:register"
    URL_TOKEN_GRANT = "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant"
    URL_MAJOR_LOGIN = "https://loginbp.ppmainecoonghj.com/MajorLogin"
    URL_MAJOR_REGISTER = "https://loginbp.ppmainecoonghj.com/MajorRegister"
    URL_NEWBIE_CHOICE = "https://loginbp.ppmainecoonghj.com/ChooseNewbieChoice"
    URL_GETLOGIN_IND = "https://clientbp.freefireind.in/GetLoginData"
    REGION_LANG = {
        "BD": "bn", "IND": "hi", "PK": "ur", "SG": "en", "ID": "id",
        "ME": "ar", "CIS": "ru", "TH": "th", "EU": "en", "US": "en",
        "SAC": "es", "LK": "en", "VN": "vi", "BR": "pt", "NA": "en",
        "MY": "ms", "PH": "en", "TW": "zh",
    }
    BRAND = "PRN_CODEX_"
    PASSWORD_PREFIX = "PRN_CODEX_"
    NICK_PREFIX = "PRN_CODEX_"


REGIONAL_IPS = {
    "BD":  ["103.145.210.140", "103.191.178.178", "103.191.179.228", "103.205.180.12", "103.108.144.50"],
    "IND": ["103.212.144.10", "49.36.128.45", "106.51.72.18", "117.211.89.20"],
    "SG":  ["103.252.112.5", "118.189.15.22", "165.225.112.44"],
    "ID":  ["103.10.66.12", "180.252.88.19", "114.124.200.55"],
    "TH":  ["1.0.213.50", "49.228.128.10", "171.97.80.22"],
    "VN":  ["14.161.12.30", "113.161.70.15", "27.72.29.40"],
    "MY":  ["210.187.60.12", "175.139.140.20", "113.210.50.8"],
    "PH":  ["112.198.10.25", "49.144.80.14", "120.29.100.30"],
    "PK":  ["110.37.224.15", "182.185.120.25"],
    "ME":  ["178.130.120.15", "82.167.12.33", "212.100.220.14"],
    "CIS": ["95.56.120.10", "178.88.40.22", "85.29.150.18"],
    "EU":  ["185.12.80.30", "91.200.12.15", "176.58.100.20"],
    "US":  ["104.16.50.10", "23.45.80.22", "162.159.120.15"],
    "SAC": ["190.12.80.20", "200.45.100.15", "181.30.60.25"],
    "BR":  ["177.54.144.10", "191.36.80.22", "200.221.50.18"],
    "TW":  ["210.61.20.15", "61.220.80.30", "140.112.50.12"],
}

REGIONAL_AREAS = {
    "BD":  [("Dhaka", "A"), ("Chittagong", "B"), ("Rajshahi", "C"), ("Sylhet", "E"), ("Khulna", "D")],
    "IND": [("Mumbai", "A"), ("Delhi", "B"), ("Bangalore", "C"), ("Kolkata", "D")],
    "SG":  [("Singapore", "A")],
    "ID":  [("Jakarta", "A"), ("Surabaya", "B"), ("Bandung", "C")],
    "TH":  [("Bangkok", "A"), ("Chiang Mai", "B"), ("Phuket", "C")],
    "VN":  [("Ho Chi Minh", "A"), ("Hanoi", "B"), ("Da Nang", "C")],
    "MY":  [("Kuala Lumpur", "A"), ("Penang", "B"), ("Johor Bahru", "C")],
    "PH":  [("Manila", "A"), ("Cebu", "B"), ("Davao", "C")],
    "PK":  [("Karachi", "A"), ("Lahore", "B"), ("Islamabad", "C")],
    "ME":  [("Riyadh", "A"), ("Dubai", "B"), ("Jeddah", "C"), ("Cairo", "D")],
    "CIS": [("Moscow", "A"), ("Almaty", "B"), ("Tashkent", "C")],
    "EU":  [("Frankfurt", "A"), ("Paris", "B"), ("London", "C")],
    "US":  [("New York", "A"), ("Los Angeles", "B"), ("Dallas", "C")],
    "SAC": [("Buenos Aires", "A"), ("Santiago", "B"), ("Lima", "C")],
    "BR":  [("Sao Paulo", "A"), ("Rio", "B"), ("Brasilia", "C")],
    "TW":  [("Taipei", "A"), ("Kaohsiung", "B")],
}

DEVICES = [
    ("samsung SM-E135F", "Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)", "Mali-G52",
     "OpenGL ES 3.2 v1.r38p1-01bet0-mbs2v41_0.6d20ec041e51b2f2d25dfc265586ebe8"),
]

USER_AGENTS = [
    "GarenaMSDK/4.0.44(samsung SM-E135F;Android 14;bn;BD;app 1.135.3 2019121489;)",
    "GarenaMSDK/4.0.42(SM-G998B ;Android 14;en;IN;app 2.131.0 2019118527;)",
]

FIELD_94 = "KqsHT5MBY79p5BkHU7gXnLO87Dnz2DCdyFER7oFJSwOmfsO3zITK/+eGJM47v9GpPcyWg/jWyaRFNaZEYntv66Fc2Z3HCaCUDjfSIjgpB1XCUrdC"
FIELD_108 = bytes.fromhex(
    "474752450101010071020000b71a36d81e6c85948ec6d11e28c3c95d2cc7b43d33face8e41"
    "6473efe9adb8801e96e4c9a4f6bb2ade2e535afca479cad8d5eb3847b4bbf6b43dde8389"
    "00f3e34874c12603ffbe82b5c8a542aad4900986c4a9c87c8d5beeedacc3ff8ec5a8ea69"
    "a255ef8b4b960acf83bb15750798d9ea59f601bf0a13e7f2724ce926ad3b5db819978e56"
    "e12b2fa8a0966828fe242c62417e287fbe4501148b064a25e47fcb34566f656a732d3290"
    "80a35ff3cf4428699b4d7deaccd2b65a1291fea201e7f14a97ec298c424e45c6655d39f7"
    "8de51bc0b8e62c771bb604ebcab4223536a87c08d368fe8c9a3fb3f3a6f41724a0935ca0"
    "c9a1205be59444197cc269a7a440aa11978a3b0b7cab25795350e721386938c0d9e63b83"
    "0db73a77be5df80a2c9cb4f2f6efac24d86f4c404df729cf985e09e1d4df7e24fcd5003e"
    "8e79367d8e16630b36a2485fae2d42df8b828b573df4b9ed3a1af671e8de6add92041fa6"
    "7a4f7f1ce2c7a1409f9c0e69183c49c4c722806c9822ffd022d4ac4a9b0dd5708c3250"
    "02a05726f96297e8f1e32cce4a3f8bf7b56cb17d02d1e62b2047ffac74adbb7f5cafb118"
    "108b7538a6561b8f87594f5480c9561e7a594cd8f4cb1b8abaa198ee175c7a28e7658d67"
    "fea0c782a1c281d4c7b5a61511d3f80007bda0e61319ced80a150e99dde76be294751198"
    "cb7e065d4a54ddfbc6783d339689a3fedeb3d7ecda364780ed44e9cba0acd48d85e5210c"
    "b7f4cf44ea585def989d43897481a2271fa4f13296bf2944afd810cce29e0bfba569a299"
    "4991e9d9dd0f3ddc34484a3bff4bcdc8ef58e971eb207836ace8d4ae137717792938206e"
    "a07d3f534583cb4b69dfe30d025ece5bf8afb4797628513800098aff10a4a382ae521c38"
    "84149ae45e1d0b977a7b2676ce31eb627033a8a64fd9469e1b6ccadbd9"
)
KEYSTREAM = bytes([0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,
                   0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30])

_FIELD_102_BYTES = bytes.fromhex("4a521717585a5f0848530e170e58110d173a5d0508545c730914076a1507525b436b5a0162")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")
_FILE_LOCK = threading.Lock()

_VERSION_CONFIG_CACHE: Dict[str, Tuple[str, str, str, str, str]] = {}
_VERCFG_SIGN_CACHE: Dict[str, str] = {"IND": "1.4ef81b4991eb0446", "BD": "1.d730388340c30660", "SG": "1.f03abb0051baf3c6"}
DEFAULT_VERCFG_SIGN = "1.d730388340c30660"
_HTTP_REL_OVERRIDE: Dict[str, str] = {}
_REG_LOCK = threading.Lock()
_LAST_REG_AT = 0.0
_REG_MIN_GAP = 1.6
_REG_COOLDOWN_UNTIL = 0.0


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def encode_varint(n: int) -> bytes:
    if n < 0:
        return b""
    res = bytearray()
    while True:
        towrite = n & 0x7F
        n >>= 7
        if n:
            res.append(towrite | 0x80)
        else:
            res.append(towrite)
            break
    return bytes(res)


def decode_varint(data: bytes, offset: int) -> Tuple[Optional[int], int]:
    result = 0
    shift = 0
    while offset < len(data):
        b = data[offset]
        offset += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, offset
        shift += 7
        if shift > 64:
            return None, offset
    return None, offset


def decode_protobuf_dict(data: bytes) -> dict:
    result: Dict[str, Any] = {}
    offset = 0
    while offset < len(data):
        tag, offset = decode_varint(data, offset)
        if tag is None:
            break
        wire_type = tag & 0x07
        field_num = str(tag >> 3)
        if wire_type == 0:
            val, offset = decode_varint(data, offset)
            result[field_num] = {"type": "int", "data": val}
        elif wire_type == 2:
            length, offset = decode_varint(data, offset)
            if length is None or offset + length > len(data):
                break
            val_bytes = data[offset:offset + length]
            offset += length
            try:
                result[field_num] = {"type": "str", "data": val_bytes.decode("utf-8")}
            except Exception:
                result[field_num] = {"type": "bytes", "data": val_bytes}
        elif wire_type == 1:
            if offset + 8 > len(data):
                break
            offset += 8
        elif wire_type == 5:
            if offset + 4 > len(data):
                break
            offset += 4
        else:
            break
    return result


def create_proto(fields: Dict[Any, Any]) -> bytes:
    buf = bytearray()
    for fn in sorted(int(k) for k in fields.keys()):
        value = fields[fn] if fn in fields else fields.get(str(fn))
        if value is None:
            continue
        if isinstance(value, bool):
            buf.extend(encode_varint((fn << 3) | 0))
            buf.extend(encode_varint(int(value)))
        elif isinstance(value, int):
            buf.extend(encode_varint((fn << 3) | 0))
            buf.extend(encode_varint(value))
        elif isinstance(value, str):
            enc = value.encode("utf-8")
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(enc)))
            buf.extend(enc)
        elif isinstance(value, (bytes, bytearray)):
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(value)))
            buf.extend(value)
        elif isinstance(value, dict):
            sub = create_proto(value)
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(sub)))
            buf.extend(sub)
    return bytes(buf)


def _encrypt_aes(raw_bytes: bytes) -> bytes:
    return AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV).encrypt(pad(raw_bytes, AES.block_size))


def _save_device_entry(uid_key: str, device_id: str, client_ip: str, dev_tuple: Optional[Tuple[str, str, str, str]] = None) -> None:
    model, sys_sw, gpu_r, gpu_v = dev_tuple or random.choice(DEVICES)
    brand = model.split()[0] if model else "Xiaomi"
    with _FILE_LOCK:
        try:
            devs = {}
            if os.path.exists(DEVICES_FILE):
                with open(DEVICES_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        devs = d
            devs[str(uid_key)] = {
                "unique_device_id": device_id, "client_ip": client_ip,
                "brand": brand, "model": model,
                "gpu_renderer": gpu_r, "gpu_version": gpu_v,
                "system_software": sys_sw,
            }
            tmp = DEVICES_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(devs, f, indent=2)
            os.replace(tmp, DEVICES_FILE)
        except Exception:
            pass


# ==================== STYLISH NAME / PASSWORD ====================
_SUP_MAP = {
    "0": "\u2070", "1": "\u00B9", "2": "\u00B2", "3": "\u00B3",
    "4": "\u2074", "5": "\u2075", "6": "\u2076", "7": "\u2077",
    "8": "\u2078", "9": "\u2079",
}
RARE_FRAMES = [("么", "ツ"), ("乂", "乂"), ("乡", "乡"), ("★", "★"), ("✦", "✦"), ("⸙", "⸙"), ("⸙", "๛᭄"), ("๛᭄"), ("⸙"), ("★", "⸙"), ("★"), ("⸙", "★"), ("☯³⁴⁰")]


def generate_random_name(prefix: str = "PRN_CODEX_") -> str:
    """Stylish name: <PREFIX><superscript-digits> (optional rare frames)."""
    clean = re.sub(r'[^A-Za-z0-9_]', '', (prefix or "PRN_CODEX_").strip().rstrip("_"))
    stem = clean[:6].upper() if clean else "PRN_CODEX_"
    digits = "".join(random.choice(string.digits) for _ in range(4))
    sup = "".join(_SUP_MAP[c] for c in digits)
    if random.random() < 0.35:
        lg, rg = random.choice(RARE_FRAMES)
        return f"{lg}{stem}{sup[:3]}{rg}"[:14]
    return f"{stem}{sup}"[:14]


def generate_password(prefix: str = "PRN_CODEX_") -> str:
    """Password carries PRN_CODEX_ prefix, ≤ 64 chars."""
    pfx = (prefix or "").strip()
    hexpart = hashlib.sha256((str(uuid.uuid4()) + str(time.time())).encode()).hexdigest().upper()
    if pfx:
        return pfx + hexpart[:max(0, 64 - len(pfx))]
    return hexpart[:64]


def mask_password(pw: str) -> str:
    if not pw:
        return ""
    if len(pw) <= 8:
        return pw[:2] + "*" * max(0, len(pw) - 4) + pw[-2:]
    stars = min(12, max(4, len(pw) - 7))
    return pw[:3] + ("*" * stars) + pw[-4:]


def fetch_version_config(region: str = "BD", session: Optional[requests.Session] = None) -> Tuple[str, str, str, str, str]:
    reg = region.upper()
    if reg in _VERSION_CONFIG_CACHE:
        return _VERSION_CONFIG_CACHE[reg]
    app_version = "1.135.1"
    s = session or requests.Session()
    _ps_pkg = "com.garena.game.ffi" if reg == "IND" else "com.dts.freefireth"
    try:
        ps = s.get(f"https://play.google.com/store/apps/details?id={_ps_pkg}&hl=en&gl=US",
                   headers={"User-Agent": "Mozilla/5.0"}, timeout=3, verify=False)
        if ps.status_code == 200:
            matches = re.findall(r'\[\[\["(\d+\.\d+\.\d+)"\]\]', ps.text)
            if matches:
                best = max(matches, key=lambda v: tuple(int(x) for x in v.split(".")))
                if tuple(int(x) for x in best.split(".")) >= (1, 135, 1):
                    app_version = best
    except Exception:
        pass
    lang = Config.REGION_LANG.get(reg, "en")
    url = (f"https://version.ggwhitehawk.com/live/ver.php?version={app_version}"
           f"&lang={lang}&device=android&channel=android&appstore=googleplay"
           f"&region={reg}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0")
    res = ("OB56", "1.135.3", "https://loginbp.ppmainecoonghj.com/",
           "https://ffmconnect.ppmainecoonghj.com", app_version)
    try:
        r = s.get(url, timeout=5, verify=False)
        if r.status_code == 200:
            j = r.json()
            server_url = j.get("server_url") or "https://loginbp.ppmainecoonghj.com/"
            remote_version = j.get("remote_version") or "1.135.3"
            latest_release = j.get("latest_release_version") or "OB56"
            gops = [u.strip() for u in j.get("gop_url", "").split(";") if u.strip()]
            gop_1 = gops[0] if gops else "https://ffmconnect.ppmainecoonghj.com"
            if j.get("vercfg_sign") and reg not in _VERCFG_SIGN_CACHE:
                _VERCFG_SIGN_CACHE[reg] = str(j["vercfg_sign"])
            res = (latest_release, remote_version, server_url, gop_1, app_version)
    except Exception:
        pass
    _VERSION_CONFIG_CACHE[reg] = res
    return res


_REAL_CLIENT_PROFILE = {
    8:  "Android OS 13 / API-33 (TP1A.220624.014/00WW_3_39R)",
    9:  "Handheld", 10: "45412", 11: "WIFI", 12: 1280, 13: 720, 14: "360",
    15: "ARM64 FP ASIMD AES | 2352 | 8", 16: 5460,
        17: "Mali-G610",
        18: "OpenGL ES 3.2 v1.g18p0-01eac0.b33b817028390e264da1d545106aea44",
    24: "Handheld",
        25: "Nokia Nokia G10", 41: "45412",
        42: "WIFI",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 28294,
        61: 25314,
        62: 2268,
        64: 25442,
        65: 28294,
        66: 25442,
        67: 28294,
        74: "/data/app/~~-mErar03--5K0DUxMgnYfg==/com.garena.game.ffi-sfX3lzLuop7lL8lN15uj4Q==/lib/arm64",
        77: "c36f629f511d029e451d306176defc22|/data/app/~~-mErar03--5K0DUxMgnYfg==/com.garena.game.ffi-sfX3lzLuop7lL8lN15uj4Q==/base.apk",
    94: FIELD_94.encode("utf-8"),
    96: '{"cur_rate":[30,45,60],"support_etc2":false}',
            104: 33603,
        105: 1,
        106: "https://dl.cdn.freefiremobile.com/live/ABHotUpdates/|https://dl-core.cdn.freefiremobile.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685",
  
    107: DEFAULT_VERCFG_SIGN, 108: FIELD_108,
}


def build_login_and_data_payloads(
    access_token, open_id, platform, game_version,
    lang_code="en", region="BD", client_ip=None,
    device_id=None, device_profile=None, client_version_code=None,
):
    """Build MajorLogin/GetLoginData payloads with the major_login_pb2 profile."""
    reg_upper = (region or "BD").upper()
    plat_str = str(platform)
    plat_int = int(platform) if plat_str.isdigit() else 4
    device_id = device_id or "Google|5ac7e8a5-a5d9-4fd7-92d9-4e7a63e49874"
    if not client_ip or client_ip == "direct":
        client_ip = random.choice(REGIONAL_IPS.get(reg_upper, REGIONAL_IPS["BD"]))

    major_login = {
        3: datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        4: "free fire",
        5: 1,
        7: "1.135.3",
        8: "Android OS 13 / API-33 (TP1A.220624.014/00WW_3_39R)",
        9: "Handheld",
        10: "45412",
        11: "WIFI",
        12: 1280,
        13: 720,
        14: "360",
        15: "ARM64 FP ASIMD AES | 2352 | 8",
        16: 5460,
        17: "Mali-G610",
        18: "OpenGL ES 3.2 v1.g18p0-01eac0.b33b817028390e264da1d545106aea44",
        19: device_id,
        20: str(client_ip),
        21: lang_code or Config.REGION_LANG.get(reg_upper, "en"),
        22: str(open_id),
        23: plat_str,
        24: "Handheld",
        25: "Nokia Nokia G10",
        26: reg_upper,
        29: str(access_token),
        30: 1,
        41: "45412",
        42: "WIFI",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 28294,
        61: 25314,
        62: 2268,
        64: 25442,
        65: 28294,
        66: 25442,
        67: 28294,
        70: plat_int,
        73: 1,
        74: "/data/app/~~-mErar03--5K0DUxMgnYfg==/com.garena.game.ffi-sfX3lzLuop7lL8lN15uj4Q==/lib/arm64",
        76: 3,
        77: "c36f629f511d029e451d306176defc22|/data/app/~~-mErar03--5K0DUxMgnYfg==/com.garena.game.ffi-sfX3lzLuop7lL8lN15uj4Q==/base.apk",
        78: 3,
        79: 2,
        81: "64",
        83: "2019121492",
        85: 3,
        86: "OpenGLES2",
        87: 8191,
        88: 4,
        92: 3394,
        93: "android",
        94: FIELD_94.encode("utf-8") if isinstance(FIELD_94, str) else FIELD_94,
        95: 2000000,
        96: '{"cur_rate":[30,45,60],"support_etc2":false}',
        97: 1,
        98: 1,
        99: plat_str,
        100: plat_str,
        102: b"",
        104: 33603,
        105: 1,
        106: (
            "https://dl.cdn.freefiremobile.com/live/ABHotUpdates/"
            "|https://dl-core.cdn.freefiremobile.com/live/ABHotUpdates/"
            "|6a424c8e961f5b2ca2bb70259b5a2685"
        ),
        107: "1.4ef81b4991eb0446",
        108: FIELD_108,
    }

    get_login_data = dict(major_login)
    get_login_data[99] = "0"
    get_login_data[103] = 1

    enc_ml = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV).encrypt(
        pad(create_proto(major_login), AES.block_size)
    )
    enc_ld = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV).encrypt(
        pad(create_proto(get_login_data), AES.block_size)
    )
    return enc_ml, enc_ld


class GarenaClient:
    def __init__(self, session: Optional[requests.Session] = None):
        self.session = session or requests.Session()
        self.last_error = ""

    @staticmethod
    def _unity_headers(host_hdr: str, rver: str, auth_token: str = "") -> Dict[str, str]:
        hdrs = {
            "Host": host_hdr,
            "Accept": "*/*",
            "Accept-Encoding": "deflate, gzip",
            "Content-Type": "application/x-www-form-urlencoded",
            "ReleaseVersion": rver,
            "User-Agent": f"UnityPlayer/{Config.UNITY_VERSION} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "X-GA": "v1 1",
            "X-GA-SV": str(int(time.time())),
            "X-Unity-Version": Config.UNITY_VERSION,
        }
        if auth_token:
            hdrs["Authorization"] = f"Bearer {auth_token}"
        return hdrs

    def register_account(self, password: str, gop_url: str, app_version: str, retries: int = 3, status_cb=None) -> Optional[int]:
        global _LAST_REG_AT, _REG_COOLDOWN_UNTIL
        url = Config.URL_GUEST_REGISTER
        body = {"app_id": Config.APP_ID, "client_type": 2, "password": password, "source": 2}
        data_str = json.dumps(body, separators=(",", ":"))
        sig = hmac.new(Config.API_SECRET_KEY.encode(), data_str.encode(), hashlib.sha256).hexdigest()

        for att in range(retries):
            with _REG_LOCK:
                now = time.time()
                wait_until = max(_LAST_REG_AT + _REG_MIN_GAP + random.uniform(0.1, 0.5), _REG_COOLDOWN_UNTIL)
                if wait_until > now:
                    gap = wait_until - now
                    if gap > 2.0 and status_cb:
                        status_cb(f"⏳ Rate-limit wait {gap:.1f}s before next guest registration…")
                    time.sleep(gap)
                _LAST_REG_AT = time.time()

            headers = {
                "Host": "100067.connect.garena.com", "Accept": "application/json",
                "Accept-Encoding": "gzip", "Connection": "Keep-Alive",
                "Content-Type": "application/json; charset=utf-8",
                "User-Agent": random.choice(USER_AGENTS),
                "Authorization": f"Signature {sig}",
            }
            try:
                resp = self.session.post(url, headers=headers, data=data_str, verify=False, timeout=10)
                if resp.status_code == 200:
                    rj = resp.json()
                    uid = rj.get("data", {}).get("uid") or rj.get("uid")
                    if uid:
                        self.last_error = ""
                        return int(uid)
                    self.last_error = f"guest:register missing uid: {rj}"
                elif resp.status_code == 429 or "too_many_requests" in resp.text:
                    ra = resp.headers.get("Retry-After")
                    try:
                        wait_s = max(6.0, min(60.0, float(ra))) if ra else min(22.0, 6.0 * (att + 1))
                    except Exception:
                        wait_s = 8.0 * (att + 1)
                    with _REG_LOCK:
                        _REG_COOLDOWN_UNTIL = max(_REG_COOLDOWN_UNTIL, time.time() + wait_s)
                    self.last_error = f"429 error_too_many_requests (cooldown {wait_s:.0f}s)"
                    if status_cb:
                        status_cb(f"⚠ 429 rate-limit — backing off {wait_s:.0f}s…")
                    time.sleep(wait_s)
                    continue
                else:
                    self.last_error = f"guest:register HTTP {resp.status_code}: {resp.text[:120]}"
            except Exception as e:
                self.last_error = f"guest:register err: {e}"
            time.sleep(0.5 * (att + 1))
        return None

    def grant_token(self, uid: int, password: str, gop_url: str, app_version: str, retries: int = 3) -> Optional[Dict[str, Any]]:
        url = Config.URL_TOKEN_GRANT
        body = {"uid": uid, "password": password, "client_id": Config.APP_ID,
                "client_secret": Config.CLIENT_SECRET, "client_type": 2, "response_type": "token"}
        for att in range(retries):
            headers = {
                "Host": "100067.connect.garena.com", "Accept": "application/json",
                "Accept-Encoding": "gzip", "Connection": "Keep-Alive",
                "Content-Type": "application/json; charset=utf-8",
                "User-Agent": random.choice(USER_AGENTS),
            }
            try:
                resp = self.session.post(url, headers=headers, json=body, verify=False, timeout=10)
                if resp.status_code == 200:
                    rj = resp.json()
                    data = rj.get("data", {})
                    if "open_id" in data and "access_token" in data:
                        return data
                    self.last_error = f"token:grant bad body: {rj}"
                elif resp.status_code == 429:
                    time.sleep(3.0 * (att + 1))
                    continue
                else:
                    self.last_error = f"token:grant HTTP {resp.status_code}: {resp.text[:120]}"
            except Exception as e:
                self.last_error = f"token:grant err: {e}"
            time.sleep(0.3 * (att + 1))
        return None

    def major_register(self, release_v: str, access_token: str, open_id: str, name: str,
                       game_version: str, login_url: str, lang: str = "en", prefix: str = "PRN_CODEX_") -> Optional[str]:
        base = login_url.rstrip("/")
        url = f"{base}/MajorRegister"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0] or "loginbp.ppmainecoonghj.com"
        field14 = bytes(ord(c) ^ KEYSTREAM[i % 32] for i, c in enumerate(open_id))
        tag = (prefix or "PRN_CODEX_").strip().rstrip("_")
        tag = re.sub(r'[^A-Za-z0-9_]', '', tag)
        rand5 = lambda: "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
        fallback = f"{tag}_{rand5()}" if tag else f"FF_{rand5()}"
        candidates = [name, fallback, f"FF_{rand5()}"]
        seen = set()
        candidates = [c for c in candidates if not (c in seen or seen.add(c))]
        for cand in candidates:
            fields = {1: cand, 2: access_token, 3: open_id, 5: 102000007, 6: 4, 7: 1, 13: 1,
                      14: field14, 15: lang, 16: 2, 20: game_version, 21: 1, 22: FIELD_108}
            proto = create_proto(fields)
            cipher = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV)
            payload = cipher.encrypt(pad(proto, AES.block_size))
            for rver in [release_v or "OB56"]:
                hdrs = self._unity_headers(host_hdr, rver)
                for _ in range(2):
                    try:
                        with httpx.Client(verify=False, follow_redirects=True) as hx:
                            resp = hx.post(url, headers=hdrs, content=payload, timeout=10.0)
                        if resp.status_code == 200:
                            _HTTP_REL_OVERRIDE[host_hdr] = rver
                            return cand
                        body_low = resp.text.lower()
                        self.last_error = f"MajorRegister HTTP {resp.status_code}: {resp.text[:100]}"
                        if "dirty" in body_low or "exist" in body_low or "invalid" in body_low:
                            break
                        if resp.status_code in (401, 500):
                            break
                    except Exception as e:
                        self.last_error = f"MajorRegister err: {e}"
                    time.sleep(0.2)
        return None

    def major_login(self, payload: bytes, login_url: str, release_version: str, retries: int = 3) -> Optional[Dict[str, Any]]:
        base = login_url.rstrip("/")
        url = f"{base}/MajorLogin"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0] or "loginbp.ppmainecoonghj.com"
        for _ in range(retries):
            for rver in [release_version or "OB56"]:
                hdrs = self._unity_headers(host_hdr, rver)
                hdrs["Authorization"] = "Bearer"
                try:
                    with httpx.Client(verify=False, follow_redirects=True) as hx:
                        resp = hx.post(url, headers=hdrs, content=payload, timeout=8.0)
                    if resp.status_code in (401, 500):
                        self.last_error = f"MajorLogin HTTP {resp.status_code}: {resp.text[:100]}"
                        continue
                    if resp.status_code != 200 or len(resp.content) < 40:
                        self.last_error = f"MajorLogin HTTP {resp.status_code}: {resp.text[:100]}"
                        break
                    if b"Protection Bypass" in resp.content or b"account banned" in resp.content.lower():
                        return None
                    best, best_score, best_off = None, -1, 0
                    for offset in [0, 64, 48, 32, 80, 16, 128, 8, 96, 60, 56, 40, 24, 20, 12, 4]:
                        if offset >= len(resp.content):
                            continue
                        cand = decode_protobuf_dict(resp.content[offset:])
                        if not cand:
                            continue
                        keys = set(cand.keys())
                        has_jwt = ("8" in keys) or (8 in keys)
                        has_url = ("10" in keys) or (10 in keys)
                        score = len(cand) + (100 if has_jwt else 0) + (50 if has_url else 0)
                        if score > best_score:
                            best, best_score, best_off = cand, score, offset
                        if has_jwt and has_url:
                            break
                    if best and (("8" in best) or (8 in best)):
                        _HTTP_REL_OVERRIDE[host_hdr] = rver
                        best["__RAW_HEX__"] = resp.content.hex()
                        best["__OFFSET__"] = best_off
                        return best
                except Exception:
                    time.sleep(0.05)
        return None

    def choose_region(self, region: str, jwt_token: str, login_url: str, release_version: str) -> bool:
        region_code = region.upper()
        base = login_url.rstrip("/")
        url = f"{base}/ChooseRegion"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0] or "loginbp.ppmainecoonghj.com"
        proto = create_proto({1: region_code})
        cipher = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV)
        payload = cipher.encrypt(pad(proto, AES.block_size))
        for rver in [release_version or "OB56"]:
            hdrs = self._unity_headers(host_hdr, rver, jwt_token)
            try:
                with httpx.Client(verify=False, follow_redirects=True) as hx:
                    r = hx.post(url, headers=hdrs, content=payload, timeout=6.0)
                if r.status_code == 200:
                    _HTTP_REL_OVERRIDE[host_hdr] = rver
                    return True
                if r.status_code not in (401, 500):
                    return False
            except Exception:
                return False
        return False

    def choose_newbie_choice(self, access_token: str, jwt_token: str, login_url: str, release_version: str) -> bool:
        auth_token = jwt_token or access_token
        proto = create_proto({1: 1, 2: 1, 3: 1})
        cipher = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV)
        payload = cipher.encrypt(pad(proto, AES.block_size))
        base = login_url.rstrip("/")
        url = f"{base}/ChooseNewbieChoice"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0] or "loginbp.ppmainecoonghj.com"
        for rver in [release_version or "OB56"]:
            hdrs = self._unity_headers(host_hdr, rver, auth_token)
            try:
                with httpx.Client(verify=False, follow_redirects=True) as hx:
                    r = hx.post(url, headers=hdrs, content=payload, timeout=6.0)
                if r.status_code == 200:
                    _HTTP_REL_OVERRIDE[host_hdr] = rver
                    return True
                if r.status_code not in (401, 500):
                    return False
            except Exception:
                return False
        return False

    def get_login_data(self, payload: bytes, jwt_token: str, server_url: str, release_version: str) -> Optional[Dict[str, Any]]:
        base = server_url.rstrip("/")
        url = f"{base}/GetLoginData"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0]
        for rver in [release_version or "OB56"]:
            hdrs = self._unity_headers(host_hdr, rver, jwt_token)
            try:
                with httpx.Client(verify=False, follow_redirects=True) as hx:
                    resp = hx.post(url, headers=hdrs, content=payload, timeout=10.0)
                if resp.status_code in (401, 500):
                    continue
                if resp.status_code != 200 or len(resp.content) < 20:
                    return None
                for off in [0, 64, 48, 32, 16, 8, 4]:
                    if off >= len(resp.content):
                        continue
                    cand = decode_protobuf_dict(resp.content[off:])
                    if cand and any((k in cand or int(k) in cand) for k in ("6", "7", "14", "4", "1")):
                        _HTTP_REL_OVERRIDE[host_hdr] = rver
                        return cand
                return None
            except Exception:
                return None
        return None


def _save_account_record(data: Dict[str, Any], output_filename: Optional[str] = None) -> None:
    """Save credentials per server: account_bd.json / PRN_CODEX_bd.json / account_bd.txt"""
    region = str(data.get("region", "BD")).upper()
    credentials_file = region_account_file(region)
    full_data_file = output_filename or region_full_file(region)
    txt_file = region_txt_file(region)
    uid = str(data.get("uid", ""))
    password = str(data.get("password", ""))

    with _FILE_LOCK:
        def _load_list(filename):
            if not os.path.exists(filename):
                return []
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    content = json.load(f)
                return content if isinstance(content, list) else []
            except Exception:
                return []

        def _write_list(filename, items):
            tmp = filename + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(items, f, indent=2, ensure_ascii=False)
            os.replace(tmp, filename)

        # account_<region>.json : only UID + password
        credentials = _load_list(credentials_file)
        if not any(str(item.get("uid", "")) == uid for item in credentials if isinstance(item, dict)):
            credentials.append({"uid": uid, "password": password})
            try:
                _write_list(credentials_file, credentials)
            except Exception:
                pass

        # PRN_CODEX_<region>.json : full account data
        full_records = _load_list(full_data_file)
        if not any(str(item.get("uid", "")) == uid for item in full_records if isinstance(item, dict)):
            full_records.append(data)
            try:
                _write_list(full_data_file, full_records)
            except Exception:
                pass

        # account_<region>.txt : UID:password per line
        try:
            existing_uids = set()
            if os.path.exists(txt_file):
                with open(txt_file, "r", encoding="utf-8") as f:
                    for line in f:
                        parts = line.rstrip("\n").split(":", 1)
                        if parts:
                            existing_uids.add(parts[0])
            if uid not in existing_uids:
                with open(txt_file, "a", encoding="utf-8") as f:
                    f.write(f"{uid}:{password}\n")
        except Exception:
            pass


class AccountGenerator:
    @classmethod
    def create_one(cls, region: str = "BD", prefix: str = "PRN_CODEX_", session=None,
                   custom_password: Optional[str] = None, output_filename: Optional[str] = None,
                   active_mode: bool = True, callback=None) -> Optional[Dict[str, Any]]:
        """Original guest_generator sequential flow (no proxies, no external node)."""
        api = GarenaClient(session)

        def _gd(rj, k):
            if not rj:
                return None
            v = rj.get(str(k))
            if isinstance(v, dict) and "data" in v:
                return v["data"]
            if k in rj and not isinstance(rj[k], dict):
                return rj[k]
            if isinstance(v, dict):
                return v.get("data")
            return None

        release_v, game_version, login_url, gop_url, app_version = fetch_version_config(region, api.session)
        lang = Config.REGION_LANG.get(region.upper(), "en")

        for _attempt in range(2):
            try:
                password = custom_password or generate_password(Config.PASSWORD_PREFIX)

                # 1. Guest Registration (sequential)
                uid = api.register_account(password, gop_url, app_version, status_cb=callback)
                if not uid:
                    if callback and api.last_error:
                        callback(f"⚠ {api.last_error}")
                    if "429" in api.last_error:
                        break
                    continue

                # 2. Token Grant (sequential)
                tok = api.grant_token(uid, password, gop_url, app_version)
                if not tok:
                    if callback and api.last_error:
                        callback(f"⚠ {api.last_error}")
                    continue

                open_id = tok["open_id"]
                access_token = tok["access_token"]
                platform = tok.get("platform", 4)
                client_ip = random.choice(REGIONAL_IPS.get(region.upper(), REGIONAL_IPS["BD"]))
                device_id = f"Google|5ac7e8a5-a5d9-4fd7-92d9-4e7a63e49874"
                dev_tuple = random.choice(DEVICES)
                dev_prof = {
                    "model": dev_tuple[0], "system_software": dev_tuple[1],
                    "gpu_renderer": dev_tuple[2], "gpu_version": dev_tuple[3],
                }

                # 3. Stylish Name + MajorRegister
                nick = generate_random_name(prefix)
                mreg_nick = api.major_register(release_v, access_token, open_id, nick,
                                               Config.GAME_VERSION, login_url, lang, prefix=prefix)
                if not mreg_nick:
                    if callback and api.last_error:
                        callback(f"⚠ {api.last_error}")
                    continue
                nick = mreg_nick

                eff_rel = release_v or "OB56"
                eff_gv = Config.GAME_VERSION
                eff_cvc = Config.GAME_VERSION_CODE

                # 4. MajorLogin
                res_json = None
                lp = None
                for _la in range(3):
                    mp, lp_new = build_login_and_data_payloads(
                        access_token, open_id, platform, eff_gv, lang, region,
                        client_ip, device_id=device_id, device_profile=dev_prof,
                        client_version_code=eff_cvc)
                    lp = lp_new
                    res_json = api.major_login(mp, login_url, eff_rel)
                    if res_json and (("8" in res_json) or (8 in res_json)):
                        break
                    time.sleep(0.01)

                if not res_json:
                    if callback and api.last_error:
                        callback(f"⚠ {api.last_error}")
                    continue

                jwt_token = _gd(res_json, 8)
                server_url_raw = _gd(res_json, 10)
                account_id = _gd(res_json, 1)
                if not jwt_token:
                    continue

                # ChooseRegion if server_url missing
                if not server_url_raw:
                    api.choose_region(region, jwt_token, login_url, eff_rel)
                    for _la2 in range(3):
                        mp2, lp2 = build_login_and_data_payloads(
                            access_token, open_id, platform, eff_gv, lang, region,
                            client_ip, device_id=device_id, device_profile=dev_prof,
                            client_version_code=eff_cvc)
                        res_json2 = api.major_login(mp2, login_url, eff_rel)
                        if res_json2 and (("10" in res_json2) or (10 in res_json2)):
                            res_json = res_json2
                            lp = lp2
                            break
                        time.sleep(0.01)
                    jwt_token = _gd(res_json, 8) or jwt_token
                    server_url_raw = _gd(res_json, 10)
                    account_id = _gd(res_json, 1) or account_id

                if not server_url_raw:
                    continue
                if region.upper() == "IND" and ("client.ind.freefiremobile.com" in str(server_url_raw)
                                                or "ppmainecoonghj.com" in str(server_url_raw)):
                    server_url_raw = "https://clientbp.freefireind.in"

                # Extract aes_ak / iv_i
                server_time = _gd(res_json, 21)
                aes_ak = _gd(res_json, 22)
                iv_i = _gd(res_json, 23)
                if "__RAW_HEX__" in res_json and "__OFFSET__" in res_json:
                    try:
                        _raw = bytes.fromhex(res_json["__RAW_HEX__"])[int(res_json["__OFFSET__"]):]
                        _off = 0
                        _rf = {}
                        while _off < len(_raw):
                            _tag, _off = decode_varint(_raw, _off)
                            if _tag is None: break
                            _fn, _wt = _tag >> 3, _tag & 7
                            if _wt == 0: _, _off = decode_varint(_raw, _off)
                            elif _wt == 2:
                                _ln, _off = decode_varint(_raw, _off)
                                if _ln is None or _off + _ln > len(_raw): break
                                _rf[_fn] = _raw[_off:_off + _ln]; _off += _ln
                            elif _wt == 1: _off += 8
                            elif _wt == 5: _off += 4
                            else: break
                        if isinstance(_rf.get(22), (bytes, bytearray)) and len(_rf[22]) == 16:
                            aes_ak = _rf[22]
                        if isinstance(_rf.get(23), (bytes, bytearray)) and len(_rf[23]) == 16:
                            iv_i = _rf[23]
                    except Exception:
                        pass
                ak_hex = (aes_ak.hex() if isinstance(aes_ak, (bytes, bytearray)) else
                          (str(aes_ak).encode("latin1").hex() if isinstance(aes_ak, str) and len(aes_ak) == 16
                           else (str(aes_ak) if aes_ak else "")))
                iv_hex = (iv_i.hex() if isinstance(iv_i, (bytes, bytearray)) else
                          (str(iv_i).encode("latin1").hex() if isinstance(iv_i, str) and len(iv_i) == 16
                           else (str(iv_i) if iv_i else "")))
                st_val = int(server_time) if (server_time and str(server_time).isdigit()) else int(time.time())

                level = 1
                exp = 0
                func_addrs = "" if region.upper() == "IND" else "202.81.106.94:39699"
                info_addrs = "" if region.upper() == "IND" else "202.81.106.13:39801"

                if active_mode:
                    # GetLoginData
                    try:
                        ld_data = api.get_login_data(lp, jwt_token, server_url_raw, eff_rel)
                        if ld_data:
                            def _gf(f, d=None):
                                v = ld_data.get(str(f), {}).get("data")
                                return v if v is not None else d
                            level = int(_gf(6, 2) or 2)
                            exp = int(_gf(7, 48) or 48)
                            nick = _gf(4, nick) or nick
                            func_addrs = _gf(14, func_addrs) or func_addrs
                            info_addrs = _gf(32, info_addrs) or info_addrs
                            acc_id_ld = _gf(1)
                            if acc_id_ld:
                                account_id = acc_id_ld
                        else:
                            level = 2
                            exp = 48
                    except Exception:
                        level = 2
                        exp = 48

                    # Newbie Choice
                    try:
                        api.choose_newbie_choice(access_token, jwt_token, login_url, eff_rel)
                    except Exception:
                        pass

                    record = {
                        "uid": str(uid), "password": password,
                        "account_id": str(account_id or ""),
                        "name": nick, "region": region.upper(),
                        "date_created": now_str(), "jwt_token": jwt_token,
                        "server_url": server_url_raw,
                        "functional_addrs": func_addrs,
                        "informational_addrs": info_addrs,
                        "open_id": open_id, "platform": str(platform),
                        "access_token": access_token, "server_time": st_val,
                        "aes_ak": ak_hex, "iv_i": iv_hex,
                        "release_version": eff_rel, "client_version": eff_gv,
                        "client_version_code": eff_cvc,
                        "activation": True, "activated": True,
                        "status": "ACTIVE",
                        "password_source": "custom" if custom_password else "generated",
                        "level": level, "exp": exp,
                        "bio": None, "bio_status": False,
                    }
                else:
                    record = {
                        "uid": str(uid), "password": password,
                        "account_id": str(account_id or ""),
                        "name": nick, "region": region.upper(),
                        "date_created": now_str(), "jwt_token": jwt_token,
                        "server_url": server_url_raw,
                        "functional_addrs": "202.81.106.94:39699",
                        "informational_addrs": "202.81.106.13:39801",
                        "open_id": open_id, "platform": str(platform),
                        "access_token": access_token, "server_time": st_val,
                        "aes_ak": ak_hex, "iv_i": iv_hex,
                        "release_version": eff_rel, "client_version": eff_gv,
                        "client_version_code": eff_cvc,
                        "activation": False, "activated": False,
                        "status": "NON-ACTIVE",
                        "password_source": "custom" if custom_password else "generated",
                        "level": 1, "exp": 0,
                        "bio": None, "bio_status": False,
                    }

                _save_account_record(record, output_filename)
                return record

            except Exception:
                time.sleep(0.1)

        return None

    @classmethod
    def generate_batch(cls, count: int = 4, region: str = "BD", prefix: str = "PRN_CODEX_",
                       active_mode: bool = True, callback=None) -> List[Dict[str, Any]]:
        """Streaming batch — each completed account prints its card immediately with a fresh color."""
        results: List[Dict[str, Any]] = []
        results_lock = threading.Lock()
        counter_lock = threading.Lock()
        success_counter = [0]

        def _emit(msg):
            if callback:
                callback(msg)

        mode_label = "ACTIVE" if active_mode else "NON-ACTIVE"
        ascii_cut(f"GENERATING · {region.upper()} · {mode_label}")
        _emit(f"🚀 Starting PRN_CODEX {mode_label} Generation | count={count} | region={region} | prefix='{prefix or '(random)'}'")
        _emit(f"📁 Save → {region_account_file(region)} | {region_full_file(region)}")

        def _worker(idx):
            _emit(f"🔄 [Account {idx}/{count}] generating guest credentials…")
            for attempt in range(2):
                acc = cls.create_one(region=region, prefix=prefix,
                                     active_mode=active_mode, callback=_emit)
                if isinstance(acc, dict):
                    with counter_lock:
                        success_counter[0] += 1
                        n = success_counter[0]
                    print_account_box(n, acc)
                    with results_lock:
                        results.append(acc)
                    return acc
                if attempt == 0:
                    _emit(f"⚠ [Account {idx}/{count}] retrying…")
            _emit(f"⚠ [Account {idx}/{count}] failed after 2 attempts")
            return None

        max_workers = min(max(1, count), 4)
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = [pool.submit(_worker, idx) for idx in range(1, count + 1)]
            for fut in as_completed(futures):
                try:
                    fut.result()
                except Exception:
                    pass

        _emit(f"🏁 Batch finished — {len(results)}/{count}")
        return results


# ==================== TERMUX UI ====================
def clear_screen():
    os.system("clear" if os.name != "nt" else "cls")


def print_banner():
    """RGB + ASCII art banner."""
    ascii_art = r"""
██████╗ ██████╗ ███╗   ██╗     ██████╗ ██████╗ ██████╗ ███████╗██╗  ██╗
██╔══██╗██╔══██╗████╗  ██║    ██╔════╝██╔═══██╗██╔══██╗██╔════╝╚██╗██╔╝
██████╔╝██████╔╝██╔██╗ ██║    ██║     ██║   ██║██║  ██║█████╗   ╚███╔╝ 
██╔═══╝ ██╔══██╗██║╚██╗██║    ██║     ██║   ██║██║  ██║██╔══╝   ██╔██╗ 
██║     ██║  ██║██║ ╚████║    ╚██████╗╚██████╔╝██████╔╝███████╗██╔╝ ██╗
╚═╝     ╚═╝  ╚═╝╚═╝  ╚═══╝     ╚═════╝ ╚═════╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝
"""
    print()
    for i, line in enumerate(ascii_art.strip("\n").splitlines()):
        # gradient cyan -> magenta
        t = i / max(1, 5)
        r = int(0 + 180 * t)
        g = int(220 - 80 * t)
        b = int(255 - 40 * t)
        print(rgb_text(line, r, g, b, bold=True))

    print()
    print(rgb_text("  ════════════════════════════════════════════════════════════", 0, 255, 200))
    print(rgb_text("     ⚡  PRN CODEX  ·  FREE FIRE OB56 GUEST GENERATOR  ⚡", 255, 80, 180, bold=True))
    print(rgb_text("  ════════════════════════════════════════════════════════════", 0, 255, 200))
    print()
    print(rgb_text("  👨‍💻  Developer   : ", 180, 180, 255) + rgb_text("PRN CODEX", 255, 50, 150, bold=True))
    print(rgb_text("  📱  Telegram    : ", 180, 180, 255) + rgb_text("@prncodexxx", 0, 220, 255, bold=True))
    print(rgb_text("  🌍  Regions     : ", 180, 180, 255) + rgb_text("16 Servers (BD IND SG ID TH VN MY PH...)", 120, 255, 180))
    print(rgb_text("  ✏️   Name Prefix : ", 180, 180, 255) + rgb_text("Custom / PRN_CODEX_", 255, 220, 80))
    print(rgb_text("  ♻️   Auto Active : ", 180, 180, 255) + rgb_text("IND only", 80, 255, 120))
    print(rgb_text("  🎨  Style       : ", 180, 180, 255) + rainbow_text("RGB Color Cards"))
    print(rgb_text("  ════════════════════════════════════════════════════════════", 0, 255, 200))
    print()


def open_telegram_channel():
    """Open Telegram channel in browser / Telegram app."""
    url = "https://t.me/prncodexxx"
    try:
        # Termux-friendly open
        if os.path.exists("/data/data/com.termux"):
            os.system(f'termux-open-url "{url}" >/dev/null 2>&1 || am start -a android.intent.action.VIEW -d "{url}" >/dev/null 2>&1')
        else:
            webbrowser.open(url)
    except Exception:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    return url


def force_telegram_join():
    """Force Telegram channel join gate before tool runs."""
    clear_screen()
    print_banner()

    url = "https://t.me/prncodexxx"
    print(rgb_text("  ┌──────────────────────────────────────────────────────────┐", 255, 60, 120))
    print(rgb_text("  │", 255, 60, 120) + rgb_text("   🔒  TELEGRAM CHANNEL REQUIRED  🔒", 255, 220, 50, bold=True) + rgb_text("              │", 255, 60, 120))
    print(rgb_text("  └──────────────────────────────────────────────────────────┘", 255, 60, 120))
    print()
    print(rgb_text("  Opening channel automatically...", 0, 220, 255))
    print(rgb_text(f"  Link : {url}", 180, 255, 220, bold=True))
    print()
    open_telegram_channel()
    time.sleep(1.2)

    while True:
        print()
        print(rgb_text("  ╔════════════════════════════════════════════════════════╗", 120, 80, 255))
        print(rgb_text("  ║", 120, 80, 255) + rgb_text("              SELECT AN OPTION", 255, 255, 255, bold=True) + rgb_text("                      ║", 120, 80, 255))
        print(rgb_text("  ╠════════════════════════════════════════════════════════╣", 120, 80, 255))
        print(rgb_text("  ║", 120, 80, 255) + rgb_text("   1. JOIN TELEGRAM CHANNEL", 0, 255, 180, bold=True) + rgb_text("                       ║", 120, 80, 255))
        print(rgb_text("  ║", 120, 80, 255) + rgb_text("   2. I ALREADY JOIN TELEGRAM", 255, 200, 50, bold=True) + rgb_text("                     ║", 120, 80, 255))
        print(rgb_text("  ╚════════════════════════════════════════════════════════╝", 120, 80, 255))
        print()
        choice = input(rgb_text("  » Choose [1/2] : ", 0, 220, 255, bold=True)).strip()

        if choice == "1":
            print()
            print(rgb_text("  🔗 Redirecting to Telegram channel...", 0, 255, 200, bold=True))
            print(rgb_text(f"  {url}", 255, 255, 255, bold=True))
            open_telegram_channel()
            print(rgb_text("  ✅ Link opened. Join the channel, then choose option 2.", 120, 255, 120))
            time.sleep(1.0)
            continue
        elif choice == "2":
            print()
            print(rgb_text("  ✅ Thanks for joining! Starting generator...", 80, 255, 140, bold=True))
            time.sleep(0.8)
            clear_screen()
            print_banner()
            return
        else:
            print(rgb_text("  ⚠  Invalid choice. Enter 1 or 2 only.", 255, 80, 80))


def _ask(prompt_text, default=""):
    try:
        v = input(col("  » ", C.BCYN, C.B) + col(prompt_text, C.BWHT, C.B)
                  + (col(f" [{default}]", C.D) if default else "")
                  + col(" : ", C.BCYN, C.B)).strip()
        return v if v else default
    except EOFError:
        return default


def prompt_count():
    while True:
        v = _ask("How many accounts needed?", "10")
        try:
            n = int(v)
            if 1 <= n <= 50:
                return n
            print(col("  ⚠  Enter 1-50", C.YEL))
        except ValueError:
            print(col("  ⚠  Invalid number", C.RED))


def prompt_region():
    """Numbered menu of all 16 Free Fire servers."""
    ascii_cut("SELECT SERVER / REGION")
    print()
    # two-column menu
    for i, (code, name) in enumerate(ALL_SERVERS, 1):
        num = rgb_text(f"  {i:>2}.", 0, 220, 255, bold=True)
        code_c = rgb_text(f" {code:<4}", 255, 80, 180, bold=True)
        name_c = rgb_text(f" — {name}", 180, 255, 200)
        print(f"{num}{code_c}{name_c}")
    print()
    while True:
        v = _ask("Choose server number or code", "2").strip().upper()
        # number?
        if v.isdigit():
            n = int(v)
            if 1 <= n <= len(ALL_SERVERS):
                code = ALL_SERVERS[n - 1][0]
                print(rgb_text(f"  ✅ Selected: {code} — {ALL_SERVERS[n-1][1]}", 80, 255, 140, bold=True))
                return code
            print(rgb_text(f"  ⚠  Enter 1-{len(ALL_SERVERS)}", 255, 180, 50))
            continue
        # code?
        if v in SERVER_CODES:
            name = dict(ALL_SERVERS).get(v, v)
            print(rgb_text(f"  ✅ Selected: {v} — {name}", 80, 255, 140, bold=True))
            return v
        print(rgb_text("  ⚠  Invalid. Enter number (1-16) or region code.", 255, 80, 80))


def prompt_name_prefix():
    return _ask("Account name prefix (blank = Default)", "PRN_CODEX").strip()


def prompt_active():
    return _ask("Active mode? (Y/n)", "Y").lower() != "n"


def print_account_box(idx: int, acc: Dict[str, Any]):
    """Colorful boxed card — border/labels rotate per account."""
    palette = _next_card_color()
    border = palette["border"]
    lbl_color = palette["label"]
    W = 61
    status = str(acc.get("status", "UNKNOWN"))
    if status == "ACTIVE":
        badge = col(f" {status} ", C.B, C.BWHT, C.BG_GRN)
    else:
        badge = col(f" {status} ", C.B, C.BWHT, C.BG_MAG)

    with _PRINT_LOCK:
        print()
        print(col("╭" + "─" * W + "╮", border))
        title = col(f"  ✅ ACCOUNT #{idx}   ", C.B, C.BWHT) + badge
        print(col("│", border) + _pad_visible(title, W) + col("│", border))
        print(col("├" + "─" * W + "┤", border))
        rows = [
            ("Garena UID",  str(acc.get("uid", "")),            C.BCYN),
            ("Password",    mask_password(str(acc.get("password", ""))), C.BYEL),
            ("Name",        str(acc.get("name", "")),           C.BGRN),
            ("Game UID",    str(acc.get("account_id", "")),     C.BGRN),
            ("Region",      str(acc.get("region", "")),         C.BMAG),
            ("Level / EXP", f"{acc.get('level', 1)} / {acc.get('exp', 0)}", C.WHT),
            ("Release",     str(acc.get("release_version", "")), C.WHT),
            ("Created",     str(acc.get("date_created", "")),   C.D),
        ]
        for label, val, vc in rows:
            lbl_colored = col(f"{label:<12}", lbl_color)
            line = f"  {lbl_colored}{col(':', C.D)} {col(val, vc)}"
            print(col("│", border) + _pad_visible(line, W) + col("│", border))
        print(col("╰" + "─" * W + "╯", border))
        print()


def main():
    force_telegram_join()

    count = prompt_count()
    region = prompt_region()
    name_prefix = prompt_name_prefix()
    active_mode = prompt_active()

    print()
    ascii_cut("START GENERATION")
    print(rgb_text(f"  🚀 Accounts : {count}", 0, 255, 200, bold=True))
    print(rgb_text(f"  🌍 Region   : {region}", 255, 100, 200, bold=True))
    print(rgb_text(f"  ✏️  Prefix   : {name_prefix or '(random)'}", 255, 220, 80, bold=True))
    print(rgb_text(f"  ♻️  Active   : {active_mode}", 120, 255, 140, bold=True))
    print(rgb_text(f"  📁 Output   : account_{region.lower()}.json", 180, 200, 255, bold=True))
    print()

    def _cb(msg):
        with _PRINT_LOCK:
            if msg.startswith("🔄"):
                print("  " + col(msg, C.BCYN), flush=True)
            elif msg.startswith("⚠"):
                print("  " + col(msg, C.YEL), flush=True)
            elif msg.startswith("🚀"):
                print("  " + col(msg, C.BMAG, C.B), flush=True)
            elif msg.startswith("🏁"):
                print("  " + col(msg, C.BGRN, C.B), flush=True)
            else:
                print("  " + col(msg, C.WHT), flush=True)

    try:
        results = AccountGenerator.generate_batch(
            count=count, region=region, prefix=name_prefix,
            active_mode=active_mode, callback=_cb,
        )
    except KeyboardInterrupt:
        _STOP_GLOBAL.set()
        print(col("\n  ⛔ Cancelled by user.", C.BG_RED, C.B))
        results = []

    print()
    print(rgb_text(f"  🎉 DONE — {len(results)}/{count} accounts generated", 80, 255, 140, bold=True))
    print()
    ascii_cut("DONE")
    print(rgb_text(f"  📁 Credentials → {region_account_file(region)}", 255, 220, 80, bold=True))
    print(rgb_text(f"  📁 Full data   → {region_full_file(region)}", 255, 220, 80, bold=True))
    print(rgb_text(f"  📁 Text dump    → {region_txt_file(region)}", 255, 220, 80, bold=True))
    print()
    print(rgb_text("  👨‍💻 Developed by PRN CODEX  ·  @prncodexxx", 255, 80, 180, bold=True))
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(col("\n  ⛔ Cancelled by user.", C.BG_RED, C.B))
        sys.exit(0)