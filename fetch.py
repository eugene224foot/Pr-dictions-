import urllib.request
import json
import datetime

maintenant = datetime.datetime.utcnow()
date_iso = maintenant.strftime("%Y-%m-%d")
matchs = []
source_utilisee = "Aucune"

# Source 1 : API-Football
try:
    url = f"https://api-sports.io{date_iso}"
    req = urllib.request.Request(url, headers={
        "x-apisports-key": "8b7a5fb1d97efcde2dc5e88a6c9adf14",
        "User-Agent": "Mozilla/5.0"
    })
    res = urllib.request.urlopen(req, timeout=15)
    data = json.loads(res.read().decode("utf-8"))
    for item in data.get("response", [])[:50]:
        h = item["teams"]["home"]["name"]
        a = item["teams"]["away"]["name"]
        ligue = f"{item['league']['country']} - {item['league']['name']}"
        statut = item["fixture"]["status"]["short"]
        heure = item["fixture"]["date"][11:16] + " UTC"
        score = heure if statut in ["NS", "TBD"] else f"{item['goals']['home'] or 0} - {item['goals']['away'] or 0} ({statut})"
        matchs.append({"ligue": ligue, "domicile": h, "exterieur": a, "score": score, "date": item["fixture"]["date"]})
    if matchs:
        source_utilisee = "API-Football"
except Exception:
    pass

# Source 2 : ESPN (avec User-Agent navigateur)
if not matchs:
    ligues = [
        ("eng.1", "Premier League"), ("fra.1", "Ligue 1"), ("esp.1", "LaLiga"),
        ("ita.1", "Serie A"), ("ger.1", "Bundesliga"), ("por.1", "Liga Portugal"),
        ("ned.1", "Eredivisie"), ("tur.1", "Super Lig"), ("fra.2", "Ligue 2"),
        ("eng.2", "Championship"), ("uefa.champions", "Ligue des Champions"),
        ("uefa.europa", "Ligue Europa")
    ]
    for code, nom in ligues:
        try:
            url = f"https://espn.com{code}/scoreboard"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            res = urllib.request.urlopen(req, timeout=10)
            data = json.loads(res.read().decode("utf-8"))
            for ev in data.get("events", []):
                comp = ev["competitions"][0]
                home = next(c for c in comp["competitors"] if c["homeAway"] == "home")
                away = next(c for c in comp["competitors"] if c["homeAway"] == "away")
                h = home["team"].get("shortDisplayName", home["team"]["displayName"])
                a = away["team"].get("shortDisplayName", away["team"]["displayName"])
                statut = ev["status"]["type"]["shortDetail"]
                score = f"{home.get('score', '0')} - {away.get('score', '0')} ({statut})" if ev["status"]["type"]["state"] != "pre" else statut
                matchs.append({"ligue": nom, "domicile": h, "exterieur": a, "score": score, "date": ev["date"]})
        except Exception:
            pass
    if matchs:
        source_utilisee = "ESPN"

# Source 3 : TheSportsDB (secours mondial)
if not matchs:
    try:
        url = f"https://thesportsdb.com{date_iso}&s=Soccer"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        res = urllib.request.urlopen(req, timeout=15)
        data = json.loads(res.read().decode("utf-8"))
        for ev in (data.get("events") or [])[:50]:
            matchs.append({
                "ligue": ev.get("strLeague", "Football"),
                "domicile": ev.get("strHomeTeam", ""),
                "exterieur": ev.get("strAwayTeam", ""),
                "score": (ev.get("strTime") or "")[:5] + " UTC",
                "date": ev.get("dateEvent", date_iso)
            })
        if matchs:
            source_utilisee = "TheSportsDB"
    except Exception:
        pass

matchs.sort(key=lambda x: x["date"])
with open("matchs.json", "w", encoding="utf-8") as f:
    json.dump({
        "updated": f"{maintenant.strftime('%d/%m/%Y %H:%M UTC')} ({source_utilisee})",
        "matchs": matchs
    }, f, ensure_ascii=False, indent=2)
