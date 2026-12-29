#!/usr/bin/env python3
"""Seasonal GitHub Profile README builder for e-laniakea.

Resolves the active holiday (Gregorian + Chinese Lunar in Asia/Shanghai UTC+8),
generates Light & Dark Hero and Engineering Matrix SVGs, updates marker blocks
in README.md (badges + cache-busted snake URLs), and exports theme metadata for
GitHub Actions ($GITHUB_OUTPUT).
"""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Tuple

from lunar import solar_to_lunar
from themes import THEMES

CST = timezone(timedelta(hours=8))
REPO_ROOT = Path(__file__).resolve().parent.parent


def resolve_theme(target: date, override: str = "auto") -> Tuple[str, Dict[str, str]]:
    """Determine theme ID and dynamic placeholder tokens for a given CST date."""
    # Dynamic New Year target year: Dec -> next year, Jan..Nov -> current year
    ny_year = target.year + 1 if target.month == 12 else target.year
    tokens = {
        "YEAR": str(ny_year),
        "PREV_YEAR": str(ny_year - 1),
        "STAR_TAG": "QIXI 07.07",
        "STAR_HEX": "0x0707",
    }

    if override and override != "auto":
        if override not in THEMES:
            raise ValueError(f"Unknown theme '{override}'. Valid: {sorted(THEMES.keys())}")
        if override == "qixi" and target.month == 2 and target.day == 14:
            tokens["STAR_TAG"] = "VALENTINE 02.14"
            tokens["STAR_HEX"] = "0x0214"
        return override, tokens

    lunar = solar_to_lunar(target)
    m, d = target.month, target.day

    # 1. Chinese Lunar Holidays (non-leap months)
    if lunar is not None:
        _, lm, ld, is_leap = lunar
        if not is_leap:
            if (lm == 12 and ld >= 28) or (lm == 1 and 1 <= ld <= 15):
                return "cny", tokens
            if lm == 8 and 13 <= ld <= 16:
                return "midautumn", tokens
            if lm == 5 and 3 <= ld <= 6:
                return "dragonboat", tokens

    # 2. Gregorian Holidays
    if (m == 12 and d == 31) or (m == 1 and 1 <= d <= 3):
        return "newyear", tokens
    if m == 12 and 20 <= d <= 26:
        return "christmas", tokens
    if m == 10 and 1 <= d <= 7:
        return "national", tokens
    if m == 10 and d == 24:
        return "prog1024", tokens
    if (m == 10 and d >= 28) or (m == 11 and d == 1):
        return "halloween", tokens

    # 3. Qixi (Lunar 07/06-07/07) & Valentine's Day (02/14 outside CNY)
    if m == 2 and d == 14:
        tokens["STAR_TAG"] = "VALENTINE 02.14"
        tokens["STAR_HEX"] = "0x0214"
        return "qixi", tokens
    if lunar is not None:
        _, lm, ld, is_leap = lunar
        if not is_leap and lm == 7 and 6 <= ld <= 7:
            return "qixi", tokens

    # 4. Spring Sakura / Qingming Window
    if (m == 3 and d >= 20) or (m == 4 and d <= 10):
        return "sakura", tokens

    return "default", tokens


def _fmt(text: str, tokens: Dict[str, str]) -> str:
    for k, v in tokens.items():
        text = text.replace("{" + k + "}", v)
    return text


