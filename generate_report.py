#!/usr/bin/env python3
"""
Calorie Tracker Report Generator
Fetches live data from Google Sheets (tabs Podaci, Total, Baza) and generates an interactive, modern HTML report.
"""

import sys
import os
import json
import csv
import urllib.request
from datetime import datetime

SPREADSHEET_ID = "1d50JU6jF67O3E-kT6pf3fM-fVy8AjQKN_9d71HzZu_I"
GID_PODACI = "0"
GID_TOTAL = "285713744"
GID_BAZA = "598716833"

def parse_num(v):
    if not v:
        return 0.0
    v = str(v).strip().replace(" ", "")
    if "#" in v:
        return 0.0
    if "," in v and "." in v:
        v = v.replace(".", "").replace(",", ".")
    elif "," in v:
        v = v.replace(",", ".")
    try:
        return round(float(v), 2)
    except:
        return 0.0

def fetch_csv(gid):
    url = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/export?format=csv&gid={gid}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req) as resp:
        content = resp.read().decode("utf-8")
    return list(csv.reader(content.splitlines()))

def build_dataset():
    total_rows = fetch_csv(GID_TOTAL)
    podaci_rows = fetch_csv(GID_PODACI)

    daily_totals = []
    weekly_totals = []

    # Parse Total tab
    for r in total_rows[1:]:
        if not r:
            continue
        # Day info (Cols 0-6)
        if len(r) > 0 and r[0].strip():
            date = r[0].strip()
            kcal = parse_num(r[4]) if len(r) > 4 else 0
            if kcal > 0:
                daily_totals.append({
                    "date": date,
                    "p": parse_num(r[1]) if len(r) > 1 else 0,
                    "c": parse_num(r[2]) if len(r) > 2 else 0,
                    "f": parse_num(r[3]) if len(r) > 3 else 0,
                    "kcal": kcal,
                    "active": parse_num(r[5]) if len(r) > 5 else 0,
                    "net": parse_num(r[6]) if len(r) > 6 else 0
                })
        
        # Week info (Cols 9-15)
        if len(r) > 13 and r[9].strip() and r[13].strip() and r[13].strip() != "0":
            weekly_totals.append({
                "week": r[9].strip(),
                "p": parse_num(r[10]),
                "c": parse_num(r[11]),
                "f": parse_num(r[12]),
                "kcal": parse_num(r[13]),
                "active": parse_num(r[14]) if len(r) > 14 else 0,
                "net": parse_num(r[15]) if len(r) > 15 else 0
            })

    # Parse Podaci tab (meals)
    meals_by_date = {}
    food_stats = {}
    for r in podaci_rows[1:]:
        if not r or not r[0].strip():
            continue
        date = r[0].strip()
        name = r[1].strip() if len(r) > 1 else ""
        qty = r[2].strip() if len(r) > 2 else ""
        p = parse_num(r[3]) if len(r) > 3 else 0
        c = parse_num(r[4]) if len(r) > 4 else 0
        f = parse_num(r[5]) if len(r) > 5 else 0
        kcal = parse_num(r[6]) if len(r) > 6 else 0
        
        meal = {"name": name, "qty": qty, "p": p, "c": c, "f": f, "kcal": kcal}
        meals_by_date.setdefault(date, []).append(meal)
        
        if name:
            if name not in food_stats:
                food_stats[name] = {"count": 0, "total_kcal": 0, "total_p": 0}
            food_stats[name]["count"] += 1
            food_stats[name]["total_kcal"] += kcal
            food_stats[name]["total_p"] += p

    top_foods = sorted(
        [{"name": k, "count": v["count"], "total_kcal": round(v["total_kcal"], 1), "total_p": round(v["total_p"], 1)} 
         for k, v in food_stats.items()],
        key=lambda x: x["count"],
        reverse=True
    )

    return {
        "generated_at": datetime.now().strftime("%d.%m.%Y. %H:%M"),
        "daily": daily_totals,
        "weekly": weekly_totals,
        "meals_by_date": meals_by_date,
        "top_foods": top_foods,
        "updated": True
    }

