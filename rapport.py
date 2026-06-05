import platform
import datetime
import socket
import subprocess
import urllib.request
import json
import csv
import shutil

try:
    import psutil
    PSUTIL_OK = True
except ImportError:
    PSUTIL_OK = False

# ─── Infos machine ───────────────────────────────────────────────────────────
infos = {
    "Machine":        platform.node(),
    "Système":        platform.system() + " " + platform.release(),
    "Architecture":   platform.machine(),
    "Version Python": platform.python_version(),
    "Date":           datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
    "Adresse IP":     socket.gethostbyname(socket.gethostname()),
}

total_disk, used_disk, free_disk = shutil.disk_usage("/")
disque_pct = round((used_disk / total_disk) * 100, 1)
infos["Disque libre"] = f"{free_disk // (2**30)} Go / {total_disk // (2**30)} Go"

ram_total = ram_pct = None
if PSUTIL_OK:
    ram = psutil.virtual_memory()
    ram_total = round(ram.total / (1024**3), 1)
    ram_pct   = ram.percent
    infos["RAM totale"] = f"{ram_total} Go"

print("=== Informations machine ===")
for k, v in infos.items():
    print(f"  {k} : {v}")

# ─── Scan de ports ───────────────────────────────────────────────────────────
ports = [80, 443, 22, 3389, 8080]
resultats_ports = {}

print("\n--- Ports ouverts ---")
for port in ports:
    s = socket.socket()
    s.settimeout(0.5)
    result = s.connect_ex(("localhost", port))
    statut = "OUVERT" if result == 0 else "Fermé"
    resultats_ports[port] = statut
    print(f"  Port {port} : {statut}")
    s.close()

# ─── Ping ────────────────────────────────────────────────────────────────────
cibles = {
    "Passerelle (192.168.1.1)":     "192.168.1.1",
    "Passerelle alt (192.168.0.1)": "192.168.0.1",
    "Google DNS (8.8.8.8)":         "8.8.8.8",
    "Cloudflare DNS (1.1.1.1)":     "1.1.1.1",
    "Google.com":                   "google.com",
}