def build_motif(motif: str, is_light: bool, tokens: Dict[str, str]) -> str:
    if motif == "constellation":
        c1 = "#0284c7" if is_light else "#38bdf8"
        c2 = "#4f46e5" if is_light else "#818cf8"
        c3 = "#059669" if is_light else "#34d399"
        op = "0.24" if is_light else "0.18"
        return (
            f'  <g stroke="{c1}" stroke-opacity="{op}" stroke-width="1" fill="none">\n'
            f'    <path d="M 380 34 Q 445 62 502 44 T 520 95"/>\n'
            f'    <path d="M 445 62 L 472 118 L 506 140"/>\n'
            f'    <circle cx="380" cy="34" r="2.2" fill="{c1}" fill-opacity="0.45"/>\n'
            f'    <circle cx="445" cy="62" r="2.8" fill="{c2}" fill-opacity="0.55"/>\n'
            f'    <circle cx="502" cy="44" r="2" fill="{c3}" fill-opacity="0.5"/>\n'
            f'    <circle cx="472" cy="118" r="2.2" fill="{c1}" fill-opacity="0.4"/>\n'
            f"  </g>"
        )

    if motif == "christmas":
        snow = "#38bdf8" if is_light else "#f8fafc"
        snow_op = "0.65" if is_light else "0.75"
        wire = "#86efac" if is_light else "#1f4d3a"
        t1 = "#16a34a" if is_light else "#14532d"
        star = "#f59e0b" if is_light else "#fde047"
        o1, o2, o3 = ("0.28", "0.24", "0.22") if is_light else ("0.7", "0.55", "0.5")
        return (
            f'  <path d="M 350 2 Q 405 19 460 6 T 520 12" fill="none" stroke="{wire}" stroke-width="1.3"/>\n'
            f'  <circle class="twk1" cx="378" cy="10" r="3.2" fill="#ef4444"/>\n'
            f'  <circle class="twk2" cx="412" cy="14" r="3.2" fill="#f59e0b"/>\n'
            f'  <circle class="twk3" cx="448" cy="9" r="3.2" fill="#22c55e"/>\n'
            f'  <circle class="twk1" cx="486" cy="9" r="3.2" fill="#0ea5e9"/>\n'
            f'  <g transform="translate(432, 22)">\n'
            f'    <polygon points="36,16 14,52 58,52" fill="{t1}" fill-opacity="{o1}" stroke="#22c55e" stroke-opacity="0.65" stroke-width="1.1"/>\n'
            f'    <polygon points="36,34 8,74 64,74" fill="#15803d" fill-opacity="{o2}" stroke="#16a34a" stroke-opacity="0.6" stroke-width="1.1"/>\n'
            f'    <polygon points="36,54 2,96 70,96" fill="{t1}" fill-opacity="{o3}" stroke="#15803d" stroke-opacity="0.55" stroke-width="1.1"/>\n'
            f'    <rect x="31" y="96" width="10" height="10" rx="1.5" fill="#92400e"/>\n'
            f'    <polygon class="twk2" points="36,4 39,11 46,12 40,16 42,23 36,19 30,23 32,16 26,12 33,11" fill="{star}"/>\n'
            f'    <circle class="twk1" cx="28" cy="46" r="2.7" fill="#ef4444"/>\n'
            f'    <circle class="twk3" cx="44" cy="64" r="2.7" fill="#f59e0b"/>\n'
            f'    <circle class="twk2" cx="22" cy="82" r="2.7" fill="#0284c7"/>\n'
            f'    <circle class="twk1" cx="50" cy="84" r="2.7" fill="#dc2626"/>\n'
            f"  </g>\n"
            f'  <g clip-path="url(#cardClip)" fill="{snow}" opacity="{snow_op}">\n'
            f'    <g class="fall1"><circle cx="88" cy="10" r="2.4"/><circle cx="340" cy="4" r="2"/><circle cx="502" cy="16" r="2.6"/><circle cx="848" cy="8" r="2.1"/></g>\n'
            f'    <g class="fall2"><circle cx="195" cy="0" r="1.9"/><circle cx="422" cy="14" r="2.5"/><circle cx="660" cy="4" r="1.8"/><circle cx="882" cy="18" r="2.2"/></g>\n'
            f'    <g class="fall3"><circle cx="385" cy="0" r="2.6"/><circle cx="485" cy="10" r="1.9"/><circle cx="280" cy="12" r="2.2"/></g>\n'
            f"  </g>"
        )

    if motif == "cny":
        spark = "#d97706" if is_light else "#fde047"
        gold = "#d97706" if is_light else "#fbbf24"
        txt = "#fffbeb" if is_light else "#fef08a"
        return (
            f'  <g class="fw1" stroke="{spark}" stroke-width="1.5" stroke-linecap="round">\n'
            f'    <line x1="382" y1="54" x2="382" y2="63"/><line x1="382" y1="81" x2="382" y2="90"/>\n'
            f'    <line x1="364" y1="72" x2="373" y2="72"/><line x1="391" y1="72" x2="400" y2="72"/>\n'
            f'    <line x1="369" y1="59" x2="376" y2="66"/><line x1="388" y1="78" x2="395" y2="85"/>\n'
            f'    <line x1="395" y1="59" x2="388" y2="66"/><line x1="376" y1="78" x2="369" y2="85"/>\n'
            f"  </g>\n"
            f'  <g class="sway1">\n'
            f'    <line x1="422" y1="2" x2="422" y2="26" stroke="{gold}" stroke-width="1.5"/>\n'
            f'    <rect x="413" y="25" width="18" height="4.5" rx="1.5" fill="{gold}"/>\n'
            f'    <ellipse cx="422" cy="48" rx="19" ry="20" fill="#dc2626" stroke="{gold}" stroke-width="1.4"/>\n'
            f'    <ellipse cx="422" cy="48" rx="10" ry="20" fill="none" stroke="#fde047" stroke-opacity="0.6" stroke-width="1"/>\n'
            f'    <text x="422" y="53" text-anchor="middle" class="sans" font-size="13" font-weight="800" fill="{txt}">福</text>\n'
            f'    <rect x="414" y="67" width="16" height="4" rx="1.5" fill="{gold}"/>\n'
            f'    <line x1="418" y1="71" x2="417" y2="88" stroke="{gold}" stroke-width="1.3"/>\n'
            f'    <line x1="422" y1="71" x2="422" y2="92" stroke="#dc2626" stroke-width="1.5"/>\n'
            f'    <line x1="426" y1="71" x2="427" y2="88" stroke="{gold}" stroke-width="1.3"/>\n'
            f"  </g>\n"
            f'  <g class="sway2">\n'
            f'    <line x1="484" y1="2" x2="484" y2="40" stroke="{gold}" stroke-width="1.3"/>\n'
            f'    <rect x="477" y="39" width="14" height="4" rx="1.5" fill="{gold}"/>\n'
            f'    <ellipse cx="484" cy="57" rx="15" ry="16" fill="#b91c1c" stroke="{gold}" stroke-width="1.2"/>\n'
            f'    <text x="484" y="61" text-anchor="middle" class="sans" font-size="11" font-weight="800" fill="{txt}">春</text>\n'
            f'    <rect x="478" y="72" width="12" height="3.5" rx="1.5" fill="{gold}"/>\n'
            f'    <line x1="484" y1="75" x2="484" y2="92" stroke="{gold}" stroke-width="1.4"/>\n'
            f"  </g>"
        )

    if motif == "newyear":
        c1 = "#d97706" if is_light else "#fde047"
        c2 = "#4f46e5" if is_light else "#38bdf8"
        c3 = "#c026d3" if is_light else "#e879f9"
        yr = tokens["YEAR"]
        op = "0.6" if is_light else "0.45"
        return (
            f'  <g class="fwA" stroke="{c1}" stroke-width="1.9" stroke-linecap="round">\n'
            f'    <line x1="432" y1="30" x2="432" y2="44"/><line x1="432" y1="80" x2="432" y2="94"/>\n'
            f'    <line x1="400" y1="62" x2="414" y2="62"/><line x1="450" y1="62" x2="464" y2="62"/>\n'
            f'    <line x1="409" y1="39" x2="419" y2="49"/><line x1="445" y1="75" x2="455" y2="85"/>\n'
            f'    <line x1="455" y1="39" x2="445" y2="49"/><line x1="419" y1="75" x2="409" y2="85"/>\n'
            f'    <circle cx="432" cy="62" r="26" fill="none" stroke="{c2}" stroke-width="1.1" stroke-dasharray="2 6"/>\n'
            f"  </g>\n"
            f'  <g class="fwB" stroke="{c3}" stroke-width="1.7" stroke-linecap="round">\n'
            f'    <line x1="486" y1="72" x2="486" y2="83"/><line x1="486" y1="109" x2="486" y2="120"/>\n'
            f'    <line x1="462" y1="96" x2="473" y2="96"/><line x1="499" y1="96" x2="510" y2="96"/>\n'
            f'    <line x1="469" y1="79" x2="477" y2="87"/><line x1="495" y1="105" x2="503" y2="113"/>\n'
            f'    <line x1="503" y1="79" x2="495" y2="87"/><line x1="477" y1="105" x2="469" y2="113"/>\n'
            f"  </g>\n"
            f'  <text x="394" y="138" class="mono" font-size="11.5" font-weight="700" fill="{c1}" fill-opacity="{op}" letter-spacing="3">{yr}</text>'
        )

    if motif == "midautumn":
        moon = "#fbbf24" if is_light else "#fef3c7"
        crater = "#f59e0b" if is_light else "#fde68a"
        cloud = "#93c5fd" if is_light else "#1e3a6e"
        halo_op = "0.28" if is_light else "0.45"
        ring_op = "0.12" if is_light else "0.16"
        moon_stroke = ' stroke="#f59e0b" stroke-opacity="0.4" stroke-width="1.2"' if is_light else ""
        return (
            f'  <g clip-path="url(#cardClip)">\n'
            f'    <circle cx="454" cy="70" r="56" fill="#f59e0b" fill-opacity="{ring_op}"/>\n'
            f'    <circle cx="454" cy="70" r="30" fill="{moon}"{moon_stroke}/>\n'
            f'    <circle cx="444" cy="64" r="7" fill="{crater}" fill-opacity="{halo_op}"/>\n'
            f'    <circle cx="465" cy="78" r="5" fill="{crater}" fill-opacity="0.45"/>\n'
            f'    <g class="cloud" opacity="0.62">\n'
            f'      <path d="M 382 94 Q 402 82 426 90 Q 445 84 468 94 Q 486 91 504 98 L 382 98 Z" fill="{cloud}"/>\n'
            f'      <path d="M 412 52 Q 428 45 446 50 Q 460 47 474 52 Z" fill="{cloud}" opacity="0.65"/>\n'
            f"    </g>\n"
            f'    <g class="rise1"><path d="M 390 112 L 400 112 L 398 124 L 392 124 Z" fill="#ea580c" fill-opacity="0.88"/><circle cx="395" cy="122" r="2.2" fill="#fef08a"/></g>\n'
            f'    <g class="rise2"><path d="M 494 128 L 502 128 L 500.5 137 L 495.5 137 Z" fill="#f59e0b" fill-opacity="0.85"/><circle cx="498" cy="135.5" r="1.8" fill="#fef08a"/></g>\n'
            f"  </g>"
        )

    if motif == "halloween":
        web = "#a855f7" if is_light else "#7e22ce"
        bat = "#6b21a8" if is_light else "#c084fc"
        cut = "#f5f0ff" if is_light else "#1c0a2e"
        moon = "#fb923c" if is_light else "#fdba74"
        return (
            f'  <g stroke="{web}" stroke-opacity="{"0.28" if is_light else "0.35"}" stroke-width="0.9" fill="none">\n'
            f'    <line x1="2" y1="2" x2="66" y2="2"/><line x1="2" y1="2" x2="54" y2="34"/><line x1="2" y1="2" x2="32" y2="56"/><line x1="2" y1="2" x2="2" y2="66"/>\n'
            f'    <path d="M 24 2 Q 20 14 14 20 Q 8 24 2 24"/><path d="M 46 2 Q 38 22 26 36 Q 16 44 2 46"/>\n'
            f"  </g>\n"
            f'  <circle cx="468" cy="56" r="22" fill="#f97316" fill-opacity="{"0.16" if is_light else "0.22"}"/>\n'
            f'  <circle cx="468" cy="56" r="15" fill="{moon}"/>\n'
            f'  <circle cx="475" cy="52" r="13.5" fill="{cut}"/>\n'
            f'  <g class="bat1" fill="{bat}" opacity="0.88"><path d="M 386 48 Q 394 40 400 47 Q 406 40 414 48 Q 406 46 400 51 Q 394 46 386 48 Z"/></g>\n'
            f'  <g class="bat2" fill="{bat}" opacity="0.72"><path d="M 420 32 Q 426 26 430 31 Q 434 26 440 32 Q 434 30 430 34 Q 426 30 420 32 Z"/></g>\n'
            f'  <g class="flicker" transform="translate(432, 82)">\n'
            f'    <rect x="20" y="-4" width="5" height="8" rx="1.5" fill="#65a30d"/>\n'
            f'    <ellipse cx="22.5" cy="18" rx="20" ry="15" fill="#ea580c" stroke="#f97316" stroke-width="1"/>\n'
            f'    <polygon points="12,15 17,12 18,17" fill="#fef08a"/>\n'
            f'    <polygon points="33,15 28,12 27,17" fill="#fef08a"/>\n'
            f'    <path d="M 11 23 L 15 26 L 19 23 L 22.5 26 L 26 23 L 30 26 L 34 23" fill="none" stroke="#fef08a" stroke-width="1.8" stroke-linejoin="round"/>\n'
            f"  </g>"
        )

    if motif == "prog1024":
        rain = "#16a34a" if is_light else "#22c55e"
        box_bg = "#ffffff" if is_light else "#031409"
        box_bd = "#16a34a" if is_light else "#22c55e"
        txt1 = "#15803d" if is_light else "#4ade80"
        txt2 = "#047857" if is_light else "#86efac"
        return (
            f'  <g clip-path="url(#cardClip)" class="mono" font-size="10.5" fill="{rain}">\n'
            f'    <g class="rain1" opacity="{"0.35" if is_light else "0.45"}">\n'
            f'      <text x="382" y="34">1</text><text x="382" y="50">0</text><text x="382" y="66">2</text><text x="382" y="82" font-weight="700">4</text>\n'
            f'      <text x="498" y="22">0</text><text x="498" y="38">1</text><text x="498" y="54">0</text><text x="498" y="70" font-weight="700">0</text>\n'
            f"    </g>\n"
            f'    <g class="rain2" opacity="{"0.28" if is_light else "0.38"}">\n'
            f'      <text x="412" y="20">0</text><text x="412" y="36">x</text><text x="412" y="52">4</text><text x="412" y="68">0</text>\n'
            f'      <text x="476" y="42">1</text><text x="476" y="58">0</text><text x="476" y="74">1</text><text x="476" y="90">0</text>\n'
            f"    </g>\n"
            f"  </g>\n"
            f'  <rect x="414" y="46" width="80" height="58" rx="8" fill="{box_bg}" stroke="{box_bd}" stroke-opacity="0.75" stroke-width="1.3"/>\n'
            f'  <text x="454" y="76" text-anchor="middle" class="mono" font-size="20" font-weight="800" fill="{txt1}">1024</text>\n'
            f'  <text x="454" y="94" text-anchor="middle" class="mono" font-size="9.5" font-weight="600" fill="{txt2}">2^10 · 0x400</text>'
        )

    if motif == "sakura":
        stem = "#9f5276" if is_light else "#6b304f"
        p1 = "#f472b6" if is_light else "#f9a8d4"
        p2 = "#ec4899" if is_light else "#fbcfe8"
        return (
            f'  <g clip-path="url(#cardClip)">\n'
            f'    <path d="M 522 14 Q 466 36 424 72 M 468 35 Q 442 28 408 42 M 450 52 Q 466 72 486 84" fill="none" stroke="{stem}" stroke-width="2.4" stroke-linecap="round"/>\n'
            f'    <g fill="{p1}">\n'
            f'      <circle cx="424" cy="72" r="6"/><circle cx="418" cy="68" r="4" fill="#fbcfe8"/><circle cx="424" cy="72" r="2" fill="#e11d48"/>\n'
            f'      <circle cx="456" cy="44" r="7"/><circle cx="462" cy="40" r="4.5" fill="#fbcfe8"/><circle cx="456" cy="44" r="2.2" fill="#e11d48"/>\n'
            f'      <circle cx="408" cy="42" r="5.5"/><circle cx="408" cy="42" r="1.8" fill="#e11d48"/>\n'
            f'      <circle cx="486" cy="84" r="6"/><circle cx="486" cy="84" r="2" fill="#e11d48"/>\n'
            f'      <circle cx="496" cy="24" r="5"/><circle cx="496" cy="24" r="1.6" fill="#e11d48"/>\n'
            f"    </g>\n"
            f'    <g class="pet1" fill="{p1}" opacity="0.85"><ellipse cx="440" cy="10" rx="4.5" ry="2.5"/><ellipse cx="510" cy="22" rx="3.8" ry="2.2"/><ellipse cx="260" cy="6" rx="4" ry="2.2"/></g>\n'
            f'    <g class="pet2" fill="{p2}" opacity="0.75"><ellipse cx="475" cy="14" rx="4.2" ry="2.4"/><ellipse cx="370" cy="8" rx="3.6" ry="2"/><ellipse cx="860" cy="12" rx="4" ry="2.2"/></g>\n'
            f"  </g>"
        )

    if motif == "dragonboat":
        z1 = "#10b981" if is_light else "#065f46"
        z2 = "#059669" if is_light else "#047857"
        wv = "#14b8a6" if is_light else "#2dd4bf"
        zo1 = "0.28" if is_light else "1"
        zo2 = "0.25" if is_light else "0.7"
        return (
            f'  <g clip-path="url(#cardClip)">\n'
            f'    <g stroke="#0d9488" stroke-opacity="0.34" stroke-width="2.2">\n'
            f'      <line x1="496" y1="0" x2="496" y2="112"/><line x1="492" y1="34" x2="500" y2="34"/><line x1="492" y1="72" x2="500" y2="72"/>\n'
            f'      <path d="M 496 34 Q 474 26 462 34 Q 478 39 496 34 Z" fill="#10b981" fill-opacity="0.32"/>\n'
            f'      <path d="M 496 72 Q 470 64 456 76 Q 474 79 496 72 Z" fill="#10b981" fill-opacity="0.28"/>\n'
            f"    </g>\n"
            f'    <g class="bob" transform="translate(414, 40)">\n'
            f'      <polygon points="34,4 6,54 62,54" fill="{z1}" fill-opacity="{zo1}" stroke="#059669" stroke-width="1.5" stroke-linejoin="round"/>\n'
            f'      <polygon points="34,4 34,54 62,54" fill="{z2}" fill-opacity="{zo2}"/>\n'
            f'      <line x1="18" y1="32" x2="50" y2="32" stroke="#f59e0b" stroke-width="1.9"/>\n'
            f'      <line x1="34" y1="4" x2="34" y2="54" stroke="#f59e0b" stroke-width="1.4" stroke-dasharray="3 2"/>\n'
            f"    </g>\n"
            f'    <path class="waveSlide" d="M 0 264 Q 20 256 40 264 T 80 264 T 120 264 T 160 264 T 200 264 T 240 264 T 280 264 T 320 264 T 360 264 T 400 264 T 440 264 T 480 264 T 520 264 T 560 264 T 600 264 T 640 264 T 680 264 T 720 264 T 760 264 T 800 264 T 840 264 T 880 264 T 920 264 T 960 264 T 1000 264" fill="none" stroke="{wv}" stroke-opacity="0.42" stroke-width="1.6"/>\n'
            f"  </g>"
        )

    if motif == "qixi":
        arc = "#db2777" if is_light else "#f472b6"
        dash = "#9333ea" if is_light else "#fde68a"
        s1 = "#db2777" if is_light else "#fbcfe8"
        s2 = "#0284c7" if is_light else "#e0f2fe"
        return (
            f'  <path d="M 382 96 Q 446 28 504 72" fill="none" stroke="{arc}" stroke-opacity="0.28" stroke-width="4.5"/>\n'
            f'  <path class="bridgeDash" d="M 382 96 Q 446 28 504 72" fill="none" stroke="{dash}" stroke-width="1.7"/>\n'
            f'  <circle class="twk1" cx="382" cy="96" r="6" fill="#ec4899" fill-opacity="0.3"/><circle cx="382" cy="96" r="3" fill="{s1}"/>\n'
            f'  <circle class="twk2" cx="504" cy="72" r="6" fill="#0ea5e9" fill-opacity="0.3"/><circle cx="504" cy="72" r="3" fill="{s2}"/>\n'
            f'  <circle class="twk2" cx="445" cy="48" r="2.4" fill="#f59e0b"/>\n'
            f'  <text x="386" y="112" class="mono" font-size="9" font-weight="600" fill="{s1}" opacity="0.85">VEGA</text>\n'
            f'  <text x="476" y="92" class="mono" font-size="9" font-weight="600" fill="{s2}" opacity="0.85">ALTAIR</text>'
        )

    if motif == "national":
        fw = "#d97706" if is_light else "#fde047"
        ring = "#dc2626" if is_light else "#ef4444"
        return (
            f'  <g clip-path="url(#cardClip)">\n'
            f'    <g class="fwNat" stroke="{fw}" stroke-width="1.9" stroke-linecap="round">\n'
            f'      <line x1="452" y1="30" x2="452" y2="46"/><line x1="452" y1="86" x2="452" y2="102"/>\n'
            f'      <line x1="416" y1="66" x2="432" y2="66"/><line x1="472" y1="66" x2="488" y2="66"/>\n'
            f'      <line x1="426" y1="40" x2="438" y2="52"/><line x1="466" y1="80" x2="478" y2="92"/>\n'
            f'      <line x1="478" y1="40" x2="466" y2="52"/><line x1="438" y1="80" x2="426" y2="92"/>\n'
            f'      <circle cx="452" cy="66" r="28" fill="none" stroke="{ring}" stroke-width="1.2" stroke-dasharray="3 6"/>\n'
            f"    </g>\n"
            f'    <polygon points="452,58 454.5,63.5 460.5,64 456,68 457.3,74 452,70.8 446.7,74 448,68 443.5,64 449.5,63.5" fill="{fw}"/>\n'
            f'    <g class="pet1" fill="#f59e0b" opacity="0.85"><path d="M 410 10 Q 418 4 422 14 Q 414 18 410 10 Z"/><path d="M 500 18 Q 508 12 512 22 Q 504 26 500 18 Z"/></g>\n'
            f'    <g class="pet2" fill="#ea580c" opacity="0.75"><path d="M 362 8 Q 370 2 374 12 Q 366 16 362 8 Z"/><path d="M 476 6 Q 484 0 488 10 Q 480 14 476 6 Z"/></g>\n'
            f"  </g>"
        )

    return ""