def generate_html(data):
    json_data = json.dumps(data, ensure_ascii=False)
    
    html = f"""<!DOCTYPE html>
<html lang="hr" class="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Izvještaj o Prehrani & Kalorijama</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    :root {{
      --bg: #0f172a;
      --card-bg: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --accent: #38bdf8;
      --protein: #f43f5e;
      --carbs: #38bdf8;
      --fat: #fbbf24;
      --kcal: #a855f7;
    }}
    body {{
      background-color: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }}
    .custom-scrollbar::-webkit-scrollbar {{
      width: 6px;
      height: 6px;
    }}
    .custom-scrollbar::-webkit-scrollbar-thumb {{
      background: #475569;
      border-radius: 4px;
    }}
  </style>
</head>
<body class="p-4 sm:p-6 lg:p-8 min-h-screen">
  <div class="max-w-7xl mx-auto space-y-6">
    
    <!-- Top Header -->
    <header class="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-[var(--border)]">
      <div>
        <div class="flex items-center gap-3">
          <span class="inline-flex items-center justify-center w-10 h-10 rounded-xl bg-purple-500/20 text-purple-400 font-bold text-xl">🥗</span>
          <div>
            <h1 class="text-2xl sm:text-3xl font-extrabold tracking-tight">Izvještaj o Prehrani & Kalorijama</h1>
            <p class="text-sm text-[var(--text-muted)]">Analiza i praćenje unosa iz Google Sheets tablice</p>
          </div>
        </div>
      </div>
      
      <div class="flex flex-wrap items-center gap-3">
        <div class="text-xs text-[var(--text-muted)] bg-[var(--card-bg)] px-3 py-2 rounded-lg border border-[var(--border)]">
          Zadnje ažurirano: <span id="syncTime" class="text-[var(--text)] font-medium">{data['generated_at']}</span>
        </div>
        <button onclick="refreshData(this)" id="refreshBtn" class="flex items-center gap-2 bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold px-4 py-2 rounded-lg transition active:scale-95 shadow-sm shadow-sky-600/30">
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path></svg>
          <span id="refreshBtnText">Osvježi Prikaz</span>
        </button>

      </div>
    </header>

    <!-- TODAY OVERVIEW SECTION (Prvo što vidiš na vrhu) -->
    <section class="bg-gradient-to-br from-slate-900 to-[var(--card-bg)] p-4 sm:p-5 rounded-2xl border-2 border-purple-500/30 shadow-lg shadow-purple-900/10 space-y-4">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-[var(--border)]">
        <div class="flex flex-wrap items-center gap-2">
          <span class="inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-bold bg-purple-500/20 text-purple-300 border border-purple-500/30 tracking-wide uppercase" id="todayBadge">
            DANAŠNJI UNOS
          </span>

          <!-- Mini Dropdown Calendar Date Picker -->
          <div class="relative inline-flex items-center gap-1" id="topCalendarContainer">
            <button type="button" onclick="stepTopDay(-1)" id="prevDayBtn" title="Prethodni zabilježeni dan" class="p-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700/80 transition disabled:opacity-30 disabled:pointer-events-none">
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path></svg>
            </button>

            <button type="button" onclick="toggleMiniCalendar(event)" id="calendarTriggerBtn" class="inline-flex items-center gap-2 px-3 py-1 rounded-lg bg-slate-800/90 hover:bg-slate-700/90 border border-purple-500/35 hover:border-purple-400/70 transition cursor-pointer group">
              <svg class="w-4 h-4 text-purple-400 group-hover:text-purple-300 transition shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"></path></svg>
              <span class="text-base sm:text-lg font-black text-white tracking-tight" id="todayDateText">-</span>
              <svg id="calendarChevron" class="w-3.5 h-3.5 text-slate-400 group-hover:text-white transition-transform duration-150 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
            </button>

            <button type="button" onclick="stepTopDay(1)" id="nextDayBtn" title="Sljedeći zabilježeni dan" class="p-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700/80 transition disabled:opacity-30 disabled:pointer-events-none">
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path></svg>
            </button>

            <button type="button" onclick="jumpToLatestDay(event)" id="backToTodayBtn" class="hidden text-[11px] font-semibold px-2 py-1 rounded-lg bg-sky-500/15 hover:bg-sky-500/25 text-sky-300 border border-sky-500/30 transition">
              Danas ↺
            </button>

            <!-- Dropdown Mini Calendar Popover -->
            <div id="miniCalendarDropdown" class="hidden absolute left-0 top-full mt-2 z-50 w-64 sm:w-72 bg-slate-900/95 backdrop-blur-md border border-slate-700 rounded-2xl shadow-2xl shadow-black/70 p-3.5 select-none">
              <div class="flex items-center justify-between mb-3">
                <button type="button" onclick="changeCalMonth(-1, event)" class="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition" title="Prethodni mjesec">
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path></svg>
                </button>
                <span class="text-xs font-bold text-white uppercase tracking-wider" id="calMonthLabel">-</span>
                <button type="button" onclick="changeCalMonth(1, event)" class="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition" title="Sljedeći mjesec">
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path></svg>
                </button>
              </div>

              <div class="grid grid-cols-7 gap-1 text-center text-[10px] font-semibold text-slate-500 mb-1.5">
                <div>Po</div><div>Ut</div><div>Sr</div><div>Če</div><div>Pe</div><div>Su</div><div>Ne</div>
              </div>

              <div class="grid grid-cols-7 gap-1" id="calDaysGrid">
                <!-- Popunjeno kroz JS -->
              </div>

              <div class="mt-3 pt-2.5 border-t border-slate-800 flex items-center justify-between text-[11px]">
                <span class="flex items-center gap-1.5 text-slate-400">
                  <span class="w-1.5 h-1.5 rounded-full bg-purple-400"></span> Ima unosa
                </span>
                <button type="button" onclick="jumpToLatestDay(event)" class="text-sky-400 hover:text-sky-300 font-semibold px-2 py-0.5 rounded hover:bg-slate-800 transition" id="calTodayFooterBtn">
                  Danas
                </button>
              </div>
            </div>
          </div>

          <span class="text-xs bg-slate-800 text-slate-300 px-2.5 py-0.5 rounded-full font-mono font-medium" id="todayMealsCountBadge">0 stavki</span>
        </div>
        
        <div class="flex items-baseline gap-2">
          <span class="text-xs text-[var(--text-muted)] font-medium">Ukupno uneseno:</span>
          <span class="text-2xl sm:text-3xl font-black text-purple-400 font-mono tracking-tight" id="todayTotalKcal">-</span>
        </div>
      </div>

      <!-- Today Macro Cards -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 sm:gap-3 text-xs">
        <div class="bg-slate-900/80 p-3 rounded-xl border border-rose-500/20">
          <div class="text-[11px] font-medium text-rose-400 flex items-center justify-between">
            <span>Proteini</span>
            <span class="w-2 h-2 rounded-full bg-rose-500"></span>
          </div>
          <div class="text-xl font-black text-white mt-1 font-mono" id="todayProtein">-</div>
          <div class="text-[10px] text-slate-400 mt-0.5" id="todayProteinPct">-</div>
        </div>

        <div class="bg-slate-900/80 p-3 rounded-xl border border-sky-500/20">
          <div class="text-[11px] font-medium text-sky-400 flex items-center justify-between">
            <span>Ugljikohidrati</span>
            <span class="w-2 h-2 rounded-full bg-sky-500"></span>
          </div>
          <div class="text-xl font-black text-white mt-1 font-mono" id="todayCarbs">-</div>
          <div class="text-[10px] text-slate-400 mt-0.5" id="todayCarbsPct">-</div>
        </div>

        <div class="bg-slate-900/80 p-3 rounded-xl border border-amber-500/20">
          <div class="text-[11px] font-medium text-amber-400 flex items-center justify-between">
            <span>Masti</span>
            <span class="w-2 h-2 rounded-full bg-amber-500"></span>
          </div>
          <div class="text-xl font-black text-white mt-1 font-mono" id="todayFats">-</div>
          <div class="text-[10px] text-slate-400 mt-0.5" id="todayFatsPct">-</div>
        </div>

        <div class="bg-slate-900/80 p-3 rounded-xl border border-indigo-500/20">
          <div class="text-[11px] font-medium text-indigo-400 flex items-center justify-between">
            <span>Neto kalorije</span>
            <span class="w-2 h-2 rounded-full bg-indigo-500"></span>
          </div>
          <div class="text-xl font-black text-white mt-1 font-mono" id="todayNet">-</div>
          <div class="text-[10px] text-slate-400 mt-0.5" id="todayNetSubtitle">Nakon potrošnje</div>
        </div>
      </div>

      <!-- Today Meals List -->
      <div class="space-y-2 pt-1">
        <div class="flex items-center justify-between text-xs">
          <span class="font-bold text-slate-200 uppercase tracking-wider text-[11px] flex items-center gap-1.5">
            <span>🍽️</span> Pojedeno na ovaj datum
          </span>
          <span class="text-[11px] text-[var(--text-muted)]">Popis iz taba 'Podaci'</span>
        </div>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2" id="todayMealsGrid">
          <!-- Popunjeno kroz JS -->
        </div>
      </div>
    </section>

    <!-- SECTION DIVIDER -->
    <div class="pt-3 flex items-center gap-3">
      <span class="text-xs font-bold uppercase tracking-wider text-[var(--text-muted)]">Povijest & Dugoročni Trendovi</span>
      <div class="flex-1 h-px bg-[var(--border)]"></div>
    </div>

    <!-- Filters & Range Bar -->
    <div class="flex flex-wrap items-center justify-between gap-4 bg-[var(--card-bg)] p-3.5 rounded-xl border border-[var(--border)]">
      <div class="flex items-center gap-2">
        <span class="text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider mr-1">Period:</span>
        <button onclick="setFilter('all')" id="btn-all" class="filter-btn text-xs px-3 py-1.5 rounded-lg font-medium bg-sky-500 text-white transition">Sve ({len(data['daily'])} dana)</button>
        <button onclick="setFilter(30)" id="btn-30" class="filter-btn text-xs px-3 py-1.5 rounded-lg font-medium text-[var(--text-muted)] hover:bg-slate-700 transition">Zadnjih 30 dana</button>
        <button onclick="setFilter(14)" id="btn-14" class="filter-btn text-xs px-3 py-1.5 rounded-lg font-medium text-[var(--text-muted)] hover:bg-slate-700 transition">Zadnjih 14 dana</button>
        <button onclick="setFilter(7)" id="btn-7" class="filter-btn text-xs px-3 py-1.5 rounded-lg font-medium text-[var(--text-muted)] hover:bg-slate-700 transition">Zadnjih 7 dana</button>
      </div>
      <div class="text-xs text-[var(--text-muted)]" id="rangeLabel">
        Prikazano: <span class="text-slate-200 font-semibold" id="displayedDaysCount">{len(data['daily'])}</span> dana
      </div>
    </div>

    <!-- Key Metrics Cards -->
    <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">
      <div class="bg-[var(--card-bg)] p-4 rounded-xl border border-[var(--border)] relative overflow-hidden">
        <div class="text-xs font-medium text-[var(--text-muted)]">Dnevni Prosjek</div>
        <div class="text-2xl font-black mt-1 text-purple-400" id="cardKcal">-</div>
        <div class="text-[11px] text-[var(--text-muted)] mt-1">Ukupne kalorije</div>
      </div>

      <div class="bg-[var(--card-bg)] p-4 rounded-xl border border-[var(--border)]">
        <div class="text-xs font-medium text-rose-400">Proteini (prosjek)</div>
        <div class="text-2xl font-black mt-1 text-rose-400" id="cardProteini">-</div>
        <div class="text-[11px] text-[var(--text-muted)] mt-1" id="cardProteiniPct">-</div>
      </div>

      <div class="bg-[var(--card-bg)] p-4 rounded-xl border border-[var(--border)]">
        <div class="text-xs font-medium text-sky-400">Ugljikohidrati</div>
        <div class="text-2xl font-black mt-1 text-sky-400" id="cardCarbs">-</div>
        <div class="text-[11px] text-[var(--text-muted)] mt-1" id="cardCarbsPct">-</div>
      </div>

      <div class="bg-[var(--card-bg)] p-4 rounded-xl border border-[var(--border)]">
        <div class="text-xs font-medium text-amber-400">Masti</div>
        <div class="text-2xl font-black mt-1 text-amber-400" id="cardFats">-</div>
        <div class="text-[11px] text-[var(--text-muted)] mt-1" id="cardFatsPct">-</div>
      </div>

      <div class="bg-[var(--card-bg)] p-4 rounded-xl border border-[var(--border)]">
        <div class="text-xs font-medium text-emerald-400">Aktivna Potrošnja</div>
        <div class="text-2xl font-black mt-1 text-emerald-400" id="cardActive">-</div>
        <div class="text-[11px] text-[var(--text-muted)] mt-1">Aktivne kalorije</div>
      </div>

      <div class="bg-[var(--card-bg)] p-4 rounded-xl border border-[var(--border)]">
        <div class="text-xs font-medium text-indigo-400">Neto Unos</div>
        <div class="text-2xl font-black mt-1 text-indigo-400" id="cardNet">-</div>
        <div class="text-[11px] text-[var(--text-muted)] mt-1">Kcal minus potrošnja</div>
      </div>
    </div>

    <!-- Charts Grid -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <!-- Main Daily Calories Chart -->
      <div class="lg:col-span-2 bg-[var(--card-bg)] p-5 rounded-xl border border-[var(--border)] space-y-4">
        <div class="flex items-center justify-between">
          <div>
            <h2 class="text-base font-bold">Dnevni Unos Kalorija</h2>
            <p class="text-xs text-[var(--text-muted)]">Trend unosa kalorija kroz odabrani period</p>
          </div>
          <div class="flex items-center gap-3 text-xs">
            <span class="flex items-center gap-1.5"><span class="w-3 h-3 rounded-full bg-purple-500"></span> Kalorije</span>
            <span class="flex items-center gap-1.5"><span class="w-3 h-0.5 bg-rose-400 border border-dashed border-rose-400"></span> Prosjek</span>
          </div>
        </div>
        <div class="w-full h-64 sm:h-72 relative" id="timelineChartWrap">
          <canvas id="timelineChart" class="w-full h-full cursor-crosshair touch-pan-y"></canvas>
          <div id="timelineTooltip" class="hidden pointer-events-none absolute z-30 bg-slate-900/95 backdrop-blur-md border border-purple-500/50 rounded-xl px-3 py-2 shadow-2xl shadow-black/70 text-xs whitespace-nowrap"></div>
        </div>
      </div>

      <!-- Macro Split & Distribution -->
      <div class="bg-[var(--card-bg)] p-5 rounded-xl border border-[var(--border)] flex flex-col justify-between">
        <div>
          <h2 class="text-base font-bold">Raspodjela Makronutrijenata</h2>
          <p class="text-xs text-[var(--text-muted)]">Udio u ukupnom kalorijskom unosu</p>
          <div class="w-full h-48 sm:h-52 relative mt-2 flex items-center justify-center">
            <canvas id="macroDonutChart" class="w-full h-full"></canvas>
          </div>
        </div>
        
        <div class="space-y-2 mt-4 pt-4 border-t border-[var(--border)] text-xs">
          <div class="flex items-center justify-between">
            <span class="flex items-center gap-2"><span class="w-2.5 h-2.5 rounded-full bg-rose-500"></span> Proteini (4 kcal/g)</span>
            <span class="font-bold font-mono" id="donutProteinVal">-</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="flex items-center gap-2"><span class="w-2.5 h-2.5 rounded-full bg-sky-500"></span> Ugljikohidrati (4 kcal/g)</span>
            <span class="font-bold font-mono" id="donutCarbVal">-</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="flex items-center gap-2"><span class="w-2.5 h-2.5 rounded-full bg-amber-500"></span> Masti (9 kcal/g)</span>
            <span class="font-bold font-mono" id="donutFatVal">-</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Weekly Trends & Top Foods Grid -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- Weekly Average Trend -->
      <div class="bg-[var(--card-bg)] p-5 rounded-xl border border-[var(--border)] space-y-4">
        <div>
          <h2 class="text-base font-bold">Tjedni Prosjeci (Iz taba 'Total')</h2>
          <p class="text-xs text-[var(--text-muted)]">Prosječan dnevni unos po tjednima</p>
        </div>
        <div class="w-full h-64 relative" id="weeklyChartWrap">
          <canvas id="weeklyChart" class="w-full h-full cursor-pointer touch-pan-y"></canvas>
          <div id="weeklyTooltip" class="hidden pointer-events-none absolute z-30 bg-slate-900/95 backdrop-blur-md border border-sky-500/50 rounded-xl px-3 py-2 shadow-2xl shadow-black/70 text-xs whitespace-nowrap"></div>
        </div>
      </div>

      <!-- Top Foods Consumed -->
      <div class="bg-[var(--card-bg)] p-5 rounded-xl border border-[var(--border)] space-y-4">
        <div class="flex items-center justify-between">
          <div>
            <h2 class="text-base font-bold">Top Namirnice po Učestalosti</h2>
            <p class="text-xs text-[var(--text-muted)]">Najčešće konzumirane stavke</p>
          </div>
          <span class="text-xs bg-slate-800 text-slate-300 px-2.5 py-1 rounded-full font-mono font-medium">Baza obroka</span>
        </div>
        
        <div class="overflow-y-auto max-h-64 custom-scrollbar pr-1">
          <table class="w-full text-xs">
            <thead class="text-[var(--text-muted)] border-b border-[var(--border)] sticky top-0 bg-[var(--card-bg)]">
              <tr>
                <th class="text-left py-2">Namirnica</th>
                <th class="text-center py-2">Broj unosa</th>
                <th class="text-right py-2">Ukupno Kcal</th>
                <th class="text-right py-2">Ukupno Proteina</th>
              </tr>
            </thead>
            <tbody id="topFoodsTable" class="divide-y divide-slate-800">
              <!-- Populated by JS -->
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Daily Log Explorer (Click to inspect meals) -->
    <div class="bg-[var(--card-bg)] p-5 rounded-xl border border-[var(--border)] space-y-4">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 class="text-base font-bold">Dnevnik Po Danima (Preglednik Obroka)</h2>
          <p class="text-xs text-[var(--text-muted)]">Klikni na bilo koji dan za pregled svih pojedinačnih obroka</p>
        </div>
        <div class="flex items-center gap-2">
          <input type="text" id="foodSearchInput" oninput="searchFood()" placeholder="Pretraži namirnicu (npr. Shake, Piletina)..." class="bg-slate-900 border border-[var(--border)] rounded-lg px-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-sky-500 w-64" />
        </div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <!-- Days List -->
        <div class="lg:col-span-2 overflow-x-auto max-h-96 custom-scrollbar border border-[var(--border)] rounded-lg">
          <table class="w-full text-xs text-left">
            <thead class="bg-slate-800/80 text-[var(--text-muted)] sticky top-0 backdrop-blur z-10 border-b border-[var(--border)]">
              <tr>
                <th class="p-2.5">Datum</th>
                <th class="p-2.5 text-right text-rose-400">Proteini</th>
                <th class="p-2.5 text-right text-sky-400">UH</th>
                <th class="p-2.5 text-right text-amber-400">Masti</th>
                <th class="p-2.5 text-right text-purple-400 font-bold">Kalorije</th>
                <th class="p-2.5 text-right text-emerald-400">Aktivne</th>
                <th class="p-2.5 text-right text-indigo-400">Neto</th>
              </tr>
            </thead>
            <tbody id="dailyTableBody" class="divide-y divide-slate-800">
              <!-- Populated by JS -->
            </tbody>
          </table>
        </div>

        <!-- Meals Drawer for Selected Day -->
        <div class="bg-slate-900/60 p-4 rounded-lg border border-[var(--border)] flex flex-col justify-between max-h-96">
          <div>
            <div class="flex items-center justify-between pb-3 border-b border-[var(--border)]">
              <div>
                <span class="text-[11px] uppercase tracking-wider text-[var(--text-muted)] font-semibold">Odabrani dan</span>
                <div class="text-base font-bold text-sky-400" id="selectedDateTitle">-</div>
              </div>
              <span class="text-xs px-2.5 py-1 rounded bg-purple-500/20 text-purple-300 font-mono font-bold" id="selectedDateKcal">-</span>
            </div>
            
            <div class="overflow-y-auto max-h-64 custom-scrollbar mt-3 space-y-2" id="selectedDayMealsList">
              <div class="text-xs text-[var(--text-muted)] text-center py-8">Klikni na dan s lijeve strane za prikaz obroka</div>
            </div>
          </div>
          
          <div class="pt-3 border-t border-[var(--border)] text-[11px] text-[var(--text-muted)] flex justify-between" id="selectedDayFooter">
            <span>Stavki unosa: <strong class="text-slate-200" id="selectedMealCount">0</strong></span>
            <span>Uneseno u: 'Podaci'</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Footer -->
    <footer class="pt-6 border-t border-[var(--border)] flex flex-col sm:flex-row items-center justify-between text-xs text-[var(--text-muted)] gap-2">
      <div>Izvještaj o Prehrani & Kalorijama &bull; Osobni Dashboard</div>
      <div>Optimizirano za hosting na GitHub Pages / Vercel / Netlify / lokalno</div>
    </footer>

  </div>

  <script>
    // Embedded initial data
    let reportData = {json_data};
    let currentFilter = 'all';
    let filteredDaily = [...reportData.daily];
    let selectedDate = null;
    let topSelectedDate = null;
    let calViewYear = null;
    let calViewMonth = null;
    const HR_MONTHS = [
      "Siječanj", "Veljača", "Ožujak", "Travanj", "Svibanj", "Lipanj",
      "Srpanj", "Kolovoz", "Rujan", "Listopad", "Studeni", "Prosinac"
    ];

    function parseHrDate(str) {{
      if (!str) return null;
      const parts = String(str).split(".").map(s => parseInt(s, 10)).filter(n => !isNaN(n));
      if (parts.length < 3) return null;
      return new Date(parts[2], parts[1] - 1, parts[0]);
    }}

    function getDateKey(dt) {{
      if (!dt) return "";
      return dt.getFullYear() + "-" + dt.getMonth() + "-" + dt.getDate();
    }}

    function formatHrDate(y, m, d) {{
      return d + "." + (m + 1) + "." + y + ".";
    }}

    function buildDailyMap() {{
      const map = {{}};
      reportData.daily.forEach((d, idx) => {{
        const dt = parseHrDate(d.date);
        if (dt) map[getDateKey(dt)] = {{ item: d, index: idx }};
      }});
      return map;
    }}

    function getDefaultTopDate() {{
      const now = new Date();
      const todayKey = getDateKey(now);
      const dailyMap = buildDailyMap();
      if (dailyMap[todayKey]) return dailyMap[todayKey].item.date;
      if (reportData.daily.length > 0) return reportData.daily[reportData.daily.length - 1].date;
      return formatHrDate(now.getFullYear(), now.getMonth(), now.getDate());
    }}

    function renderTodaySection(requestedDate) {{
      const now = new Date();
      const todayKey = getDateKey(now);
      const dailyMap = buildDailyMap();
      const defaultDate = getDefaultTopDate();

      let targetDate = requestedDate || topSelectedDate || defaultDate;
      if (!targetDate) return;
      topSelectedDate = targetDate;

      const targetDt = parseHrDate(targetDate);
      const targetKey = getDateKey(targetDt);
      const matched = dailyMap[targetKey];
      const dayObj = matched ? matched.item : {{
        date: targetDate,
        p: 0,
        c: 0,
        f: 0,
        kcal: 0,
        active: 0,
        net: 0
      }};

      if (targetDt) {{
        calViewYear = targetDt.getFullYear();
        calViewMonth = targetDt.getMonth();
      }}

      const lookupDate = matched ? matched.item.date : targetDate;
      const meals = reportData.meals_by_date[lookupDate] || [];

      const latestDate = reportData.daily.length > 0 ? reportData.daily[reportData.daily.length - 1].date : null;
      const isToday = targetKey === todayKey;
      const isDefault = lookupDate === defaultDate;

      const badgeEl = document.getElementById("todayBadge");
      if (badgeEl) {{
        if (isToday) {{
          badgeEl.innerText = "DANAŠNJI UNOS";
          badgeEl.className = "inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-bold bg-purple-500/20 text-purple-300 border border-purple-500/30 tracking-wide uppercase";
        }} else if (lookupDate === latestDate && !dailyMap[todayKey]) {{
          badgeEl.innerText = "ZADNJI UNOS";
          badgeEl.className = "inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-bold bg-purple-500/20 text-purple-300 border border-purple-500/30 tracking-wide uppercase";
        }} else {{
          badgeEl.innerText = "ODABRANI DAN";
          badgeEl.className = "inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-bold bg-sky-500/20 text-sky-300 border border-sky-500/30 tracking-wide uppercase";
        }}
      }}

      const backBtn = document.getElementById("backToTodayBtn");
      if (backBtn) {{
        if (isDefault) {{
          backBtn.classList.add("hidden");
        }} else {{
          backBtn.classList.remove("hidden");
          backBtn.innerText = dailyMap[todayKey] ? "Danas ↺" : "Zadnji ↺";
        }}
      }}

      const footerTodayBtn = document.getElementById("calTodayFooterBtn");
      if (footerTodayBtn) {{
        footerTodayBtn.innerText = dailyMap[todayKey] ? "Danas" : "Zadnji unos";
      }}

      // Enable / disable prev & next logged day buttons
      const prevBtn = document.getElementById("prevDayBtn");
      const nextBtn = document.getElementById("nextDayBtn");
      if (targetDt && reportData.daily.length > 0) {{
        const targetTime = targetDt.getTime();
        const hasPrev = reportData.daily.some(d => {{
          const dt = parseHrDate(d.date);
          return dt && dt.getTime() < targetTime;
        }});
        const hasNext = reportData.daily.some(d => {{
          const dt = parseHrDate(d.date);
          return dt && dt.getTime() > targetTime;
        }});
        if (prevBtn) prevBtn.disabled = !hasPrev;
        if (nextBtn) nextBtn.disabled = !hasNext;
      }}

      const dateEl = document.getElementById("todayDateText");
      if (dateEl) dateEl.innerText = lookupDate;
      
      const countEl = document.getElementById("todayMealsCountBadge");
      if (countEl) countEl.innerText = meals.length + " stavki";
      
      const kcalEl = document.getElementById("todayTotalKcal");
      if (kcalEl) kcalEl.innerText = dayObj.kcal.toLocaleString("hr-HR") + " kcal";
      
      const kcalP = dayObj.p * 4;
      const kcalC = dayObj.c * 4;
      const kcalF = dayObj.f * 9;
      const totalKcal = kcalP + kcalC + kcalF;
      
      const pEl = document.getElementById("todayProtein");
      if (pEl) pEl.innerText = dayObj.p + " g";
      const pPctEl = document.getElementById("todayProteinPct");
      if (pPctEl) pPctEl.innerText = (totalKcal > 0 ? Math.round((kcalP / totalKcal) * 100) : 0) + "% kalorija";
      
      const cEl = document.getElementById("todayCarbs");
      if (cEl) cEl.innerText = dayObj.c + " g";
      const cPctEl = document.getElementById("todayCarbsPct");
      if (cPctEl) cPctEl.innerText = (totalKcal > 0 ? Math.round((kcalC / totalKcal) * 100) : 0) + "% kalorija";
      
      const fEl = document.getElementById("todayFats");
      if (fEl) fEl.innerText = dayObj.f + " g";
      const fPctEl = document.getElementById("todayFatsPct");
      if (fPctEl) fPctEl.innerText = (totalKcal > 0 ? Math.round((kcalF / totalKcal) * 100) : 0) + "% kalorija";
      
      const netEl = document.getElementById("todayNet");
      const netSubEl = document.getElementById("todayNetSubtitle");
      if (dayObj.active > 0) {{
        if (netEl) netEl.innerText = dayObj.net.toLocaleString("hr-HR") + " kcal";
        if (netSubEl) netSubEl.innerText = "Aktivne: -" + dayObj.active + " kcal";
      }} else {{
        if (netEl) netEl.innerText = dayObj.kcal.toLocaleString("hr-HR") + " kcal";
        if (netSubEl) netSubEl.innerText = dayObj.kcal > 0 ? "Bez unosa potrošnje" : "Nema unosa za ovaj dan";
      }}
      
      const grid = document.getElementById("todayMealsGrid");
      if (grid) {{
        if (meals.length === 0) {{
          grid.innerHTML = '<div class="col-span-full text-xs text-[var(--text-muted)] py-3 text-center">Nema unesenih pojedinačnih stavki za ovaj datum.</div>';
        }} else {{
          grid.innerHTML = meals.map(m => `
            <div class="p-2.5 rounded-xl bg-slate-900/80 border border-slate-700/60 flex items-center justify-between gap-2 hover:border-slate-500 transition">
              <div>
                <div class="font-medium text-xs text-slate-100">${{m.name}}</div>
                <div class="text-[10px] text-slate-400">Količina: <span class="font-mono text-sky-400 font-semibold">${{m.qty}}</span></div>
              </div>
              <div class="text-right">
                <div class="font-bold font-mono text-xs text-purple-400">${{m.kcal}} kcal</div>
                <div class="text-[9px] text-slate-400 font-mono">P:${{m.p}} &bull; C:${{m.c}} &bull; F:${{m.f}}</div>
              </div>
            </div>
          `).join("");
        }}
      }}

      const dropdown = document.getElementById("miniCalendarDropdown");
      if (dropdown && !dropdown.classList.contains("hidden")) {{
        renderMiniCalendar();
      }}
    }}

    function stepTopDay(dir) {{
      const curDt = parseHrDate(topSelectedDate);
      if (!curDt || reportData.daily.length === 0) return;
      const curTime = curDt.getTime();
      const sorted = reportData.daily
        .map(d => ({{ date: d.date, time: (parseHrDate(d.date) || new Date(0)).getTime() }}))
        .sort((a, b) => a.time - b.time);

      if (dir < 0) {{
        let prev = null;
        for (let i = 0; i < sorted.length; i++) {{
          if (sorted[i].time < curTime) prev = sorted[i].date;
        }}
        if (prev) renderTodaySection(prev);
      }} else {{
        for (let i = 0; i < sorted.length; i++) {{
          if (sorted[i].time > curTime) {{
            renderTodaySection(sorted[i].date);
            return;
          }}
        }}
      }}
    }}

    function renderMiniCalendar() {{
      const labelEl = document.getElementById("calMonthLabel");
      const gridEl = document.getElementById("calDaysGrid");
      if (!labelEl || !gridEl) return;

      if (calViewYear === null || calViewMonth === null) {{
        const refDt = parseHrDate(topSelectedDate) || new Date();
        calViewYear = refDt.getFullYear();
        calViewMonth = refDt.getMonth();
      }}

      labelEl.innerText = HR_MONTHS[calViewMonth] + " " + calViewYear;

      const firstWeekday = (new Date(calViewYear, calViewMonth, 1).getDay() + 6) % 7;
      const daysInMonth = new Date(calViewYear, calViewMonth + 1, 0).getDate();
      const dailyMap = buildDailyMap();
      const todayKey = getDateKey(new Date());
      const selectedKey = getDateKey(parseHrDate(topSelectedDate));

      let html = "";
      for (let e = 0; e < firstWeekday; e++) {{
        html += '<div></div>';
      }}

      for (let day = 1; day <= daysInMonth; day++) {{
        const dt = new Date(calViewYear, calViewMonth, day);
        const key = getDateKey(dt);
        const entry = dailyMap[key];
        const hasData = Boolean(entry);
        const isSelected = key === selectedKey;
        const isToday = key === todayKey;
        const dateStr = entry ? entry.item.date : formatHrDate(calViewYear, calViewMonth, day);
        const titleAttr = hasData ? (Math.round(entry.item.kcal) + " kcal") : "Nema unosa";

        let cls = "relative h-8 w-full rounded-lg text-xs flex flex-col items-center justify-center transition cursor-pointer ";
        if (isSelected) {{
          cls += "bg-purple-600 text-white font-bold shadow-sm shadow-purple-500/40";
        }} else if (hasData) {{
          cls += "text-slate-100 hover:bg-slate-800 font-semibold";
        }} else {{
          cls += "text-slate-600 hover:bg-slate-800/50 hover:text-slate-400";
        }}
        if (isToday && !isSelected) {{
          cls += " ring-1 ring-sky-400/70";
        }}

        const dotHtml = hasData
          ? ('<span class="w-1 h-1 rounded-full mt-0.5 ' + (isSelected ? 'bg-white' : 'bg-purple-400') + '"></span>')
          : '<span class="w-1 h-1 mt-0.5"></span>';

        html += '<button type="button" title="' + titleAttr + '" data-date="' + dateStr + '" onclick="selectTopDate(this.dataset.date, event)" class="' + cls + '"><span>' + day + '</span>' + dotHtml + '</button>';
      }}

      gridEl.innerHTML = html;
    }}

    function toggleMiniCalendar(event) {{
      if (event) event.stopPropagation();
      const dropdown = document.getElementById("miniCalendarDropdown");
      const chevron = document.getElementById("calendarChevron");
      if (!dropdown) return;

      const isHidden = dropdown.classList.contains("hidden");
      if (isHidden) {{
        const curDt = parseHrDate(topSelectedDate) || new Date();
        calViewYear = curDt.getFullYear();
        calViewMonth = curDt.getMonth();
        renderMiniCalendar();
        dropdown.style.left = "0px";
        dropdown.classList.remove("hidden");
        if (chevron) chevron.classList.add("rotate-180");

        // Keep popover within viewport horizontally on narrow mobile screens
        const rect = dropdown.getBoundingClientRect();
        if (rect.right > window.innerWidth - 12) {{
          const shift = rect.right - (window.innerWidth - 12);
          dropdown.style.left = Math.max(-rect.left + 12, -shift) + "px";
        }}
      }} else {{
        closeMiniCalendar();
      }}
    }}

    function closeMiniCalendar() {{
      const dropdown = document.getElementById("miniCalendarDropdown");
      const chevron = document.getElementById("calendarChevron");
      if (dropdown) dropdown.classList.add("hidden");
      if (chevron) chevron.classList.remove("rotate-180");
    }}

    function changeCalMonth(delta, event) {{
      if (event) event.stopPropagation();
      calViewMonth += delta;
      if (calViewMonth < 0) {{
        calViewMonth = 11;
        calViewYear -= 1;
      }} else if (calViewMonth > 11) {{
        calViewMonth = 0;
        calViewYear += 1;
      }}
      renderMiniCalendar();
    }}

    function selectTopDate(dateStr, event) {{
      if (event) event.stopPropagation();
      renderTodaySection(dateStr);
      closeMiniCalendar();
    }}

    function jumpToLatestDay(event) {{
      if (event) event.stopPropagation();
      renderTodaySection(getDefaultTopDate());
      closeMiniCalendar();
    }}

    document.addEventListener("click", (e) => {{
      const container = document.getElementById("topCalendarContainer");
      if (container && !container.contains(e.target)) {{
        closeMiniCalendar();
      }}
    }});

    document.addEventListener("keydown", (e) => {{
      if (e.key === "Escape") closeMiniCalendar();
    }});

    function init() {{
      renderTodaySection();
      bindChartInteractions();
      applyFilter('all');
      renderWeeklyChart();
      renderTopFoods();
      if (filteredDaily.length > 0) {{
        selectDay(filteredDaily[filteredDaily.length - 1].date);
      }}
    }}

    function setFilter(val) {{
      document.querySelectorAll('.filter-btn').forEach(b => {{
        b.classList.remove('bg-sky-500', 'text-white');
        b.classList.add('text-[var(--text-muted)]');
      }});
      const activeBtn = document.getElementById('btn-' + val);
      if (activeBtn) {{
        activeBtn.classList.remove('text-[var(--text-muted)]');
        activeBtn.classList.add('bg-sky-500', 'text-white');
      }}
      applyFilter(val);
    }}

    function applyFilter(filter) {{
      currentFilter = filter;
      timelineHoverIdx = -1;
      hideTimelineTooltip();
      if (filter === 'all') {{
        filteredDaily = [...reportData.daily];
      }} else {{
        const count = parseInt(filter);
        filteredDaily = reportData.daily.slice(-count);
      }}

      document.getElementById('displayedDaysCount').innerText = filteredDaily.length;
      updateMetrics();
      renderTimelineChart();
      renderMacroDonut();
      renderDailyTable();
    }}

    function updateMetrics() {{
      if (filteredDaily.length === 0) return;
      const count = filteredDaily.length;
      let totalKcal = 0, totalP = 0, totalC = 0, totalF = 0, totalActive = 0, totalNet = 0;
      let activeDaysCount = 0;

      filteredDaily.forEach(d => {{
        totalKcal += d.kcal;
        totalP += d.p;
        totalC += d.c;
        totalF += d.f;
        if (d.active > 0) {{
          totalActive += d.active;
          activeDaysCount++;
        }}
        if (d.net > 0) totalNet += d.net;
      }});

      const avgKcal = Math.round(totalKcal / count);
      const avgP = Math.round(totalP / count);
      const avgC = Math.round(totalC / count);
      const avgF = Math.round(totalF / count);
      const avgActive = activeDaysCount > 0 ? Math.round(totalActive / activeDaysCount) : 0;
      const avgNet = Math.round(totalNet / count);

      // Pct of calories: P*4, C*4, F*9
      const kcalP = avgP * 4;
      const kcalC = avgC * 4;
      const kcalF = avgF * 9;
      const totalMacroKcal = kcalP + kcalC + kcalF || 1;

      document.getElementById('cardKcal').innerText = avgKcal.toLocaleString('hr-HR') + ' kcal';
      document.getElementById('cardProteini').innerText = avgP + ' g';
      document.getElementById('cardProteiniPct').innerText = Math.round((kcalP / totalMacroKcal) * 100) + '% kalorija';
      
      document.getElementById('cardCarbs').innerText = avgC + ' g';
      document.getElementById('cardCarbsPct').innerText = Math.round((kcalC / totalMacroKcal) * 100) + '% kalorija';

      document.getElementById('cardFats').innerText = avgF + ' g';
      document.getElementById('cardFatsPct').innerText = Math.round((kcalF / totalMacroKcal) * 100) + '% kalorija';

      document.getElementById('cardActive').innerText = avgActive > 0 ? avgActive.toLocaleString('hr-HR') + ' kcal' : 'N/A';
      document.getElementById('cardNet').innerText = avgNet.toLocaleString('hr-HR') + ' kcal';

      document.getElementById('donutProteinVal').innerText = avgP + 'g (' + Math.round((kcalP / totalMacroKcal) * 100) + '%)';
      document.getElementById('donutCarbVal').innerText = avgC + 'g (' + Math.round((kcalC / totalMacroKcal) * 100) + '%)';
      document.getElementById('donutFatVal').innerText = avgF + 'g (' + Math.round((kcalF / totalMacroKcal) * 100) + '%)';
    }}

    let timelineMeta = null;
    let timelineHoverIdx = -1;
    let weeklyBars = [];
    let weeklyHoverIdx = -1;
    let chartsBound = false;

    function hideTimelineTooltip() {{
      const tip = document.getElementById('timelineTooltip');
      if (tip) tip.classList.add('hidden');
    }}

    function hideWeeklyTooltip() {{
      const tip = document.getElementById('weeklyTooltip');
      if (tip) tip.classList.add('hidden');
    }}

    function showTimelineTooltip(idx) {{
      const tip = document.getElementById('timelineTooltip');
      if (!tip || !timelineMeta || idx < 0 || idx >= timelineMeta.points.length) {{
        hideTimelineTooltip();
        return;
      }}
      const pt = timelineMeta.points[idx];
      const d = pt.d;
      const diff = Math.round(d.kcal - timelineMeta.avg);
      const diffSign = diff >= 0 ? '+' : '';
      const diffColor = diff >= 0 ? 'text-rose-400' : 'text-emerald-400';

      let extraHtml = '';
      if (d.active > 0) {{
        extraHtml = '<div class="text-[10px] text-slate-400 mt-1 pt-1 border-t border-slate-800 font-mono">Aktivne: <span class="text-emerald-400">-' + Math.round(d.active) + '</span> &bull; Neto: <span class="text-indigo-300">' + Math.round(d.net).toLocaleString('hr-HR') + '</span></div>';
      }}

      tip.innerHTML =
        '<div class="flex items-center justify-between gap-3 mb-0.5">' +
          '<span class="font-bold text-slate-100">' + d.date + '</span>' +
          '<span class="text-[10px] font-mono ' + diffColor + '">' + diffSign + diff + ' vs prosj.</span>' +
        '</div>' +
        '<div class="text-sm font-black font-mono text-purple-400">' + Math.round(d.kcal).toLocaleString('hr-HR') + ' kcal</div>' +
        '<div class="text-[10px] text-slate-300 font-mono mt-0.5">' +
          '<span class="text-rose-400">P:' + d.p + 'g</span> &bull; ' +
          '<span class="text-sky-400">UH:' + d.c + 'g</span> &bull; ' +
          '<span class="text-amber-400">M:' + d.f + 'g</span>' +
        '</div>' +
        extraHtml;

      tip.classList.remove('hidden');
      const tipW = tip.offsetWidth;
      const tipH = tip.offsetHeight;

      let left = pt.x - tipW / 2;
      if (left < 4) left = 4;
      if (left + tipW > timelineMeta.w - 4) left = timelineMeta.w - tipW - 4;

      let top = pt.y - tipH - 14;
      if (top < 4) top = pt.y + 14;
      if (top + tipH > timelineMeta.h - 4) top = Math.max(4, timelineMeta.h - tipH - 4);

      tip.style.left = left + 'px';
      tip.style.top = top + 'px';
    }}

    function showWeeklyTooltip(idx) {{
      const tip = document.getElementById('weeklyTooltip');
      if (!tip || idx < 0 || idx >= weeklyBars.length) {{
        hideWeeklyTooltip();
        return;
      }}
      const b = weeklyBars[idx];
      const wk = b.wk;
      tip.innerHTML =
        '<div class="font-bold text-slate-100 mb-0.5">Tjedan: ' + wk.week + '</div>' +
        '<div class="text-sm font-black font-mono text-sky-400">' + Math.round(wk.kcal).toLocaleString('hr-HR') + ' kcal/dan</div>' +
        '<div class="text-[10px] text-slate-300 font-mono mt-0.5">' +
          '<span class="text-rose-400">P:' + Math.round(wk.p) + 'g</span> &bull; ' +
          '<span class="text-sky-400">UH:' + Math.round(wk.c) + 'g</span> &bull; ' +
          '<span class="text-amber-400">M:' + Math.round(wk.f) + 'g</span>' +
        '</div>';

      tip.classList.remove('hidden');
      const tipW = tip.offsetWidth;
      const tipH = tip.offsetHeight;
      let left = b.cx - tipW / 2;
      if (left < 4) left = 4;
      if (left + tipW > b.chartCanvasW - 4) left = b.chartCanvasW - tipW - 4;

      let top = b.y - tipH - 12;
      if (top < 4) top = b.y + 12;
      if (top + tipH > b.chartCanvasH - 4) top = Math.max(4, b.chartCanvasH - tipH - 4);

      tip.style.left = left + 'px';
      tip.style.top = top + 'px';
    }}

    function handleTimelinePointer(clientX) {{
      const canvas = document.getElementById('timelineChart');
      if (!canvas || !timelineMeta || timelineMeta.points.length === 0) return;
      const rect = canvas.getBoundingClientRect();
      const relX = clientX - rect.left;

      let closestIdx = -1;
      let minDist = Infinity;
      for (let i = 0; i < timelineMeta.points.length; i++) {{
        const dist = Math.abs(timelineMeta.points[i].x - relX);
        if (dist < minDist) {{
          minDist = dist;
          closestIdx = i;
        }}
      }}

      if (closestIdx !== -1) {{
        const changed = timelineHoverIdx !== closestIdx;
        timelineHoverIdx = closestIdx;
        if (changed) renderTimelineChart();
        showTimelineTooltip(closestIdx);
      }}
    }}

    function handleWeeklyPointer(clientX) {{
      const canvas = document.getElementById('weeklyChart');
      if (!canvas || weeklyBars.length === 0) return;
      const rect = canvas.getBoundingClientRect();
      const relX = clientX - rect.left;

      let closestIdx = -1;
      let minDist = Infinity;
      for (let i = 0; i < weeklyBars.length; i++) {{
        const dist = Math.abs(weeklyBars[i].cx - relX);
        if (dist < minDist) {{
          minDist = dist;
          closestIdx = i;
        }}
      }}

      if (closestIdx !== -1) {{
        const changed = weeklyHoverIdx !== closestIdx;
        weeklyHoverIdx = closestIdx;
        if (changed) renderWeeklyChart();
        showWeeklyTooltip(closestIdx);
      }}
    }}

    function bindChartInteractions() {{
      if (chartsBound) return;
      chartsBound = true;

      const tCanvas = document.getElementById('timelineChart');
      if (tCanvas) {{
        tCanvas.addEventListener('mousemove', (e) => {{
          handleTimelinePointer(e.clientX);
        }});
        tCanvas.addEventListener('mouseleave', () => {{
          if (timelineHoverIdx !== -1) {{
            timelineHoverIdx = -1;
            renderTimelineChart();
          }}
          hideTimelineTooltip();
        }});
        tCanvas.addEventListener('touchstart', (e) => {{
          if (e.touches && e.touches.length > 0) {{
            handleTimelinePointer(e.touches[0].clientX);
          }}
        }}, {{ passive: true }});
        tCanvas.addEventListener('touchmove', (e) => {{
          if (e.touches && e.touches.length > 0) {{
            handleTimelinePointer(e.touches[0].clientX);
          }}
        }}, {{ passive: true }});
      }}

      const wCanvas = document.getElementById('weeklyChart');
      if (wCanvas) {{
        wCanvas.addEventListener('mousemove', (e) => {{
          handleWeeklyPointer(e.clientX);
        }});
        wCanvas.addEventListener('mouseleave', () => {{
          if (weeklyHoverIdx !== -1) {{
            weeklyHoverIdx = -1;
            renderWeeklyChart();
          }}
          hideWeeklyTooltip();
        }});
        wCanvas.addEventListener('touchstart', (e) => {{
          if (e.touches && e.touches.length > 0) {{
            handleWeeklyPointer(e.touches[0].clientX);
          }}
        }}, {{ passive: true }});
        wCanvas.addEventListener('touchmove', (e) => {{
          if (e.touches && e.touches.length > 0) {{
            handleWeeklyPointer(e.touches[0].clientX);
          }}
        }}, {{ passive: true }});
      }}

      // Dismiss mobile tap tooltips when tapping outside the charts
      document.addEventListener('touchstart', (e) => {{
        const tWrap = document.getElementById('timelineChartWrap');
        if (tWrap && !tWrap.contains(e.target) && timelineHoverIdx !== -1) {{
          timelineHoverIdx = -1;
          hideTimelineTooltip();
          renderTimelineChart();
        }}
        const wWrap = document.getElementById('weeklyChartWrap');
        if (wWrap && !wWrap.contains(e.target) && weeklyHoverIdx !== -1) {{
          weeklyHoverIdx = -1;
          hideWeeklyTooltip();
          renderWeeklyChart();
        }}
      }}, {{ passive: true }});
    }}

    // Canvas Timeline Chart
    function renderTimelineChart() {{
      const canvas = document.getElementById('timelineChart');
      if (!canvas) return;
      const ctx = canvas.getContext('2d');
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      ctx.scale(dpr, dpr);

      const w = rect.width;
      const h = rect.height;
      ctx.clearRect(0, 0, w, h);

      if (filteredDaily.length === 0) {{
        timelineMeta = null;
        return;
      }}

      const padL = 45, padR = 15, padT = 20, padB = 30;
      const chartW = w - padL - padR;
      const chartH = h - padT - padB;

      const maxKcal = Math.max(...filteredDaily.map(d => d.kcal), 4000);
      const minKcal = Math.min(...filteredDaily.map(d => d.kcal), 1500) * 0.85;

      const getY = (val) => padT + chartH - ((val - minKcal) / (maxKcal - minKcal)) * chartH;
      const getX = (i) => padL + (i / Math.max(1, filteredDaily.length - 1)) * chartW;

      // Draw grid lines
      ctx.strokeStyle = '#334155';
      ctx.lineWidth = 1;
      ctx.fillStyle = '#64748b';
      ctx.font = '10px monospace';
      ctx.textAlign = 'right';

      const steps = 4;
      for (let s = 0; s <= steps; s++) {{
        const v = minKcal + (s / steps) * (maxKcal - minKcal);
        const y = getY(v);
        ctx.beginPath();
        ctx.setLineDash([3, 3]);
        ctx.moveTo(padL, y);
        ctx.lineTo(w - padR, y);
        ctx.stroke();
        ctx.fillText(Math.round(v), padL - 6, y + 3);
      }}
      ctx.setLineDash([]);

      // Draw Average Line
      const avg = filteredDaily.reduce((a, b) => a + b.kcal, 0) / filteredDaily.length;
      const avgY = getY(avg);
      ctx.strokeStyle = '#fb7185';
      ctx.lineWidth = 1.5;
      ctx.setLineDash([5, 5]);
      ctx.beginPath();
      ctx.moveTo(padL, avgY);
      ctx.lineTo(w - padR, avgY);
      ctx.stroke();
      ctx.setLineDash([]);

      const points = filteredDaily.map((d, i) => ({{
        x: getX(i),
        y: getY(d.kcal),
        d: d
      }}));
      timelineMeta = {{ points, w, h, padL, padR, padT, padB, avg }};

      // Fill Area Under Line
      ctx.beginPath();
      points.forEach((pt, i) => {{
        if (i === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      }});
      ctx.lineTo(points[points.length - 1].x, getY(minKcal));
      ctx.lineTo(points[0].x, getY(minKcal));
      ctx.closePath();
      const grad = ctx.createLinearGradient(0, padT, 0, h - padB);
      grad.addColorStop(0, 'rgba(168, 85, 247, 0.35)');
      grad.addColorStop(1, 'rgba(168, 85, 247, 0.0)');
      ctx.fillStyle = grad;
      ctx.fill();

      // Draw Line
      ctx.beginPath();
      ctx.strokeStyle = '#a855f7';
      ctx.lineWidth = 2.5;
      points.forEach((pt, i) => {{
        if (i === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      }});
      ctx.stroke();

      // Draw Points if <= 35 days
      if (points.length <= 35) {{
        points.forEach((pt) => {{
          ctx.fillStyle = '#a855f7';
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, 3.5, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillStyle = '#f8fafc';
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, 1.5, 0, Math.PI * 2);
          ctx.fill();
        }});
      }}

      // Draw active hover crosshair + glowing point
      if (timelineHoverIdx >= 0 && timelineHoverIdx < points.length) {{
        const activePt = points[timelineHoverIdx];
        ctx.save();
        ctx.strokeStyle = 'rgba(192, 132, 252, 0.6)';
        ctx.lineWidth = 1.25;
        ctx.setLineDash([4, 4]);
        ctx.beginPath();
        ctx.moveTo(activePt.x, padT);
        ctx.lineTo(activePt.x, h - padB);
        ctx.stroke();
        ctx.setLineDash([]);

        ctx.fillStyle = 'rgba(168, 85, 247, 0.28)';
        ctx.beginPath();
        ctx.arc(activePt.x, activePt.y, 10, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = '#a855f7';
        ctx.beginPath();
        ctx.arc(activePt.x, activePt.y, 5.5, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = '#ffffff';
        ctx.beginPath();
        ctx.arc(activePt.x, activePt.y, 2.5, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }}

      // X-axis labels
      ctx.textAlign = 'center';
      ctx.fillStyle = '#64748b';
      const labelInterval = Math.ceil(filteredDaily.length / 8);
      filteredDaily.forEach((d, i) => {{
        if (i % labelInterval === 0 || i === filteredDaily.length - 1) {{
          const parts = d.date.split('.');
          const shortDate = parts[0] + '.' + parts[1];
          ctx.fillText(shortDate, getX(i), h - 10);
        }}
      }});
    }}

    // Macro Donut
    function renderMacroDonut() {{
      const canvas = document.getElementById('macroDonutChart');
      if (!canvas) return;
      const ctx = canvas.getContext('2d');
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      ctx.scale(dpr, dpr);

      const w = rect.width;
      const h = rect.height;
      ctx.clearRect(0, 0, w, h);

      if (filteredDaily.length === 0) return;
      const count = filteredDaily.length;
      let totalP = 0, totalC = 0, totalF = 0;
      filteredDaily.forEach(d => {{
        totalP += d.p;
        totalC += d.c;
        totalF += d.f;
      }});

      const kcalP = (totalP / count) * 4;
      const kcalC = (totalC / count) * 4;
      const kcalF = (totalF / count) * 9;
      const total = kcalP + kcalC + kcalF || 1;

      const slices = [
        {{ label: 'Proteini', val: kcalP, color: '#f43f5e' }},
        {{ label: 'UH', val: kcalC, color: '#38bdf8' }},
        {{ label: 'Masti', val: kcalF, color: '#fbbf24' }}
      ];

      const cx = w / 2;
      const cy = h / 2;
      const r = Math.min(w, h) * 0.42;
      const innerR = r * 0.65;

      let startAngle = -Math.PI / 2;
      slices.forEach(s => {{
        const angle = (s.val / total) * Math.PI * 2;
        ctx.beginPath();
        ctx.arc(cx, cy, r, startAngle, startAngle + angle);
        ctx.arc(cx, cy, innerR, startAngle + angle, startAngle, true);
        ctx.closePath();
        ctx.fillStyle = s.color;
        ctx.fill();
        startAngle += angle;
      }});

      // Center text
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = '#f8fafc';
      ctx.font = 'bold 16px monospace';
      ctx.fillText(Math.round(total) + ' kcal', cx, cy - 6);
      ctx.font = '10px sans-serif';
      ctx.fillStyle = '#94a3b8';
      ctx.fillText('makro zbroj', cx, cy + 12);
    }}

    // Weekly Chart
    function renderWeeklyChart() {{
      const canvas = document.getElementById('weeklyChart');
      if (!canvas) return;
      const ctx = canvas.getContext('2d');
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      ctx.scale(dpr, dpr);

      const w = rect.width;
      const h = rect.height;
      ctx.clearRect(0, 0, w, h);

      const weeks = reportData.weekly;
      if (!weeks || weeks.length === 0) {{
        weeklyBars = [];
        return;
      }}

      const padL = 40, padR = 10, padT = 20, padB = 30;
      const chartW = w - padL - padR;
      const chartH = h - padT - padB;

      const maxKcal = Math.max(...weeks.map(w => w.kcal), 4000);
      const barW = Math.max(12, (chartW / weeks.length) * 0.55);

      weeklyBars = [];
      weeks.forEach((wk, i) => {{
        const x = padL + (i + 0.5) * (chartW / weeks.length) - barW / 2;
        const barH = (wk.kcal / maxKcal) * chartH;
        const y = padT + chartH - barH;
        const isHovered = i === weeklyHoverIdx;

        weeklyBars.push({{ x, y, barW, barH, cx: x + barW / 2, wk, chartCanvasW: w, chartCanvasH: h }});

        // Bar
        const grad = ctx.createLinearGradient(0, y, 0, y + barH);
        if (isHovered) {{
          grad.addColorStop(0, '#7dd3fc');
          grad.addColorStop(1, '#38bdf8');
        }} else {{
          grad.addColorStop(0, '#38bdf8');
          grad.addColorStop(1, '#0284c7');
        }}
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.roundRect ? ctx.roundRect(x, y, barW, barH, [4, 4, 0, 0]) : ctx.rect(x, y, barW, barH);
        ctx.fill();

        if (isHovered) {{
          ctx.strokeStyle = '#e0f2fe';
          ctx.lineWidth = 1.5;
          ctx.stroke();
        }}

        // Value text
        ctx.fillStyle = isHovered ? '#ffffff' : '#f8fafc';
        ctx.font = isHovered ? 'bold 10px monospace' : '9px monospace';
        ctx.textAlign = 'center';
        ctx.fillText(Math.round(wk.kcal), x + barW / 2, y - 5);

        // Date label
        ctx.fillStyle = isHovered ? '#e2e8f0' : '#64748b';
        const parts = wk.week.split('.');
        ctx.fillText(parts[0] + '.' + parts[1], x + barW / 2, h - 10);
      }});
    }}

    // Top Foods
    function renderTopFoods() {{
      const tbody = document.getElementById('topFoodsTable');
      if (!tbody) return;
      tbody.innerHTML = '';
      reportData.top_foods.slice(0, 10).forEach((item, idx) => {{
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-slate-800/50 transition cursor-pointer';
        tr.onclick = () => {{
          document.getElementById('foodSearchInput').value = item.name;
          searchFood();
        }};
        tr.innerHTML = `
          <td class="py-2 flex items-center gap-2">
            <span class="w-4 h-4 rounded bg-slate-800 text-[10px] text-slate-400 flex items-center justify-center font-mono">${{idx + 1}}</span>
            <span class="font-medium text-slate-200">${{item.name}}</span>
          </td>
          <td class="py-2 text-center font-mono font-semibold text-sky-400">${{item.count}}x</td>
          <td class="py-2 text-right font-mono text-purple-300">${{Math.round(item.total_kcal).toLocaleString('hr-HR')}}</td>
          <td class="py-2 text-right font-mono text-rose-400">${{Math.round(item.total_p).toLocaleString('hr-HR')}} g</td>
        `;
        tbody.appendChild(tr);
      }});
    }}

    // Daily Table
    function renderDailyTable() {{
      const tbody = document.getElementById('dailyTableBody');
      if (!tbody) return;
      tbody.innerHTML = '';
      
      const reversed = [...filteredDaily].reverse();
      reversed.forEach(d => {{
        const tr = document.createElement('tr');
        tr.id = 'row-' + d.date;
        tr.className = 'hover:bg-slate-800/60 transition cursor-pointer ' + (selectedDate === d.date ? 'bg-slate-800/90 font-semibold' : '');
        tr.onclick = () => selectDay(d.date);
        tr.innerHTML = `
          <td class="p-2.5 font-medium flex items-center gap-2">
            <span class="w-1.5 h-1.5 rounded-full ${{selectedDate === d.date ? 'bg-sky-400' : 'bg-transparent'}}"></span>
            ${{d.date}}
          </td>
          <td class="p-2.5 text-right font-mono text-rose-400">${{d.p}}</td>
          <td class="p-2.5 text-right font-mono text-sky-400">${{d.c}}</td>
          <td class="p-2.5 text-right font-mono text-amber-400">${{d.f}}</td>
          <td class="p-2.5 text-right font-mono text-purple-400 font-bold">${{d.kcal.toLocaleString('hr-HR')}}</td>
          <td class="p-2.5 text-right font-mono text-emerald-400">${{d.active > 0 ? d.active : '-'}}</td>
          <td class="p-2.5 text-right font-mono text-indigo-400">${{d.net > 0 ? d.net : '-'}}</td>
        `;
        tbody.appendChild(tr);
      }});
    }}

    function selectDay(date) {{
      selectedDate = date;
      document.querySelectorAll('#dailyTableBody tr').forEach(r => r.classList.remove('bg-slate-800/90', 'font-semibold'));
      const activeRow = document.getElementById('row-' + date);
      if (activeRow) activeRow.classList.add('bg-slate-800/90', 'font-semibold');

      const dayObj = reportData.daily.find(d => d.date === date);
      document.getElementById('selectedDateTitle').innerText = date;
      document.getElementById('selectedDateKcal').innerText = dayObj ? dayObj.kcal.toLocaleString('hr-HR') + ' kcal' : '-';

      const meals = reportData.meals_by_date[date] || [];
      const listEl = document.getElementById('selectedDayMealsList');
      document.getElementById('selectedMealCount').innerText = meals.length;

      if (meals.length === 0) {{
        listEl.innerHTML = '<div class="text-xs text-[var(--text-muted)] text-center py-6">Nema evidentiranih pojedinačnih obroka za ovaj datum.</div>';
        return;
      }}

      listEl.innerHTML = '';
      meals.forEach(m => {{
        const itemDiv = document.createElement('div');
        itemDiv.className = 'p-2.5 rounded-lg bg-slate-800/80 border border-slate-700/60 text-xs flex items-center justify-between gap-2';
        itemDiv.innerHTML = `
          <div>
            <div class="font-medium text-slate-100">${{m.name}}</div>
            <div class="text-[11px] text-slate-400">Količina: <span class="font-mono text-sky-400">${{m.qty}}</span></div>
          </div>
          <div class="text-right">
            <div class="font-bold font-mono text-purple-400">${{m.kcal}} kcal</div>
            <div class="text-[10px] text-slate-400 font-mono">P:${{m.p}} &bull; C:${{m.c}} &bull; F:${{m.f}}</div>
          </div>
        `;
        listEl.appendChild(itemDiv);
      }});
    }}

    function searchFood() {{
      const query = document.getElementById('foodSearchInput').value.toLowerCase().trim();
      if (!query) {{
        renderDailyTable();
        return;
      }}
      const tbody = document.getElementById('dailyTableBody');
      tbody.innerHTML = '';

      const matchingDates = new Set();
      for (const [date, meals] of Object.entries(reportData.meals_by_date)) {{
        if (meals.some(m => m.name.toLowerCase().includes(query))) {{
          matchingDates.add(date);
        }}
      }}

      filteredDaily.filter(d => matchingDates.has(d.date)).reverse().forEach(d => {{
        const tr = document.createElement('tr');
        tr.id = 'row-' + d.date;
        tr.className = 'hover:bg-slate-800/60 transition cursor-pointer ' + (selectedDate === d.date ? 'bg-slate-800/90 font-semibold' : '');
        tr.onclick = () => selectDay(d.date);
        tr.innerHTML = `
          <td class="p-2.5 font-medium flex items-center gap-2">
            <span class="w-1.5 h-1.5 rounded-full bg-sky-400"></span>
            ${{d.date}}
          </td>
          <td class="p-2.5 text-right font-mono text-rose-400">${{d.p}}</td>
          <td class="p-2.5 text-right font-mono text-sky-400">${{d.c}}</td>
          <td class="p-2.5 text-right font-mono text-amber-400">${{d.f}}</td>
          <td class="p-2.5 text-right font-mono text-purple-400 font-bold">${{d.kcal.toLocaleString('hr-HR')}}</td>
          <td class="p-2.5 text-right font-mono text-emerald-400">${{d.active > 0 ? d.active : '-'}}</td>
          <td class="p-2.5 text-right font-mono text-indigo-400">${{d.net > 0 ? d.net : '-'}}</td>
        `;
        tbody.appendChild(tr);
      }});
    }}

    function parseClientCSV(text) {{
      const clean = text.replaceAll(String.fromCharCode(13), "");
      const lines = clean.split(String.fromCharCode(10));
      const rows = [];
      for (let i = 0; i < lines.length; i++) {{
        const line = lines[i];
        if (!line.trim()) continue;
        const row = [];
        let inQuotes = false;
        let cur = "";
        for (let j = 0; j < line.length; j++) {{
          const c = line[j];
          if (c === String.fromCharCode(34)) {{
            inQuotes = !inQuotes;
          }} else if (c === "," && !inQuotes) {{
            row.push(cur.trim());
            cur = "";
          }} else {{
            cur += c;
          }}
        }}
        row.push(cur.trim());
        rows.push(row);
      }}
      return rows;
    }}

    function parseClientNum(v) {{
      if (!v) return 0;
      let s = String(v).trim().replaceAll(" ", "");
      if (s.includes("#")) return 0;
      if (s.includes(",") && s.includes(".")) s = s.replaceAll(".", "").replaceAll(",", ".");
      else if (s.includes(",")) s = s.replaceAll(",", ".");
      const n = parseFloat(s);
      return isNaN(n) ? 0 : Math.round(n * 100) / 100;
    }}

    async function refreshData(btn) {{
      const text = document.getElementById("refreshBtnText");
      if (text) text.innerText = "Dohvaćam...";
      
      try {{
        const ts = Date.now();
        const totalUrl = "https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/export?format=csv&gid={GID_TOTAL}&t=" + ts;
        const podaciUrl = "https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/export?format=csv&gid={GID_PODACI}&t=" + ts;
        
        const [resTotal, resPodaci] = await Promise.all([
          fetch(totalUrl),
          fetch(podaciUrl)
        ]);
        
        if (!resTotal.ok || !resPodaci.ok) throw new Error("Neuspješan dohvat tablice");
        
        const [totalText, podaciText] = await Promise.all([
          resTotal.text(),
          resPodaci.text()
        ]);
        
        const totalRows = parseClientCSV(totalText);
        const podaciRows = parseClientCSV(podaciText);
        
        const newDaily = [];
        const newWeekly = [];
        
        for (let i = 1; i < totalRows.length; i++) {{
          const r = totalRows[i];
          if (!r || r.length === 0 || !r[0].trim()) continue;
          const kcal = parseClientNum(r[4]);
          if (kcal > 0) {{
            newDaily.push({{
              date: r[0].trim(),
              p: parseClientNum(r[1]),
              c: parseClientNum(r[2]),
              f: parseClientNum(r[3]),
              kcal: kcal,
              active: parseClientNum(r[5]),
              net: parseClientNum(r[6])
            }});
          }}
          if (r.length > 13 && r[9] && r[9].trim() && r[13] && r[13].trim() !== "0") {{
            newWeekly.push({{
              week: r[9].trim(),
              p: parseClientNum(r[10]),
              c: parseClientNum(r[11]),
              f: parseClientNum(r[12]),
              kcal: parseClientNum(r[13]),
              active: parseClientNum(r[14]),
              net: parseClientNum(r[15])
            }});
          }}
        }}
        
        const newMealsByDate = {{}};
        const newFoodStats = {{}};
        
        for (let j = 1; j < podaciRows.length; j++) {{
          const r = podaciRows[j];
          if (!r || r.length === 0 || !r[0].trim()) continue;
          const date = r[0].trim();
          const name = r[1] ? r[1].trim() : "";
          const qty = r[2] ? r[2].trim() : "";
          const p = parseClientNum(r[3]);
          const c = parseClientNum(r[4]);
          const f = parseClientNum(r[5]);
          const kcal = parseClientNum(r[6]);
          
          if (!newMealsByDate[date]) newMealsByDate[date] = [];
          newMealsByDate[date].push({{ name, qty, p, c, f, kcal }});
          
          if (name) {{
            if (!newFoodStats[name]) newFoodStats[name] = {{ count: 0, total_kcal: 0, total_p: 0 }};
            newFoodStats[name].count++;
            newFoodStats[name].total_kcal += kcal;
            newFoodStats[name].total_p += p;
          }}
        }}
        
        const newTopFoods = Object.keys(newFoodStats).map(k => ({{
          name: k,
          count: newFoodStats[k].count,
          total_kcal: Math.round(newFoodStats[k].total_kcal * 10) / 10,
          total_p: Math.round(newFoodStats[k].total_p * 10) / 10
        }})).sort((a, b) => b.count - a.count);
        
        const now = new Date();
        const timeStr = now.toLocaleDateString("hr-HR") + " " + String(now.getHours()).padStart(2, "0") + ":" + String(now.getMinutes()).padStart(2, "0");
        
        reportData = {{
          generated_at: timeStr,
          daily: newDaily,
          weekly: newWeekly,
          meals_by_date: newMealsByDate,
          top_foods: newTopFoods
        }};
        
        document.getElementById("syncTime").innerText = timeStr;
        renderTodaySection(topSelectedDate);
        applyFilter(currentFilter);
        renderWeeklyChart();
        renderTopFoods();
        
        if (text) text.innerText = "Ažurirano!";
        setTimeout(() => {{ if (text) text.innerText = "Osvježi Podatke"; }}, 1500);
      }} catch (err) {{
        console.error("Greška pri live osvježavanju:", err);
        if (text) text.innerText = "Osvježavam...";
        setTimeout(() => {{ window.location.reload(); }}, 400);
      }}
    }}

    window.addEventListener('load', init);
    window.addEventListener('resize', () => {{
      renderTimelineChart();
      renderMacroDonut();
      renderWeeklyChart();
    }});
  </script>
</body>
</html>
"""
    return html

def main():
    output_path = sys.argv[1] if len(sys.argv) > 1 else "calorie_report.html"
    print(f"Fetching data from Google Sheet ({SPREADSHEET_ID})...")
    data = build_dataset()
    print(f"Parsed {len(data['daily'])} daily entries, {len(data['weekly'])} weekly summaries, and {len(data['top_foods'])} distinct foods.")
    
    html_content = generate_html(data)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"Successfully generated report at: {output_path}")

if __name__ == "__main__":
    main()