resultats_ping = {}
print("\n--- Ping des adresses ---")
for nom, cible in cibles.items():
    result = subprocess.run(
        ["ping", "-n", "1", "-w", "500", cible],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    statut = "JOIGNABLE" if result.returncode == 0 else "Injoignable"
    resultats_ping[nom] = statut
    print(f"  {nom} : {statut}")

# ─── Météo ───────────────────────────────────────────────────────────────────
latitude, longitude, ville = 49.0167, 1.1500, "Évreux"
temperature = vitesse_vent = description = None

url = (
    f"https://api.open-meteo.com/v1/forecast"
    f"?latitude={latitude}&longitude={longitude}&current_weather=true"
)

codes_meteo = {
    0: "Ciel dégagé ☀️",          1: "Peu nuageux 🌤️",
    2: "Partiellement nuageux ⛅",  3: "Couvert ☁️",
    45: "Brouillard 🌫️",          48: "Brouillard givrant 🌫️",
    51: "Bruine légère 🌦️",       53: "Bruine modérée 🌦️",
    55: "Bruine forte 🌦️",        61: "Pluie légère 🌧️",
    63: "Pluie modérée 🌧️",       65: "Pluie forte 🌧️",
    71: "Neige légère 🌨️",        73: "Neige modérée 🌨️",
    75: "Neige forte 🌨️",         77: "Grésil 🌨️",
    80: "Averses légères 🌦️",     81: "Averses modérées 🌦️",
    82: "Averses violentes 🌦️",   85: "Averses de neige 🌨️",
    86: "Averses de neige fortes 🌨️", 95: "Orage ⛈️",
    96: "Orage avec grêle ⛈️",    99: "Orage violent ⛈️",
}

try:
    with urllib.request.urlopen(url, timeout=5) as response:
        data = json.loads(response.read())
    meteo        = data["current_weather"]
    temperature  = meteo["temperature"]
    vitesse_vent = meteo["windspeed"]
    description  = codes_meteo.get(meteo["weathercode"], "Conditions inconnues")
    print(f"\n--- Météo à {ville} ---")
    print(f"  Température : {temperature}°C")
    print(f"  Vent        : {vitesse_vent} km/h")
    print(f"  Conditions  : {description}")
except Exception as e:
    print(f"\n[Météo] Erreur : {e}")

# ─── Export CSV ──────────────────────────────────────────────────────────────
with open("rapport.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f, delimiter=";")

    writer.writerow(["INFORMATIONS MACHINE"])
    writer.writerow(["Champ", "Valeur"])
    for k, v in infos.items():
        writer.writerow([k, v])
    writer.writerow([])

    writer.writerow(["PORTS RÉSEAU"])
    writer.writerow(["Port", "Statut"])
    for port, statut in resultats_ports.items():
        writer.writerow([port, statut])
    writer.writerow([])

    writer.writerow(["PING RÉSEAU"])
    writer.writerow(["Cible", "Statut"])
    for nom, statut in resultats_ping.items():
        writer.writerow([nom, statut])
    writer.writerow([])

    if temperature is not None:
        writer.writerow(["MÉTÉO"])
        writer.writerow(["Champ", "Valeur"])
        writer.writerow(["Ville", ville])
        writer.writerow(["Température", f"{temperature}°C"])
        writer.writerow(["Vent", f"{vitesse_vent} km/h"])
        writer.writerow(["Conditions", description])

print("\nRapport CSV généré : rapport.csv")

# ─── Helper barre de progression ─────────────────────────────────────────────
def barre(pct, couleur):
    return (
        f'<div class="progress-wrap">'
        f'<div class="progress-bar" style="width:{pct}%; background:{couleur};">'
        f'<span>{pct}%</span></div></div>'
    )

# ─── Rapport HTML ────────────────────────────────────────────────────────────
horodatage = datetime.datetime.now().strftime("%d/%m/%Y à %H:%M:%S")
machine    = platform.node()

html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Rapport Système — {machine}</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>

<header>
  <div class="badge">// Rapport système automatisé</div>
  <h1>&#x1F5A5; <span>{machine}</span></h1>
  <div class="sub">Généré le {horodatage} &nbsp;·&nbsp; Script Python BTS SIO</div>
</header>

<main>

  <!-- Infos machine -->
  <div class="card">
    <div class="card-header">
      <span class="icon">⚙️</span>
      <h2>Informations machine</h2>
    </div>
    <table>
      <thead><tr><th>Champ</th><th>Valeur</th></tr></thead>
      <tbody>
"""

for k, v in infos.items():
    html += f"        <tr><td>{k}</td><td>{v}</td></tr>\n"

html += "      </tbody>\n    </table>\n  </div>\n\n"

# Barres RAM / Disque
if PSUTIL_OK and ram_total is not None:
    ram_color  = "#2ea043" if ram_pct < 70 else ("#e3b341" if ram_pct < 90 else "#da3633")
    disk_color = "#2ea043" if disque_pct < 70 else ("#e3b341" if disque_pct < 90 else "#da3633")
    html += f"""  <!-- Ressources -->
  <div class="card">
    <div class="card-header">
      <span class="icon">📊</span>
      <h2>Ressources système</h2>
    </div>
    <table>
      <thead><tr><th>Ressource</th><th>Utilisation</th></tr></thead>
      <tbody>
        <tr><td>RAM ({ram_total} Go)</td><td>{barre(ram_pct, ram_color)}</td></tr>
        <tr><td>Disque ({infos["Disque libre"]})</td><td>{barre(disque_pct, disk_color)}</td></tr>
      </tbody>
    </table>
  </div>

"""

# Ports
html += """  <!-- Ports -->
  <div class="card">
    <div class="card-header">
      <span class="icon">🔌</span>
      <h2>Scan de ports (localhost)</h2>
    </div>
    <table>
      <thead><tr><th>Port</th><th>Statut</th></tr></thead>
      <tbody>
"""
for port, statut in resultats_ports.items():
    cls = "badge-ok" if statut == "OUVERT" else "badge-ko"
    html += f'        <tr><td>:{port}</td><td><span class="{cls}">{statut}</span></td></tr>\n'
html += "      </tbody>\n    </table>\n  </div>\n\n"

# Ping
html += """  <!-- Ping -->
  <div class="card">
    <div class="card-header">
      <span class="icon">📡</span>
      <h2>Ping réseau</h2>
    </div>
    <table>
      <thead><tr><th>Cible</th><th>Statut</th></tr></thead>
      <tbody>
"""
for nom, statut in resultats_ping.items():
    cls = "badge-ok" if statut == "JOIGNABLE" else "badge-ko"
    html += f'        <tr><td>{nom}</td><td><span class="{cls}">{statut}</span></td></tr>\n'
html += "      </tbody>\n    </table>\n  </div>\n\n"

# Météo
if temperature is not None:
    html += f"""  <!-- Météo -->
  <div class="card">
    <div class="card-header">
      <span class="icon">🌤️</span>
      <h2>Météo locale — {ville}</h2>
    </div>
    <div class="meteo-grid">
      <div class="meteo-item">
        <div class="val">{temperature}°C</div>
        <div class="lbl">Température</div>
      </div>
      <div class="meteo-item">
        <div class="val">{vitesse_vent} <small style="font-size:1rem">km/h</small></div>
        <div class="lbl">Vent</div>
      </div>
      <div class="meteo-item">
        <div class="val" style="font-size:1.1rem">{description}</div>
        <div class="lbl">Conditions</div>
      </div>
    </div>
  </div>

"""

html += f"""</main>

<footer>
  <p>Rapport généré automatiquement le {horodatage} &nbsp;·&nbsp; Python {platform.python_version()} &nbsp;·&nbsp; BTS SIO</p>
</footer>

</body>
</html>
"""

with open("rapport.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Rapport HTML généré : rapport.html")
print("Rapport CSV  généré : rapport.csv")