def render_hero_svg(theme_id: str, mode: str, tokens: Dict[str, str]) -> str:
    t = THEMES[theme_id]
    p = t[mode]
    is_light = mode == "light"
    hat_stroke = ' stroke="#cbd5e1" stroke-width="0.6"' if is_light else ""
    santa_hat = (
        f'\n    <path d="M 11 4 Q 19 -11 31 -2 L 26 5 Z" fill="#dc2626"/>'
        f'\n    <rect x="9" y="2" width="19" height="4" rx="2" fill="#ffffff"{hat_stroke}/>'
        f'\n    <circle cx="31" cy="-2" r="2.8" fill="#ffffff"{hat_stroke}/>'
        if t["motif"] == "christmas"
        else ""
    )

    pill = _fmt(t["pill"], tokens)
    wave_title = _fmt(t["wave_title"], tokens)
    packets = [_fmt(x, tokens) for x in t["packets"]]
    term_cmd1 = _fmt(t["term_cmd1"], tokens)
    term_out = [_fmt(x, tokens) for x in t["term_out"]]
    term_web = _fmt(t["term_web"], tokens)
    term_wish = _fmt(t["term_wish"], tokens)
    motif_svg = build_motif(t["motif"], is_light, tokens)

    aria_label = html.escape(f"Laniakeae - {t['label']} ({mode})", quote=True)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 280" width="100%" role="img" aria-label="{aria_label}">
  <defs>
    <linearGradient id="bgG" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{p['bg'][0]}"/>
      <stop offset="52%" stop-color="{p['bg'][1]}"/>
      <stop offset="100%" stop-color="{p['bg'][2]}"/>
    </linearGradient>
    <linearGradient id="topG" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['top'][0]}" stop-opacity="0"/>
      <stop offset="28%" stop-color="{p['top'][0]}" stop-opacity="0.9"/>
      <stop offset="55%" stop-color="{p['top'][1]}" stop-opacity="0.95"/>
      <stop offset="82%" stop-color="{p['top'][2]}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="{p['top'][2]}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="txtG" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['txtGrad'][0]}"/>
      <stop offset="55%" stop-color="{p['txtGrad'][1]}"/>
      <stop offset="100%" stop-color="{p['txtGrad'][2]}"/>
    </linearGradient>
    <radialGradient id="nebA" cx="22%" cy="18%" r="48%">
      <stop offset="0%" stop-color="{p['glowA']}" stop-opacity="{'0.11' if is_light else '0.16'}"/>
      <stop offset="100%" stop-color="{p['glowA']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="nebB" cx="82%" cy="80%" r="45%">
      <stop offset="0%" stop-color="{p['glowB']}" stop-opacity="{'0.10' if is_light else '0.13'}"/>
      <stop offset="100%" stop-color="{p['glowB']}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="gridP" width="28" height="28" patternUnits="userSpaceOnUse">
      <path d="M 28 0 L 0 0 0 28" fill="none" stroke="{p['grid']}" stroke-width="0.6" stroke-opacity="{'0.65' if is_light else '0.45'}"/>
    </pattern>
    <clipPath id="wClip"><rect x="122" y="196" width="368" height="52"/></clipPath>
    <clipPath id="cardClip"><rect x="2" y="2" width="896" height="276" rx="15"/></clipPath>
  </defs>
  <style>
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'PingFang SC', 'Microsoft YaHei', sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', Consolas, Menlo, monospace; }}
    @keyframes pulseDot {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
    @keyframes blinkCur {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @keyframes scanLine {{ 0% {{ transform: translateX(0); opacity: 0.25; }} 15% {{ opacity: 0.95; }} 85% {{ opacity: 0.95; }} 100% {{ transform: translateX(356px); opacity: 0.25; }} }}
    @keyframes flowDash {{ to {{ stroke-dashoffset: -48; }} }}
    @keyframes fallA {{ 0% {{ transform: translateY(-20px); opacity: 0; }} 12% {{ opacity: 0.9; }} 88% {{ opacity: 0.8; }} 100% {{ transform: translateY(290px) translateX(16px); opacity: 0; }} }}
    @keyframes fallB {{ 0% {{ transform: translateY(-24px); opacity: 0; }} 15% {{ opacity: 0.75; }} 85% {{ opacity: 0.65; }} 100% {{ transform: translateY(290px) translateX(-16px); opacity: 0; }} }}
    @keyframes swayA {{ 0%, 100% {{ transform: rotate(-4deg); }} 50% {{ transform: rotate(4deg); }} }}
    @keyframes swayB {{ 0%, 100% {{ transform: rotate(3.5deg); }} 50% {{ transform: rotate(-3.5deg); }} }}
    @keyframes burstA {{ 0% {{ transform: scale(0.25); opacity: 0; }} 32% {{ opacity: 1; }} 100% {{ transform: scale(1.24); opacity: 0; }} }}
    @keyframes cloudDr {{ 0%, 100% {{ transform: translateX(0); }} 50% {{ transform: translateX(16px); }} }}
    @keyframes riseLan {{ 0% {{ transform: translateY(34px); opacity: 0; }} 20% {{ opacity: 0.9; }} 85% {{ opacity: 0.85; }} 100% {{ transform: translateY(-92px); opacity: 0; }} }}
    @keyframes batDr {{ 0%, 100% {{ transform: translate(0, 0); }} 50% {{ transform: translate(10px, -8px); }} }}
    @keyframes flick {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.55; }} }}
    @keyframes rainDr {{ 0% {{ transform: translateY(-85px); opacity: 0; }} 20% {{ opacity: 0.75; }} 85% {{ opacity: 0.5; }} 100% {{ transform: translateY(180px); opacity: 0; }} }}
    @keyframes petDr {{ 0% {{ transform: translate(0, -15px) rotate(0deg); opacity: 0; }} 14% {{ opacity: 0.9; }} 86% {{ opacity: 0.8; }} 100% {{ transform: translate(-80px, 285px) rotate(200deg); opacity: 0; }} }}
    @keyframes bobUp {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-4px); }} }}
    @keyframes waveM {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-80px); }} }}
    .led {{ animation: pulseDot 2.2s ease-in-out infinite; }}
    .cur {{ animation: blinkCur 1.1s step-end infinite; }}
    .scn {{ animation: scanLine 4.8s linear infinite; }}
    .flw {{ stroke-dasharray: 6 6; animation: flowDash 1.5s linear infinite; }}
    .twk1 {{ animation: pulseDot 1.8s ease-in-out infinite; }}
    .twk2 {{ animation: pulseDot 2.3s ease-in-out 0.6s infinite; }}
    .twk3 {{ animation: pulseDot 1.6s ease-in-out 1.1s infinite; }}
    .fall1 {{ animation: fallA 6.4s linear infinite; }}
    .fall2 {{ animation: fallB 8s linear infinite; }}
    .fall3 {{ animation: fallA 5.6s linear 2.4s infinite; }}
    .sway1 {{ animation: swayA 4.2s ease-in-out infinite; transform-origin: 422px 2px; }}
    .sway2 {{ animation: swayB 3.8s ease-in-out infinite; transform-origin: 484px 2px; }}
    .fw1 {{ animation: burstA 3.2s ease-out infinite; transform-origin: 382px 72px; }}
    .fwA {{ animation: burstA 2.8s ease-out infinite; transform-origin: 432px 62px; }}
    .fwB {{ animation: burstA 3.4s ease-out 1.2s infinite; transform-origin: 486px 96px; }}
    .fwNat {{ animation: burstA 3s ease-out infinite; transform-origin: 452px 66px; }}
    .cloud {{ animation: cloudDr 7s ease-in-out infinite; }}
    .rise1 {{ animation: riseLan 7.4s linear infinite; }}
    .rise2 {{ animation: riseLan 9s linear 3.4s infinite; }}
    .bat1 {{ animation: batDr 3.2s ease-in-out infinite; }}
    .bat2 {{ animation: batDr 4.1s ease-in-out 1s infinite; }}
    .flicker {{ animation: flick 2.8s ease-in-out infinite; }}
    .rain1 {{ animation: rainDr 4.2s linear infinite; }}
    .rain2 {{ animation: rainDr 5.4s linear 1.8s infinite; }}
    .pet1 {{ animation: petDr 6.8s linear infinite; }}
    .pet2 {{ animation: petDr 8.2s linear 2.4s infinite; }}
    .bob {{ animation: bobUp 3.2s ease-in-out infinite; }}
    .waveSlide {{ animation: waveM 3.6s linear infinite; }}
    .bridgeDash {{ stroke-dasharray: 5 6; animation: flowDash 2.2s linear infinite; }}
  </style>

  <rect x="1" y="1" width="898" height="278" rx="16" fill="url(#bgG)" stroke="{p['border']}" stroke-width="1.5"/>
  <rect x="2" y="2" width="896" height="276" rx="15" fill="url(#gridP)"/>
  <rect x="2" y="2" width="896" height="276" rx="15" fill="url(#nebA)"/>
  <rect x="2" y="2" width="896" height="276" rx="15" fill="url(#nebB)"/>
  <line x1="28" y1="1.5" x2="872" y2="1.5" stroke="url(#topG)" stroke-width="2.4"/>

