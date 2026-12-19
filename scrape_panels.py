#!/usr/bin/env python3
"""
Scraper pre porovnávanie ľahkých skladacích solárnych panelov (60 W – 120 W STC)
vhodných na turistiku s cieľom dosiahnuť reálny výkon ~60 W v teréne.

Pre každý model dohľadá:
  - 3 písomné recenzie / testy reálneho výkonu cez DuckDuckGo
  - 3 YouTube videorecenzie vrátane názvu cez yt-dlp (ytsearch3:, bez sťahovania)

Výstup uloží do:
  - data.json (pre statickú webovú aplikáciu na GitHub Pages)
  - solarne_panely_prehlad.xlsx (prehľadná Excel záloha)
"""

from __future__ import annotations

import json
import random
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import yt_dlp

try:
    from ddgs import DDGS
    USING_DDGS = True
except ImportError:
    from duckduckgo_search import DDGS  # type: ignore[no-redef]
    USING_DDGS = False


ROOT_DIR = Path(__file__).resolve().parent
DATA_JSON_PATH = ROOT_DIR / "data.json"
EXCEL_PATH = ROOT_DIR / "solarne_panely_prehlad.xlsx"
CACHE_PATH = ROOT_DIR / ".scrape_cache.json"

# 49 reálnych modelov ľahkých skladacích solárnych panelov (60 W – 120 W STC)
# Reálny výkon v teréne (real_power_w) je orientačný odhad pri dobrom letnom slnku
# v strednej Európe (~68–76 % štítkovej STC hodnoty podľa typu článkov/povrchu).
PANELS: list[dict[str, Any]] = [
    {
        "brand": "BigBlue",
        "model": "BigBlue SolarPowa X60",
        "rated_power_w": 60,
        "real_power_w": 44,
        "weight_kg": 1.70,
        "price_eur": 115,
        "efficiency_pct": 24.7,
        "outputs": "USB-C PD 45 W, USB-A QC3.0 18 W, DC5521 + adaptéry",
        "dimensions_cm": "25,8 × 21,4 × 6,0 cm",
        "note": "N-Type články, ETFE povrch, krytie IP68 (telo panela). Veľmi kompaktný na batoh.",
    },
    {
        "brand": "BigBlue",
        "model": "BigBlue B406 80W",
        "rated_power_w": 80,
        "real_power_w": 56,
        "weight_kg": 3.10,
        "price_eur": 165,
        "efficiency_pct": 22.0,
        "outputs": "USB-C PD 30–45 W, USB-A QC3.0, DC / Anderson + 10-v-1 adaptéry",
        "dimensions_cm": "41,6 × 41,0 × 4,0 cm",
        "note": "Kufríkový skladací panel s integrovanými stojanmi a rukoväťou.",
    },
    {
        "brand": "BigBlue",
        "model": "BigBlue SolarPowa 100",
        "rated_power_w": 100,
        "real_power_w": 74,
        "weight_kg": 2.80,
        "price_eur": 185,
        "efficiency_pct": 25.0,
        "outputs": "MC4 + adaptér XT60/DC, USB-C PD 45 W, USB-A 18 W",
        "dimensions_cm": "53,1 × 55,3 × 3,5 cm",
        "note": "TOPCon N-Type články, IP68, výborný pomer výkon/hmotnosť pre reálnych ~70 W.",
    },
    {
        "brand": "Anker SOLIX",
        "model": "Anker SOLIX PS60",
        "rated_power_w": 60,
        "real_power_w": 45,
        "weight_kg": 1.77,
        "price_eur": 140,
        "efficiency_pct": 23.0,
        "outputs": "USB-C, USB-A, MC4",
        "dimensions_cm": "26,6 × 23,2 × 6,4 cm",
        "note": "Ľahký a odolný panel s krytím IP68, ľahko zbaliteľný na víkendové túry.",
    },
    {
        "brand": "Anker SOLIX",
        "model": "Anker SOLIX PS100 Bifacial",
        "rated_power_w": 100,
        "real_power_w": 76,
        "weight_kg": 2.80,
        "price_eur": 195,
        "efficiency_pct": 23.0,
        "outputs": "MC4 (súčasťou adaptéry XT60/DC), kompaktné puzdro",
        "dimensions_cm": "51,0 × 60,0 × 6,4 cm",
        "note": "Obojstranný (bifacial) panel – dokáže zachytiť aj odrazené svetlo. Super váha.",
    },
    {
        "brand": "Anker",
        "model": "Anker 625 Solar Panel 100W",
        "rated_power_w": 100,
        "real_power_w": 72,
        "weight_kg": 5.00,
        "price_eur": 240,
        "efficiency_pct": 23.0,
        "outputs": "XT60 (cez adaptér), USB-C 15 W, USB-A 12 W",
        "dimensions_cm": "52,5 × 47,0 × 8,5 cm",
        "note": "Robustná konštrukcia s ukazovateľom uhla slnka, ťažší skôr na autokemping.",
    },
    {
        "brand": "EcoFlow",
        "model": "EcoFlow 60W Portable Type-C",
        "rated_power_w": 60,
        "real_power_w": 45,
        "weight_kg": 1.90,
        "price_eur": 119,
        "efficiency_pct": 25.0,
        "outputs": "USB-C PD 60 W, XT60",
        "dimensions_cm": "31,7 × 30,9 × 4,0 cm",
        "note": "Nová generácia N-Type, extrémne čisté riešenie bez potreby powerbanky s adaptérmi.",
    },
    {
        "brand": "EcoFlow",
        "model": "EcoFlow 100W Flexible",
        "rated_power_w": 100,
        "real_power_w": 74,
        "weight_kg": 2.30,
        "price_eur": 130,
        "efficiency_pct": 23.0,
        "outputs": "MC4 (bez USB regulátora)",
        "dimensions_cm": "105,5 × 61,2 × 2,5 cm (ohybný)",
        "note": "Ultraľahký ohybný panel (nie je skladací do tašky), vhodný na stan/karavan.",
    },
    {
        "brand": "EcoFlow",
        "model": "EcoFlow 110W Portable NextGen",
        "rated_power_w": 110,
        "real_power_w": 82,
        "weight_kg": 3.30,
        "price_eur": 159,
        "efficiency_pct": 25.0,
        "outputs": "MC4 / XT60i (cez priložený kábel)",
        "dimensions_cm": "42,0 × 48,0 × 2,5 cm",
        "note": "Ľahšia verzia obľúbenej 110 W série s IP68 a solárnym vodováhom na presné nastavenie.",
    },
    {
        "brand": "Allpowers",
        "model": "Allpowers SP026 60W",
        "rated_power_w": 60,
        "real_power_w": 42,
        "weight_kg": 2.40,
        "price_eur": 99,
        "efficiency_pct": 22.0,
        "outputs": "DC 18 V, USB-C PD, 2× USB-A, MC4 adaptér",
        "dimensions_cm": "38,0 × 25,5 × 7,0 cm",
        "note": "Cenovo dostupný skladací panel so vstavanými nožičkami a vreckom na káble.",
    },
    {
        "brand": "Allpowers",
        "model": "Allpowers SP012 100W",
        "rated_power_w": 100,
        "real_power_w": 70,
        "weight_kg": 2.15,
        "price_eur": 129,
        "efficiency_pct": 22.5,
        "outputs": "DC 18 V, 2× USB-A, adaptéry na powerstanice",
        "dimensions_cm": "32,0 × 19,0 × 8,0 cm",
        "note": "Jeden z najľahších 100 W skladacích panelov v prijateľnej cene (ľahké plátno).",
    },
    {
        "brand": "Allpowers",
        "model": "Allpowers SP027 100W",
        "rated_power_w": 100,
        "real_power_w": 70,
        "weight_kg": 3.05,
        "price_eur": 105,
        "efficiency_pct": 23.0,
        "outputs": "MC4, DC5525, USB-C PD, USB-A",
        "dimensions_cm": "51,0 × 65,0 × 3,0 cm",
        "note": "Populárny pomer cena/výkon s pevnými stojanmi a odolnosťou IP66.",
    },
    {
        "brand": "Allpowers",
        "model": "Allpowers SF100 Flexible 100W",
        "rated_power_w": 100,
        "real_power_w": 72,
        "weight_kg": 2.20,
        "price_eur": 99,
        "efficiency_pct": 23.0,
        "outputs": "MC4",
        "dimensions_cm": "58,7 × 58,7 × 0,6 cm (ohybný)",
        "note": "Tenký ETFE flexibilný panel s montážnymi okami, veľmi ľahký a lacný.",
    },
    {
        "brand": "Jackery",
        "model": "Jackery SolarSaga 80",
        "rated_power_w": 80,
        "real_power_w": 62,
        "weight_kg": 5.10,
        "price_eur": 259,
        "efficiency_pct": 25.0,
        "outputs": "DC8020 (reflexný obal súčasťou)",
        "dimensions_cm": "90,6 × 52,8 × 2,7 cm (pevný)",
        "note": "Bifaciálny sklenený panel s reflexným puzdrom. Výborný výkon, ale ťažší na pešiu turistiku.",
    },
    {
        "brand": "Jackery",
        "model": "Jackery SolarSaga 100 Air",
        "rated_power_w": 100,
        "real_power_w": 74,
        "weight_kg": 3.20,
        "price_eur": 310,
        "efficiency_pct": 24.3,
        "outputs": "DC7909/8020, USB-C, USB-A",
        "dimensions_cm": "42,4 × 42,3 × 4,7 cm",
        "note": "Kompaktnejšia 4-dielna verzia legendárnej série SolarSaga 100.",
    },
    {
        "brand": "Jackery",
        "model": "Jackery SolarSaga 100",
        "rated_power_w": 100,
        "real_power_w": 74,
        "weight_kg": 3.60,
        "price_eur": 289,
        "efficiency_pct": 24.3,
        "outputs": "DC7909/8020, USB-C 15 W, USB-A 12 W",
        "dimensions_cm": "61,0 × 53,5 × 3,5 cm",
        "note": "Osvedčený 2-dielny panel s rukoväťou a rýchlym rozložením, IP68.",
    },
    {
        "brand": "Bluetti",
        "model": "Bluetti PV68",
        "rated_power_w": 68,
        "real_power_w": 49,
        "weight_kg": 3.40,
        "price_eur": 119,
        "efficiency_pct": 23.4,
        "outputs": "MC4",
        "dimensions_cm": "50,0 × 55,0 × 2,5 cm",
        "note": "Kvalitné ETFE spracovanie pre menšie stanice Bluetti, vyššia váha na 68 W.",
    },
    {
        "brand": "Bluetti",
        "model": "Bluetti PV100",
        "rated_power_w": 100,
        "real_power_w": 73,
        "weight_kg": 4.90,
        "price_eur": 169,
        "efficiency_pct": 23.4,
        "outputs": "MC4",
        "dimensions_cm": "59,5 × 56,5 × 3,5 cm",
        "note": "Spoľahlivý monokryštalický panel s dlhou životnosťou a krytím IP65.",
    },
    {
        "brand": "Bluetti",
        "model": "Bluetti SP120",
        "rated_power_w": 120,
        "real_power_w": 88,
        "weight_kg": 4.30,
        "price_eur": 269,
        "efficiency_pct": 23.4,
        "outputs": "MC4",
        "dimensions_cm": "47,4 × 47,1 × 7,5 cm",
        "note": "Skladací SunPower panel s výbornou stabilitou výkonu aj pri miernom opare.",
    },
    {
        "brand": "Goal Zero",
        "model": "Goal Zero Nomad 100",
        "rated_power_w": 100,
        "real_power_w": 72,
        "weight_kg": 4.60,
        "price_eur": 379,
        "efficiency_pct": 22.0,
        "outputs": "8 mm DC (modrý), možnosť reťazenia",
        "dimensions_cm": "52,0 × 39,4 × 5,1 cm",
        "note": "Odolná expedičná klasika od Goal Zero, vyššia cena aj hmotnosť.",
    },
    {
        "brand": "Renogy",
        "model": "Renogy E.Flex 80",
        "rated_power_w": 80,
        "real_power_w": 58,
        "weight_kg": 3.20,
        "price_eur": 155,
        "efficiency_pct": 22.5,
        "outputs": "MC4, USB-C PD, USB-A",
        "dimensions_cm": "63,1 × 43,5 × 2,5 cm",
        "note": "Kompaktný turistický panel s odolným laminovaním a pútkom na zavesenie.",
    },
    {
        "brand": "Renogy",
        "model": "Renogy E.Flex 100",
        "rated_power_w": 100,
        "real_power_w": 74,
        "weight_kg": 3.30,
        "price_eur": 125,
        "efficiency_pct": 22.5,
        "outputs": "MC4 + DC adaptéry, USB-C PD, USB-A",
        "dimensions_cm": "61,6 × 53,6 × 4,5 cm",
        "note": "Výborný pomer cena/hmotnosť/výkon v triede 100 W značkových panelov.",
    },
    {
        "brand": "Renogy",
        "model": "Renogy 120W Foldable",
        "rated_power_w": 120,
        "real_power_w": 88,
        "weight_kg": 4.20,
        "price_eur": 189,
        "efficiency_pct": 23.0,
        "outputs": "MC4, nastaviteľné stojany",
        "dimensions_cm": "67,0 × 55,1 × 2,5 cm",
        "note": "Ľahký 120 W panel vhodný aj pri horších svetelných podmienkach v horách.",
    },
    {
        "brand": "Nitecore",
        "model": "Nitecore FSP100",
        "rated_power_w": 100,
        "real_power_w": 74,
        "weight_kg": 2.10,
        "price_eur": 325,
        "efficiency_pct": 24.0,
        "outputs": "USB-C PD 60 W, 2× USB-A, DC7909",
        "dimensions_cm": "29,0 × 34,0 × 7,0 cm",
        "note": "Top voľba na ultralight turistiku: 8-dielne skladanie do rozmeru notebooku, IPX5.",
    },
    {
        "brand": "Ugreen",
        "model": "Ugreen SC100",
        "rated_power_w": 100,
        "real_power_w": 73,
        "weight_kg": 5.00,
        "price_eur": 219,
        "efficiency_pct": 23.0,
        "outputs": "XT60, priložené adaptéry pre stanice",
        "dimensions_cm": "54,0 × 39,0 × 6,0 cm",
        "note": "Stabilné stojany s heliomérom na nastavenie uhla, IP67, ťažší na chrbát.",
    },
    {
        "brand": "FlexSolar",
        "model": "FlexSolar C60",
        "rated_power_w": 60,
        "real_power_w": 43,
        "weight_kg": 2.50,
        "price_eur": 89,
        "efficiency_pct": 22.0,
        "outputs": "USB-C PD 45 W, USB-A QC3.0, DC5521 + adaptéry",
        "dimensions_cm": "35,0 × 23,0 × 5,5 cm",
        "note": "Cenovo prívetivý 60 W model s ETFE povrchom a priamym USB-C nabíjaním.",
    },
    {
        "brand": "FlexSolar",
        "model": "FlexSolar C100",
        "rated_power_w": 100,
        "real_power_w": 72,
        "weight_kg": 3.50,
        "price_eur": 149,
        "efficiency_pct": 23.0,
        "outputs": "USB-C PD, USB-A, DC5521 + adaptéry",
        "dimensions_cm": "68,9 × 61,1 × 3,5 cm",
        "note": "Univerzálny panel s dobrým príslušenstvom a jednoduchým prenosným vreckom.",
    },
    {
        "brand": "FlexSolar",
        "model": "FlexSolar C120 Pro",
        "rated_power_w": 120,
        "real_power_w": 86,
        "weight_kg": 4.00,
        "price_eur": 169,
        "efficiency_pct": 23.0,
        "outputs": "MC4, USB-C PD 60 W, USB-A QC3.0",
        "dimensions_cm": "56,4 × 35,8 × 4,1 cm",
        "note": "Vyššia rezerva výkonu pri relatívne nízkej hmotnosti na 120 W triedu.",
    },
    {
        "brand": "Flashfish",
        "model": "Flashfish TSP60",
        "rated_power_w": 60,
        "real_power_w": 41,
        "weight_kg": 1.90,
        "price_eur": 85,
        "efficiency_pct": 21.5,
        "outputs": "DC5521 + adaptéry, USB-C, USB-A QC3.0",
        "dimensions_cm": "45,6 × 41,7 × 5,0 cm",
        "note": "Nízka cena a hmotnosť pod 2 kg – solídny vstup do turistických panelov.",
    },
    {
        "brand": "Flashfish",
        "model": "Flashfish TSP100",
        "rated_power_w": 100,
        "real_power_w": 68,
        "weight_kg": 3.00,
        "price_eur": 119,
        "efficiency_pct": 22.0,
        "outputs": "DC5521 + adaptéry, USB-C PD, USB-A QC3.0",
        "dimensions_cm": "41,5 × 40,2 × 4,0 cm",
        "note": "Veľmi slušný pomer cena/reálny výkon v ľahšom balení okolo 3 kg.",
    },
    {
        "brand": "Choetech",
        "model": "Choetech SC007 80W",
        "rated_power_w": 80,
        "real_power_w": 57,
        "weight_kg": 3.55,
        "price_eur": 155,
        "efficiency_pct": 23.0,
        "outputs": "USB-C PD 60 W, USB-A QC3.0, DC + adaptéry",
        "dimensions_cm": "41,0 × 36,0 × 2,5 cm",
        "note": "Silný 60 W USB-C PD výstup priamo z panela, ideálny pre laptop a powerbanky.",
    },
    {
        "brand": "Choetech",
        "model": "Choetech SC008 120W",
        "rated_power_w": 120,
        "real_power_w": 85,
        "weight_kg": 4.60,
        "price_eur": 179,
        "efficiency_pct": 23.5,
        "outputs": "USB-C PD 60 W, 2× USB-A QC3.0, DC + adaptéry",
        "dimensions_cm": "47,0 × 36,5 × 7,0 cm",
        "note": "ETFE povrch, bohatá konektorová výbava, dobrá dostupnosť v EÚ e-shopoch.",
    },
    {
        "brand": "DaranEner",
        "model": "DaranEner SP100",
        "rated_power_w": 100,
        "real_power_w": 72,
        "weight_kg": 3.22,
        "price_eur": 139,
        "efficiency_pct": 22.4,
        "outputs": "MC4, XT60/DC adaptéry, USB-C, USB-A",
        "dimensions_cm": "55,0 × 56,8 × 3,5 cm",
        "note": "Prijateľná váha 3,2 kg, krytie IP65 a kompaktný rozmer po zložení.",
    },
    {
        "brand": "Rockpals",
        "model": "Rockpals SP002 60W",
        "rated_power_w": 60,
        "real_power_w": 42,
        "weight_kg": 2.49,
        "price_eur": 109,
        "efficiency_pct": 22.0,
        "outputs": "DC5521 + adaptéry, USB-C PD, USB-A QC3.0",
        "dimensions_cm": "34,0 × 35,1 × 6,0 cm",
        "note": "Overený turistický/kempingový model s plynulou reguláciou a stojanmi.",
    },
    {
        "brand": "Rockpals",
        "model": "Rockpals SP003 100W",
        "rated_power_w": 100,
        "real_power_w": 70,
        "weight_kg": 4.90,
        "price_eur": 189,
        "efficiency_pct": 22.0,
        "outputs": "MC4, DC5525, USB-C, USB-A",
        "dimensions_cm": "44,0 × 37,0 × 5,5 cm",
        "note": "Odolnejšia a ťažšia konštrukcia pre kemp, dobrý reálny výkon na slnku.",
    },
    {
        "brand": "Vtoman",
        "model": "Vtoman VS110",
        "rated_power_w": 110,
        "real_power_w": 80,
        "weight_kg": 5.20,
        "price_eur": 149,
        "efficiency_pct": 23.0,
        "outputs": "MC4 + 3-v-1 kábel (XT60/Anderson/DC)",
        "dimensions_cm": "62,8 × 59,7 × 3,5 cm",
        "note": "Výborná cena na 110 W, IP67, no hmotnosť je vhodnejšia do základného tábora.",
    },
    {
        "brand": "Oupes",
        "model": "Oupes 100W Foldable",
        "rated_power_w": 100,
        "real_power_w": 72,
        "weight_kg": 5.70,
        "price_eur": 159,
        "efficiency_pct": 23.0,
        "outputs": "MC4 / Anderson, IP65",
        "dimensions_cm": "55,5 × 59,0 × 5,0 cm",
        "note": "Odolný rám pre kemping a karavan, na dlhé túry s batohom už dosť ťažký.",
    },
    {
        "brand": "Elecaenta",
        "model": "Elecaenta LSFC-60",
        "rated_power_w": 60,
        "real_power_w": 44,
        "weight_kg": 1.90,
        "price_eur": 89,
        "efficiency_pct": 23.5,
        "outputs": "USB-C PD 45 W, USB-A QC3.0, DC5521 + adaptéry",
        "dimensions_cm": "36,5 × 36,0 × 0,5 cm",
        "note": "ETFE povrch, ľahký skladací dizajn a veľmi obľúbený medzi turistami.",
    },
    {
        "brand": "Elecaenta",
        "model": "Elecaenta LSFC-120",
        "rated_power_w": 120,
        "real_power_w": 87,
        "weight_kg": 4.20,
        "price_eur": 165,
        "efficiency_pct": 24.0,
        "outputs": "USB-C PD 45 W, USB-A QC3.0, DC + adaptéry",
        "dimensions_cm": "52,0 × 36,0 × 2,5 cm",
        "note": "Vysoká rezerva pre istých 60+ W aj pri mierne oblačnom dni.",
    },
    {
        "brand": "Fossibot",
        "model": "Fossibot SP100 Pro Bifacial",
        "rated_power_w": 100,
        "real_power_w": 76,
        "weight_kg": 3.10,
        "price_eur": 149,
        "efficiency_pct": 23.4,
        "outputs": "MC4 + XT60/DC adaptéry",
        "dimensions_cm": "52,0 × 60,2 × 4,2 cm",
        "note": "Bifaciálny 100 W panel so stojanmi a veľmi dobrou cenou v EÚ.",
    },
    {
        "brand": "Dokio",
        "model": "Dokio FFSP-110M",
        "rated_power_w": 110,
        "real_power_w": 72,
        "weight_kg": 2.50,
        "price_eur": 79,
        "efficiency_pct": 21.0,
        "outputs": "SAE + PWM regulátor (12 V / USB)",
        "dimensions_cm": "50,0 × 70,0 × 1,2 cm",
        "note": "Nízka hmotnosť (2,5 kg) a extrémne nízka cena. Jednoduchšie látkové spracovanie.",
    },
    {
        "brand": "BioLite",
        "model": "BioLite SolarPanel 100",
        "rated_power_w": 100,
        "real_power_w": 74,
        "weight_kg": 4.30,
        "price_eur": 315,
        "efficiency_pct": 23.0,
        "outputs": "USB-C PD 45 W, USB-A, HPP (High Power Pole)",
        "dimensions_cm": "51,0 × 36,2 × 3,8 cm",
        "note": "Premyslený outdoor dizajn so slnečnými hodinami na nastavenie ideálneho uhla.",
    },
    {
        "brand": "Soshine",
        "model": "Soshine 60W Portable",
        "rated_power_w": 60,
        "real_power_w": 41,
        "weight_kg": 1.80,
        "price_eur": 89,
        "efficiency_pct": 22.0,
        "outputs": "DC5521, USB-C, USB-A",
        "dimensions_cm": "36,5 × 36,0 × 4,5 cm",
        "note": "Ľahký rozpočtový panel s hmotnosťou pod 2 kg pre minimalistov.",
    },
    {
        "brand": "PowerOak / Voltero",
        "model": "PowerOak / Voltero S120",
        "rated_power_w": 120,
        "real_power_w": 86,
        "weight_kg": 4.20,
        "price_eur": 179,
        "efficiency_pct": 23.0,
        "outputs": "MC4 (súčasťou predlžovacie káble)",
        "dimensions_cm": "42,0 × 29,0 × 3,0 cm",
        "note": "Kvalitný európsky rebrand ETFE panelov so stabilným výkonom v teréne.",
    },
    {
        "brand": "VEVOR",
        "model": "VEVOR 60W Foldable N-Type",
        "rated_power_w": 60,
        "real_power_w": 45,
        "weight_kg": 1.83,
        "price_eur": 60,
        "efficiency_pct": 24.0,
        "outputs": "MC4, USB-C, USB-A QC3.0, DC",
        "dimensions_cm": "31,0 × 23,0 × 5,0 cm",
        "note": "Veľmi lacný a kompaktný 16BB N-Type skladací panel, IP65, ideálny na ľahké výlety.",
    },
    {
        "brand": "VEVOR",
        "model": "VEVOR 100W Flexible Solar Panel",
        "rated_power_w": 100,
        "real_power_w": 73,
        "weight_kg": 1.55,
        "price_eur": 67,
        "efficiency_pct": 23.0,
        "outputs": "MC4 (bez USB regulátora)",
        "dimensions_cm": "96,5 × 58,0 × 0,2 cm (ohybný)",
        "note": "Extrémne ľahký ohybný panel (nie je skladací do tašky), super pomer cena/výkon/hmotnosť.",
    },
    {
        "brand": "VEVOR",
        "model": "VEVOR 100W Foldable N-Type (Frame Kit)",
        "rated_power_w": 100,
        "real_power_w": 74,
        "weight_kg": 7.32,
        "price_eur": 96,
        "efficiency_pct": 24.0,
        "outputs": "MC4, 30A PWM regulátor, USB-A, USB-C, DC",
        "dimensions_cm": "69,3 × 42,0 × 6,3 cm",
        "note": "Cenovo dostupný 16BB N-Type skladací kit s rámom a 30A regulátorom (IP67). Ťažší — skôr do kempu/auta.",
    },
    {
        "brand": "VEVOR",
        "model": "VEVOR 100W Bifacial Foldable 16BB",
        "rated_power_w": 100,
        "real_power_w": 76,
        "weight_kg": 3.70,
        "price_eur": 95,
        "efficiency_pct": 24.0,
        "outputs": "MC4, USB-C, USB-A QC3.0, DC",
        "dimensions_cm": "60,5 × 60,8 × 4,0 cm",
        "note": "2-dielny obojstranný (bifacial) 16BB N-Type skladací kufrík, IP65, výborná cena na VEVOR EÚ webe.",
    },
    {
        "brand": "VEVOR",
        "model": "VEVOR 120W Foldable ETFE",
        "rated_power_w": 120,
        "real_power_w": 86,
        "weight_kg": 5.39,
        "price_eur": 119,
        "efficiency_pct": 23.0,
        "outputs": "18 V DC, USB-C, 2× USB-A QC3.0",
        "dimensions_cm": "47,9 × 53,5 × 3,0 cm",
        "note": "Odolný ETFE panel s IP67 za výbornú cenu, hmotnosťou vhodnejší skôr do kempu.",
    },
]


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def power_category(rated_power_w: int) -> str:
    if rated_power_w <= 68:
        return "60 W"
    if rated_power_w <= 90:
        return "80 W"
    return "100 W+"


