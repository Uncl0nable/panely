# SolarPorovnávač (skladacie solárne panely 60 W – 120 W)

Statická webová aplikácia na štýl porovnávača Heuréka pre výber malého a ľahkého skladacieho solárneho panela na turistiku s cieľom dosiahnuť **reálny výkon okolo 60 W** v teréne.

Celý web beží čisto staticky (`index.html`, `style.css`, `app.js`, `data.json`) a je pripravený na nasadenie cez **GitHub Pages**.

## Zber dát (Python scraper)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python scrape_panels.py
```

Skript `scrape_panels.py`:
- obsahuje **49 reálnych modelov** skladacích solárnych panelov (60 W – 120 W STC),
- pre každý model dohľadá **3 písomné recenzie / testy** cez DuckDuckGo,
- pre každý model dohľadá **3 YouTube recenzie** vrátane názvu cez `yt-dlp` (`ytsearch3:`, bez sťahovania videí),
- uloží výsledky do `data.json` (pre web) a `solarne_panely_prehlad.xlsx` (Excel záloha).

## Lokálne spustenie webu

```bash
python3 -m http.server 8000
```

Následne otvor `http://localhost:8000`.