{motif_svg}

  <rect x="36" y="28" width="322" height="24" rx="12" fill="{p['pillBg']}" stroke="{p['pillBorder']}" stroke-width="1.1"/>
  <circle class="led" cx="50" cy="40" r="5" fill="{p['pillDot']}" fill-opacity="0.32"/>
  <circle cx="50" cy="40" r="3" fill="{p['pillDot']}"/>
  <text x="63" y="44" class="mono" font-size="11" font-weight="600" fill="{p['pillText']}" letter-spacing="0.4">{pill}</text>

  <g transform="translate(36, 68)">
    <polygon points="19,28 38,19 33,16.5 19,23.5 5,16.5 0,19" fill="{p['icon'][0]}"/>
    <polygon points="19,21 38,12 33,9.5 19,16.5 5,9.5 0,12" fill="{p['icon'][1]}"/>
    <polygon points="19,0 38,9 19,18 0,9" fill="{p['icon'][2]}"/>{santa_hat}
  </g>

  <text x="86" y="96" class="sans" font-size="33" font-weight="800" fill="{p['name']}" letter-spacing="-0.5">Laniakeae</text>
  <text x="256" y="95" class="mono" font-size="14" font-weight="500" fill="{p['handle']}">@e-laniakea</text>
  <text x="36" y="128" class="sans" font-size="15" font-weight="700" fill="{p['sub']}">
    FPGA Algorithms <tspan fill="{p['xMark']}" font-weight="800">×</tspan> <tspan fill="url(#txtG)">DSP &amp; Video/Image Processing</tspan>
  </text>
  <text x="36" y="151" class="sans" font-size="12.5" fill="{p['tag']}">
    Designing UVM-verified streaming RTL IPs &amp; AI-assisted indie tools in public.
  </text>

  <rect x="36" y="172" width="468" height="80" rx="10" fill="{p['wBg']}" fill-opacity="{'1' if is_light else '0.92'}" stroke="{p['wBorder']}" stroke-width="1.2"/>
  <text x="48" y="188" class="mono" font-size="10" font-weight="600" fill="{p['wHead']}" letter-spacing="0.3">{wave_title}</text>
  <text x="418" y="188" class="mono" font-size="10" font-weight="700" fill="{p['wStat']}">{t['wave_status']}</text>
  <line x1="36" y1="194" x2="504" y2="194" stroke="{p['wLine']}" stroke-width="0.9"/>
  <text x="48" y="210" class="mono" font-size="10" fill="{p['wLbl'][0]}">ACLK</text>
  <text x="48" y="226" class="mono" font-size="10" fill="{p['wLbl'][1]}">TVALID</text>
  <text x="48" y="243" class="mono" font-size="10" fill="{p['wLbl'][2]}">DSP_DOUT</text>
  <line x1="120" y1="194" x2="120" y2="252" stroke="{p['wLine']}" stroke-width="0.9"/>
  <g clip-path="url(#wClip)">
    <g stroke="{p['wLine']}" stroke-width="0.7" stroke-dasharray="2 2">
      <line x1="168" y1="195" x2="168" y2="250"/><line x1="260" y1="195" x2="260" y2="250"/>
      <line x1="352" y1="195" x2="352" y2="250"/><line x1="444" y1="195" x2="444" y2="250"/>
    </g>
    <path d="M 122 211 L 145 211 L 145 201 L 168 201 L 168 211 L 191 211 L 191 201 L 214 201 L 214 211 L 237 211 L 237 201 L 260 201 L 260 211 L 283 211 L 283 201 L 306 201 L 306 211 L 329 211 L 329 201 L 352 201 L 352 211 L 375 211 L 375 201 L 398 201 L 398 211 L 421 211 L 421 201 L 444 201 L 444 211 L 467 211 L 467 201 L 490 201" fill="none" stroke="{p['wAclk']}" stroke-width="1.35"/>
    <path d="M 122 227 L 168 227 L 168 217 L 444 217 L 444 227 L 490 227" fill="none" stroke="{p['wTval']}" stroke-width="1.5"/>
    <line x1="168" y1="217" x2="444" y2="217" stroke="{p['wFlow']}" stroke-width="1.65" class="flw"/>
    <g stroke="{p['wBusStroke']}" stroke-width="1.2" fill="{p['wBusFill']}" fill-opacity="{'1' if is_light else '0.62'}">
      <polygon points="122,239 164,234 168,239 164,245 122,240"/>
      <polygon points="168,239 173,234 255,234 260,239 255,245 173,245"/>
      <polygon points="260,239 265,234 347,234 352,239 347,245 265,245"/>
      <polygon points="352,239 357,234 439,234 444,239 439,245 357,245"/>
      <polygon points="444,239 449,234 490,234 490,245 449,245"/>
    </g>
    <text x="192" y="242.5" class="mono" font-size="9" font-weight="600" fill="{p['wBusTxt'][0]}">{packets[0]}</text>
    <text x="284" y="242.5" class="mono" font-size="9" font-weight="600" fill="{p['wBusTxt'][1]}">{packets[1]}</text>
    <text x="376" y="242.5" class="mono" font-size="9" font-weight="600" fill="{p['wBusTxt'][2]}">{packets[2]}</text>
    <text x="454" y="242.5" class="mono" font-size="9" font-weight="600" fill="{p['wBusTxt'][3]}">{packets[3]}</text>
    <g class="scn"><line x1="128" y1="195" x2="128" y2="251" stroke="{p['wScan']}" stroke-width="1.4"/><circle cx="128" cy="201" r="2.3" fill="{p['wScan']}"/></g>
  </g>

  <rect x="524" y="28" width="344" height="224" rx="12" fill="{p['tBg']}" stroke="{p['tBorder']}" stroke-width="1.3"/>
  <path d="M 524 40 Q 524 28 536 28 L 856 28 Q 868 28 868 40 L 868 54 L 524 54 Z" fill="{p['tBar']}"/>
  <line x1="524" y1="54" x2="868" y2="54" stroke="{p['tBorder']}" stroke-opacity="0.6" stroke-width="1"/>
  <circle cx="542" cy="41" r="4.5" fill="{p['tDots'][0]}"/>
  <circle cx="557" cy="41" r="4.5" fill="{p['tDots'][1]}"/>
  <circle cx="572" cy="41" r="4.5" fill="{p['tDots'][2]}"/>
  <text x="592" y="45" class="mono" font-size="11" fill="{p['tHost']}">{t['term_host']}</text>
  <g class="mono" font-size="11.5">
    <text x="540" y="75"><tspan fill="{p['tPrompt']}" font-weight="700">❯</tspan><tspan fill="{p['tCmd']}"> {term_cmd1}</tspan></text>
    <text x="540" y="93" fill="{p['tOut'][0]}">  {term_out[0]}</text>
    <text x="540" y="111" fill="{p['tOut'][1]}">  {term_out[1]}</text>
    <text x="540" y="129" fill="{p['tOut'][2]}">  {term_out[2]}</text>
    <text x="540" y="156"><tspan fill="{p['tPrompt']}" font-weight="700">❯</tspan><tspan fill="{p['tCmd']}"> curl -sL vps0.cc/ip</tspan></text>
    <text x="540" y="174" fill="{p['tWeb']}">  {term_web}</text>
    <text x="540" y="202"><tspan fill="{p['tPrompt']}" font-weight="700">❯</tspan><tspan fill="{p['tCmd']}"> {t['term_cmd3']}</tspan></text>
    <text x="540" y="221" fill="{p['tWish']}">  {term_wish}</text>
    <rect class="cur" x="{t['cursor_x']}" y="210" width="7" height="13" rx="1" fill="{p['tCur']}"/>
  </g>