def load_cache() -> dict[str, Any]:
    if CACHE_PATH.exists():
        try:
            return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
    return {}


def save_cache(cache: dict[str, Any]) -> None:
    CACHE_PATH.write_text(
        json.dumps(cache, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def fetch_web_reviews(model: str, max_results: int = 3, retries: int = 2) -> list[dict[str, str]]:
    """Vyhľadá 3 písomné recenzie / testy reálneho výkonu cez DDGS (DuckDuckGo/Yahoo)."""
    query = f"{model} solar panel review real world output test"
    backends = ["yahoo", "duckduckgo", "bing"] if USING_DDGS else [None]
    skip_domains = ("youtube.com", "youtu.be", "reddit.com/r/u_", "pinterest.", "facebook.com")

    for attempt in range(retries + 1):
        for backend in backends:
            try:
                results: list[dict[str, str]] = []
                seen_urls: set[str] = set()
                with DDGS() as ddgs:
                    kwargs: dict[str, Any] = {"max_results": max_results + 5}
                    if backend:
                        kwargs["backend"] = backend
                    raw_results = list(ddgs.text(query, **kwargs))
                    for item in raw_results:
                        href = (item.get("href") or "").strip()
                        title = (item.get("title") or "").strip()
                        snippet = (item.get("body") or "").strip()
                        if not href or not title:
                            continue
                        # Vyžaduj reálnu absolútnu HTTP(S) URL (nie /go/v1/ presmerovanie)
                        if not (href.startswith("http://") or href.startswith("https://")):
                            continue
                        lower_href = href.lower()
                        if any(dom in lower_href for dom in skip_domains):
                            continue
                        if href in seen_urls:
                            continue
                        seen_urls.add(href)
                        results.append(
                            {
                                "title": title,
                                "url": href,
                                "snippet": snippet[:220],
                            }
                        )
                        if len(results) >= max_results:
                            break
                if len(results) >= 2:
                    return results
                if results:
                    # Ak máme len 1 výsledok, skús ešte ďalší backend, ale ulož si ho ako zálohu
                    time.sleep(0.8)
                    return results
            except Exception as exc:
                msg = str(exc)
                if "No results found" in msg:
                    continue
                wait_s = 2.0 + attempt * 2.5 + random.uniform(0.4, 1.5)
                print(f"  [Search upozornenie] {model} [{backend}] (pokus {attempt + 1}): {exc} -> čakám {wait_s:.1f}s")
                time.sleep(wait_s)
        if attempt < retries:
            time.sleep(1.5 + attempt * 1.5)
    return []


def fetch_youtube_reviews(model: str, max_results: int = 3, retries: int = 2) -> list[dict[str, str]]:
    """Vyhľadá 3 YouTube videorecenzie cez yt-dlp (ytsearch3:) bez sťahovania videí."""
    query = f"ytsearch{max_results}:{model} solar panel review test"
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "skip_download": True,
        "ignoreerrors": True,
    }
    for attempt in range(retries + 1):
        try:
            videos: list[dict[str, str]] = []
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(query, download=False)
                entries = (info or {}).get("entries") or []
                for entry in entries:
                    if not entry:
                        continue
                    vid_id = entry.get("id")
                    url = entry.get("url") or (
                        f"https://www.youtube.com/watch?v={vid_id}" if vid_id else ""
                    )
                    if url and not url.startswith("http"):
                        url = f"https://www.youtube.com/watch?v={url}"
                    title = (entry.get("title") or "").strip()
                    channel = (entry.get("channel") or entry.get("uploader") or "").strip()
                    if not url or not title:
                        continue
                    videos.append(
                        {
                            "title": title,
                            "url": url,
                            "channel": channel,
                        }
                    )
                    if len(videos) >= max_results:
                        break
            if videos:
                return videos
        except Exception as exc:
            wait_s = 2.5 + attempt * 2.5 + random.uniform(0.4, 1.5)
            print(f"  [YT upozornenie] {model} (pokus {attempt + 1}): {exc} -> čakám {wait_s:.1f}s")
            time.sleep(wait_s)
    return []


# Preferované oficiálne domény výrobcov pre presnejší odkaz na produkt
BRAND_DOMAINS: dict[str, tuple[str, ...]] = {
    "BigBlue": ("bigblue-tech.com", "ibigblue.com"),
    "Anker SOLIX": ("anker.com",),
    "Anker": ("anker.com",),
    "EcoFlow": ("ecoflow.com",),
    "Allpowers": ("iallpowers.eu", "iallpowers.com", "allpowers.com"),
    "Jackery": ("jackery.com",),
    "Bluetti": ("bluettipower.eu", "bluettipower.com"),
    "Goal Zero": ("goalzero.com",),
    "Renogy": ("renogy.com",),
    "Nitecore": ("nitecore.com", "nitecorestore.com"),
    "Ugreen": ("ugreen.com",),
    "FlexSolar": ("flexsolarenergies.com",),
    "Flashfish": ("flashfishtech.com", "ffflashfish.com"),
    "Choetech": ("choetech.com",),
    "DaranEner": ("daranener.com", "daranener.de"),
    "Rockpals": ("rockpals.com",),
    "Vtoman": ("vtoman.com",),
    "Oupes": ("oupes.com",),
    "Elecaenta": ("elecaenta.com",),
    "Fossibot": ("fossibot.com",),
    "Dokio": ("dokiosolar.com", "dokio.com"),
    "BioLite": ("bioliteenergy.com",),
    "Soshine": ("soshine.com.cn", "soshine.com"),
    "PowerOak / Voltero": ("poweroak.eu", "voltero.com"),
    "VEVOR": ("vevor.com", "eur.vevor.com", "vevor.de"),
}


def fetch_product_url(brand: str, model: str, retries: int = 2) -> str:
    """Vyhľadá oficiálnu alebo obchodnú stránku produktu cez DDGS."""
    preferred = BRAND_DOMAINS.get(brand, ())
    skip_domains = (
        "youtube.com",
        "youtu.be",
        "pinterest.",
        "facebook.com",
        "instagram.com",
        "tiktok.com",
        "reddit.com",
        "quora.com",
        "wikipedia.org",
    )
    query = f"{model} solar panel official product page"
    backends = ["yahoo", "duckduckgo", "bing"] if USING_DDGS else [None]

    for attempt in range(retries + 1):
        candidates: list[tuple[int, str]] = []
        for backend in backends:
            try:
                with DDGS() as ddgs:
                    kwargs: dict[str, Any] = {"max_results": 8}
                    if backend:
                        kwargs["backend"] = backend
                    raw_results = list(ddgs.text(query, **kwargs))
                for rank, item in enumerate(raw_results):
                    href = (item.get("href") or "").strip()
                    if not (href.startswith("http://") or href.startswith("https://")):
                        continue
                    lower = href.lower()
                    if any(dom in lower for dom in skip_domains):
                        continue
                    score = 100 - rank
                    if any(dom in lower for dom in preferred):
                        score += 500
                    if any(k in lower for k in ("/products/", "/product/", "/solar-panel", "/shop/")):
                        score += 60
                    if any(k in lower for k in ("/review", "blog", "forum", "news", "youtube")):
                        score -= 120
                    if any(k in lower for k in ("amazon.", "ebay.", "aliexpress.")):
                        score -= 20
                    candidates.append((score, href))
                if candidates:
                    candidates.sort(key=lambda x: x[0], reverse=True)
                    if candidates[0][0] >= 500 or backend == "yahoo":
                        return candidates[0][1]
            except Exception as exc:
                msg = str(exc)
                if "No results found" in msg:
                    continue
                wait_s = 1.8 + attempt * 2.0 + random.uniform(0.3, 1.0)
                print(f"  [Product URL upozornenie] {model} [{backend}]: {exc} -> čakám {wait_s:.1f}s")
                time.sleep(wait_s)
        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            return candidates[0][1]
    return ""


def build_record(
    base: dict[str, Any],
    reviews: list[dict[str, str]],
    videos: list[dict[str, str]],
    product_url: str = "",
) -> dict[str, Any]:
    rated = base["rated_power_w"]
    real = base["real_power_w"]
    weight = base["weight_kg"]
    price = base["price_eur"]
    return {
        "id": slugify(base["model"]),
        "brand": base["brand"],
        "model": base["model"],
        "rated_power_w": rated,
        "real_power_w": real,
        "weight_kg": round(weight, 2),
        "price_eur": round(price),
        "power_to_weight_rated": round(rated / weight, 1),
        "power_to_weight_real": round(real / weight, 1),
        "price_per_real_w": round(price / real, 2),
        "efficiency_pct": base["efficiency_pct"],
        "category_power": power_category(rated),
        "outputs": base["outputs"],
        "dimensions_cm": base.get("dimensions_cm", ""),
        "note": base["note"],
        "product_url": product_url,
        "reviews": reviews,
        "youtube_reviews": videos,
    }


def export_excel(records: list[dict[str, Any]]) -> None:
    rows = []
    for rec in records:
        row: dict[str, Any] = {
            "Značka": rec["brand"],
            "Model": rec["model"],
            "Kategória": rec["category_power"],
            "Štítkový výkon (W)": rec["rated_power_w"],
            "Odhadovaný reálny výkon (W)": rec["real_power_w"],
            "Hmotnosť (kg)": rec["weight_kg"],
            "Orientačná cena (EUR)": rec["price_eur"],
            "Pomer reálny výkon/hmotnosť (W/kg)": rec["power_to_weight_real"],
            "Pomer štítkový výkon/hmotnosť (W/kg)": rec["power_to_weight_rated"],
            "Cena na reálny watt (EUR/W)": rec["price_per_real_w"],
            "Účinnosť článkov (%)": rec["efficiency_pct"],
            "Rozmer (zložený)": rec.get("dimensions_cm", ""),
            "Výstupy": rec["outputs"],
            "Odkaz na produkt": rec.get("product_url", ""),
            "Poznámka": rec["note"],
        }
        for i in range(3):
            rev = rec["reviews"][i] if i < len(rec["reviews"]) else None
            row[f"Recenzia {i + 1} – názov"] = rev["title"] if rev else ""
            row[f"Recenzia {i + 1} – URL"] = rev["url"] if rev else ""
        for i in range(3):
            vid = rec["youtube_reviews"][i] if i < len(rec["youtube_reviews"]) else None
            row[f"YouTube {i + 1} – názov"] = vid["title"] if vid else ""
            row[f"YouTube {i + 1} – URL"] = vid["url"] if vid else ""
        rows.append(row)

    df = pd.DataFrame(rows)
    with pd.ExcelWriter(EXCEL_PATH, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Solárne panely")
        ws = writer.sheets["Solárne panely"]
        ws.freeze_panes = "C2"
        ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            col_letter = col[0].column_letter
            max_len = max((len(str(cell.value or "")) for cell in col), default=12)
            ws.column_dimensions[col_letter].width = min(max(max_len + 2, 12), 48)


def main() -> None:
    print(f"Spúšťam zber dát pre {len(PANELS)} skladacích solárnych panelov...")
    cache = load_cache()
    records: list[dict[str, Any]] = []

    for idx, panel in enumerate(PANELS, start=1):
        model_id = slugify(panel["model"])
        cached = cache.get(model_id)
        print(f"[{idx:02d}/{len(PANELS)}] {panel['model']} ({panel['rated_power_w']} W / {panel['weight_kg']} kg)")

        if cached and cached.get("reviews") and cached.get("youtube_reviews") and cached.get("product_url"):
            reviews = cached["reviews"]
            videos = cached["youtube_reviews"]
            product_url = cached["product_url"]
            print("  -> načítané z lokálnej cache")
        else:
            reviews = (cached or {}).get("reviews") or fetch_web_reviews(panel["model"], max_results=3)
            time.sleep(random.uniform(1.4, 2.4))
            videos = (cached or {}).get("youtube_reviews") or fetch_youtube_reviews(panel["model"], max_results=3)
            time.sleep(random.uniform(1.0, 2.0))
            product_url = (cached or {}).get("product_url") or fetch_product_url(panel["brand"], panel["model"])
            time.sleep(random.uniform(1.0, 1.8))

            cache[model_id] = {
                "reviews": reviews,
                "youtube_reviews": videos,
                "product_url": product_url,
            }
            save_cache(cache)
            print(f"  -> nájdené: {len(reviews)} recenzií, {len(videos)} YT videí, URL: {'áno' if product_url else 'nie'}")

        records.append(build_record(panel, reviews, videos, product_url))

    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "count": len(records),
        "currency": "EUR",
        "note": "Reálny výkon v teréne je odhad pre letné slnko v strednej Európe (~68–76 % STC). Ceny a hmotnosti sú orientačné.",
        "panels": records,
    }

    DATA_JSON_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    export_excel(records)

    # Odstráň pomocnú cache len ak majú všetky modely dáta
    if all(r["reviews"] and r["youtube_reviews"] for r in records) and CACHE_PATH.exists():
        CACHE_PATH.unlink()

    print("\nHotovo!")
    print(f"  JSON:  {DATA_JSON_PATH} ({len(records)} modelov)")
    print(f"  Excel: {EXCEL_PATH}")


if __name__ == "__main__":
    main()