</svg>
'''


def render_stack_svg(theme_id: str, mode: str, tokens: Dict[str, str]) -> str:
    t = THEMES[theme_id]
    p = t[mode]
    is_light = mode == "light"
    sep = "#e2e8f0" if is_light else p["sBorder"]
    fw = "600" if is_light else "500"
    bridge_tag = _fmt(t["bridge_tag"], tokens)

    aria_label = html.escape(f"FPGA Algorithms, DSP, Video Processing and Indie Engineering Matrix - {t['label']} ({mode})", quote=True)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 220" width="100%" role="img" aria-label="{aria_label}">
  <defs>
    <linearGradient id="stBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{p['sBg'][0]}"/>
      <stop offset="100%" stop-color="{p['sBg'][1]}"/>
    </linearGradient>
    <linearGradient id="stBr" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['sBridge'][0]}"/>
      <stop offset="50%" stop-color="{p['sBridge'][1]}"/>
      <stop offset="100%" stop-color="{p['sBridge'][2]}"/>
    </linearGradient>
  </defs>
  <style>
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'PingFang SC', 'Microsoft YaHei', sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', Consolas, Menlo, monospace; }}
    @keyframes stRight {{ to {{ stroke-dashoffset: -36; }} }}
    @keyframes stLeft {{ to {{ stroke-dashoffset: 36; }} }}
    .st-fr {{ stroke-dasharray: 5 7; animation: stRight 1.4s linear infinite; }}
    .st-fl {{ stroke-dasharray: 5 7; animation: stLeft 1.4s linear infinite; }}
  </style>

  <rect x="1" y="1" width="898" height="218" rx="14" fill="url(#stBg)" stroke="{p['sBorder']}" stroke-width="1.4"/>
  <line x1="24" y1="1.5" x2="876" y2="1.5" stroke="url(#stBr)" stroke-width="2" stroke-opacity="0.85"/>

  <rect x="18" y="18" width="380" height="184" rx="10" fill="{p['sLPanBg']}" fill-opacity="{'1' if is_light else '0.78'}" stroke="{p['sLPanBd']}" stroke-width="1.2"/>
  <text x="34" y="42" class="mono" font-size="11.5" font-weight="700" fill="{p['sLHead']}" letter-spacing="0.4">{t['stack_left_title']}</text>
  <line x1="34" y1="52" x2="382" y2="52" stroke="{sep}" stroke-width="1"/>
  <g class="mono" font-size="11">
    <rect x="34" y="64" width="154" height="22" rx="5" fill="{p['sLPillBg']}" stroke="{p['sLPillBd']}" stroke-width="0.9"/>
    <text x="44" y="79" fill="{p['sLPillTxt']}" font-weight="{fw}">Digital Signal Proc</text>
    <text x="198" y="79" class="sans" font-size="11.5" fill="{p['sDesc']}">Streaming FFT/IFFT · CORDIC</text>

    <rect x="34" y="94" width="154" height="22" rx="5" fill="{p['sLPillBg']}" stroke="{p['sLPillBd']}" stroke-width="0.9"/>
    <text x="44" y="109" fill="{p['sLPillTxt']}" font-weight="{fw}">Video &amp; Image Algo</text>
    <text x="198" y="109" class="sans" font-size="11.5" fill="{p['sDesc']}">Affine Rotate · Bilinear Zoom</text>

    <rect x="34" y="124" width="154" height="22" rx="5" fill="{p['sLPillBg']}" stroke="{p['sLPillBd']}" stroke-width="0.9"/>
    <text x="44" y="139" fill="{p['sLPillTxt']}" font-weight="{fw}">Parameterized RTL</text>
    <text x="198" y="139" class="sans" font-size="11.5" fill="{p['sDesc']}">AXI4-Stream · Async FIFO · IP</text>

    <rect x="34" y="154" width="154" height="22" rx="5" fill="{p['sLPillBg']}" stroke="{p['sLPillBd']}" stroke-width="0.9"/>
    <text x="44" y="169" fill="{p['sLPillTxt']}" font-weight="{fw}">UVM 1.2 &amp; DO-254</text>
    <text x="198" y="169" class="sans" font-size="11.5" fill="{p['sDesc']}">Fault-Injection · MATLAB Ref</text>
  </g>

  <g>
    <rect x="408" y="66" width="84" height="88" rx="10" fill="{p['sMidBg']}" stroke="{p['sMidBd']}" stroke-width="1.2"/>
    <text x="450" y="92" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" fill="{p['sMidHead']}">{bridge_tag}</text>
    <text x="450" y="110" text-anchor="middle" class="mono" font-size="8.5" fill="{p['sMidTxt'][0]}">DSP &amp; ISP</text>
    <text x="450" y="125" text-anchor="middle" class="mono" font-size="8.5" fill="{p['sMidTxt'][1]}">RTL Core</text>
    <text x="450" y="140" text-anchor="middle" class="mono" font-size="8.5" fill="{p['sMidTxt'][2]}">AI-Driven</text>

    <line x1="398" y1="110" x2="408" y2="110" stroke="{p['sBridge'][0]}" stroke-width="2"/>
    <line x1="492" y1="110" x2="502" y2="110" stroke="{p['sBridge'][2]}" stroke-width="2"/>
    <line x1="398" y1="48" x2="502" y2="48" stroke="url(#stBr)" stroke-width="1.9" class="st-fr"/>
    <line x1="398" y1="172" x2="502" y2="172" stroke="url(#stBr)" stroke-width="1.9" class="st-fl"/>
  </g>

  <rect x="502" y="18" width="380" height="184" rx="10" fill="{p['sRPanBg']}" fill-opacity="{'1' if is_light else '0.78'}" stroke="{p['sRPanBd']}" stroke-width="1.2"/>
  <text x="518" y="42" class="mono" font-size="11.5" font-weight="700" fill="{p['sRHead']}" letter-spacing="0.4">{t['stack_right_title']}</text>
  <line x1="518" y1="52" x2="866" y2="52" stroke="{sep}" stroke-width="1"/>
  <g class="mono" font-size="11">
    <rect x="518" y="64" width="154" height="22" rx="5" fill="{p['sRPillBg']}" stroke="{p['sRPillBd']}" stroke-width="0.9"/>
    <text x="528" y="79" fill="{p['sRPillTxt']}" font-weight="{fw}">AI-Powered Workflow</text>
    <text x="682" y="79" class="sans" font-size="11.5" fill="{p['sDesc']}">Rapid Full-Stack Shipping</text>

    <rect x="518" y="94" width="154" height="22" rx="5" fill="{p['sRPillBg']}" stroke="{p['sRPillBd']}" stroke-width="0.9"/>
    <text x="528" y="109" fill="{p['sRPillTxt']}" font-weight="{fw}">Live Indie Platform</text>
    <text x="682" y="109" class="sans" font-size="11.5" fill="{p['sDesc']}">vps0.cc · Deals &amp; Reviews</text>

    <rect x="518" y="124" width="154" height="22" rx="5" fill="{p['sRPillBg']}" stroke="{p['sRPillBd']}" stroke-width="0.9"/>
    <text x="528" y="139" fill="{p['sRPillTxt']}" font-weight="{fw}">Open Data Engine</text>
    <text x="682" y="139" class="sans" font-size="11.5" fill="{p['sDesc']}">542+ Providers · 13.6k Plans</text>

    <rect x="518" y="154" width="154" height="22" rx="5" fill="{p['sRPillBg']}" stroke="{p['sRPillBd']}" stroke-width="0.9"/>
    <text x="528" y="169" fill="{p['sRPillTxt']}" font-weight="{fw}">CLI &amp; Actions CI</text>
    <text x="682" y="169" class="sans" font-size="11.5" fill="{p['sDesc']}">curl vps0.cc/ip · Stock Bot</text>
  </g>
</svg>
'''


def render_badges_md(theme_id: str) -> str:
    c = THEMES[theme_id]["badge_colors"]
    return "\n".join(
        [
            f"[![VPS0.cc](https://img.shields.io/badge/Live_Platform-vps0.cc-{c['vps0']}?style=flat-square&logo=cloudflare&logoColor=white)](https://vps0.cc/)",
            f"[![VPS Stock Index](https://img.shields.io/badge/VPS_Index-542+_Providers_%C2%B7_13.6k_Plans-{c['index']}?style=flat-square&logo=githubactions&logoColor=white)](https://github.com/e-laniakea/awesome-vps-stock)",
            f"[![Blog](https://img.shields.io/badge/Blog-LANIAKEA-{c['blog']}?style=flat-square&logo=hugo&logoColor=white)](https://e-laniakea.github.io/)",
            f"[![X (Twitter)](https://img.shields.io/badge/X-@laniakea__ee-{c['x']}?style=flat-square&logo=x&logoColor=white)](https://x.com/laniakea_ee)",
            f"[![Contact](https://img.shields.io/badge/Contact-Get_in_Touch-{c['contact']}?style=flat-square&logo=telegram&logoColor=white)](https://t.co/Qjet2tPGUO)",
        ]
    )


def render_snake_md(theme_id: str) -> str:
    q = f"?theme={theme_id}"
    return (
        '<div align="center">\n'
        "  <picture>\n"
        f'    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/e-laniakea/e-laniakea/output/github-snake-dark.svg{q}" />\n'
        f'    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/e-laniakea/e-laniakea/output/github-snake.svg{q}" />\n'
        f'    <img alt="GitHub Contribution Grid Snake ({theme_id})" src="https://raw.githubusercontent.com/e-laniakea/e-laniakea/output/github-snake-dark.svg{q}" width="100%" />\n'
        "  </picture>\n"
        "</div>"
    )


def update_readme(readme_path: Path, theme_id: str) -> None:
    content = readme_path.read_text(encoding="utf-8")

    badges_block = f"<!-- SEASONAL_BADGES_START -->\n{render_badges_md(theme_id)}\n<!-- SEASONAL_BADGES_END -->"
    snake_block = f"<!-- SEASONAL_SNAKE_START -->\n{render_snake_md(theme_id)}\n<!-- SEASONAL_SNAKE_END -->"

    content, n1 = re.subn(
        r"<!-- SEASONAL_BADGES_START -->.*?<!-- SEASONAL_BADGES_END -->",
        badges_block,
        content,
        count=1,
        flags=re.DOTALL,
    )
    content, n2 = re.subn(
        r"<!-- SEASONAL_SNAKE_START -->.*?<!-- SEASONAL_SNAKE_END -->",
        snake_block,
        content,
        count=1,
        flags=re.DOTALL,
    )
    if n1 != 1 or n2 != 1:
        raise RuntimeError(
            f"README.md is missing seasonal marker blocks (badges={n1}, snake={n2})."
        )

    readme_path.write_text(content, encoding="utf-8", newline="\n")


def snake_queries(theme_id: str) -> Tuple[str, str]:
    t = THEMES[theme_id]
    l_p, d_p = t["light"], t["dark"]
    light_q = f"palette=github-light&color_snake={l_p['snake']}&color_dots={','.join(l_p['dots'])}"
    dark_q = f"palette=github-dark&color_snake={d_p['snake']}&color_dots={','.join(d_p['dots'])}"
    return light_q, dark_q


def run_self_tests() -> None:
    # 1. Verify official Chinese Lunar festival dates (2026..2032)
    expected = {
        date(2026, 2, 17): (2026, 1, 1, False),
        date(2026, 6, 19): (2026, 5, 5, False),
        date(2026, 8, 19): (2026, 7, 7, False),
        date(2026, 9, 25): (2026, 8, 15, False),
        date(2027, 2, 6): (2027, 1, 1, False),
        date(2027, 6, 9): (2027, 5, 5, False),
        date(2027, 8, 8): (2027, 7, 7, False),
        date(2027, 9, 15): (2027, 8, 15, False),
        date(2028, 1, 26): (2028, 1, 1, False),
        date(2028, 5, 28): (2028, 5, 5, False),
        date(2028, 8, 26): (2028, 7, 7, False),
        date(2028, 10, 3): (2028, 8, 15, False),
        date(2029, 2, 13): (2029, 1, 1, False),
        date(2029, 6, 16): (2029, 5, 5, False),
        date(2029, 8, 16): (2029, 7, 7, False),
        date(2029, 9, 22): (2029, 8, 15, False),
        date(2030, 2, 3): (2030, 1, 1, False),
        date(2030, 6, 5): (2030, 5, 5, False),
        date(2030, 8, 5): (2030, 7, 7, False),
        date(2030, 9, 12): (2030, 8, 15, False),
        date(2031, 1, 23): (2031, 1, 1, False),
        date(2031, 6, 24): (2031, 5, 5, False),
        date(2031, 8, 24): (2031, 7, 7, False),
        date(2031, 10, 1): (2031, 8, 15, False),
        date(2032, 2, 11): (2032, 1, 1, False),
        date(2032, 6, 12): (2032, 5, 5, False),
        date(2032, 8, 12): (2032, 7, 7, False),
        date(2032, 9, 19): (2032, 8, 15, False),
    }
    for gdate, want in expected.items():
        got = solar_to_lunar(gdate)
        assert got == want, f"Lunar mismatch on {gdate}: got {got}, expected {want}"

    # 2. Verify all 11 themes trigger on expected dates
    calendar_checks = [
        (date(2026, 12, 29), "default"),
        (date(2026, 12, 25), "christmas"),
        (date(2026, 12, 31), "newyear"),
        (date(2027, 1, 1), "newyear"),
        (date(2027, 1, 4), "default"),
        (date(2027, 2, 4), "cny"),       # Lunar 12/28
        (date(2027, 2, 6), "cny"),       # Lunar 01/01
        (date(2027, 2, 20), "cny"),      # Lunar 01/15
        (date(2027, 2, 21), "default"),  # Lunar 01/16
        (date(2028, 2, 14), "qixi"),     # Valentine outside CNY
        (date(2027, 3, 25), "sakura"),
        (date(2027, 6, 9), "dragonboat"),
        (date(2027, 8, 8), "qixi"),
        (date(2027, 9, 15), "midautumn"),
        (date(2027, 10, 1), "national"),
        (date(2027, 10, 24), "prog1024"),
        (date(2027, 10, 31), "halloween"),
        # Leap 5th month in 2028 (June 27, 2028 = Leap 5/5) must NOT trigger dragonboat
        (date(2028, 6, 27), "default"),
    ]
    for gdate, want_theme in calendar_checks:
        got_theme, _ = resolve_theme(gdate, "auto")
        assert got_theme == want_theme, f"Theme mismatch on {gdate}: got {got_theme}, want {want_theme}"

    # 3. Verify strict XML validity for all 11 themes x 2 modes x 2 SVGs = 44 SVGs
    checked = 0
    banned_re = re.compile(r"artix|ov5640|xc7a|silicon-to-cloud", re.IGNORECASE)
    for tid in THEMES:
        _, toks = resolve_theme(date(2026, 12, 31), tid)
        for m in ("dark", "light"):
            h = render_hero_svg(tid, m, toks)
            s = render_stack_svg(tid, m, toks)
            ET.fromstring(h)
            ET.fromstring(s)
            assert not banned_re.search(h + s), f"Banned identifier in {tid}/{m}"
            checked += 2
    print(f"ALL SELF-TESTS PASSED: 28 lunar dates, {len(calendar_checks)} calendar rules, {checked} SVGs valid XML.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build seasonal GitHub Profile assets & README.")
    parser.add_argument("--theme", default="auto", help="Theme ID or 'auto'")
    parser.add_argument("--date", default="", help="Override CST date (YYYY-MM-DD) for testing")
    parser.add_argument("--check-all", action="store_true", help="Run full lunar, calendar, and XML validation tests")
    args = parser.parse_args()

    if args.check_all:
        run_self_tests()
        return 0

    if args.date:
        target_date = date.fromisoformat(args.date)
    else:
        target_date = datetime.now(CST).date()

    theme_id, tokens = resolve_theme(target_date, args.theme)
    theme_meta = THEMES[theme_id]

    assets_dir = REPO_ROOT / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    for mode in ("dark", "light"):
        hero_svg = render_hero_svg(theme_id, mode, tokens)
        stack_svg = render_stack_svg(theme_id, mode, tokens)
        ET.fromstring(hero_svg)
        ET.fromstring(stack_svg)
        (assets_dir / f"hero-{mode}.svg").write_text(hero_svg, encoding="utf-8", newline="\n")
        (assets_dir / f"stack-{mode}.svg").write_text(stack_svg, encoding="utf-8", newline="\n")

    update_readme(REPO_ROOT / "README.md", theme_id)

    light_q, dark_q = snake_queries(theme_id)
    print(f"CST Date      : {target_date.isoformat()}")
    print(f"Active Theme  : {theme_id} ({theme_meta['label']})")
    print(f"Snake Light   : {light_q}")
    print(f"Snake Dark    : {dark_q}")

    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8", newline="\n") as f:
            f.write(f"theme_id={theme_id}\n")
            f.write(f"theme_label={theme_meta['label']}\n")
            f.write(f"snake_light_query={light_q}\n")
            f.write(f"snake_dark_query={dark_q}\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
