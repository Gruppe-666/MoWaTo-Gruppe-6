"""Modul ausgabe: formatiert Messwerte als lesbaren Text für das Terminal."""


def dauer_formatieren(sekunden):
    """Formatiert Sekunden als Text, z. B. "2 Tage, 3 Stunden, 5 Minuten"."""
    if sekunden < 0:
        raise ValueError("Die Dauer darf nicht negativ sein.")

    tage, rest = divmod(int(sekunden), 24 * 60 * 60)
    stunden, rest = divmod(rest, 60 * 60)
    minuten = rest // 60

    teile = []
    if tage:
        teile.append(f"{tage} Tag{'e' if tage != 1 else ''}")
    if stunden:
        teile.append(f"{stunden} Stunde{'n' if stunden != 1 else ''}")
    teile.append(f"{minuten} Minute{'n' if minuten != 1 else ''}")
    return ", ".join(teile)


def prozesszeilen(prozesse, schluessel):
    """Baut je Prozess eine eingerückte Zeile mit PID, Name und Wert."""
    return [
        f"    {prozess['name']} (PID {prozess['pid']}): {prozess[schluessel]} %"
        for prozess in prozesse
    ]


def lesbar_formatieren(messwerte):
    """Wandelt die Messwerte aus messung.alles_messen() in lesbaren Text um."""
    system = messwerte["system"]
    cpu = messwerte["cpu"]
    ram = messwerte["ram"]
    netzwerk = messwerte["netzwerk"]
    prozesse = messwerte["prozesse"]
    temperatur = messwerte["temperatur"]
    akku = messwerte["akku"]

    zeilen = [
        f"Zeitpunkt:   {messwerte['zeitpunkt']}",
        f"Rechner:     {system['rechnername']}",
        (f"System:      {system['betriebssystem']} "
         f"{system['betriebssystemversion']} ({system['architektur']})"),
        (f"CPU:         {cpu['auslastung_prozent']} %, "
         f"{cpu['kerne_physisch']} Kerne / {cpu['kerne_logisch']} Threads"),
        (f"RAM:         {ram['auslastung_prozent']} % "
         f"({ram['belegt_gib']} von {ram['gesamt_gib']} GiB)"),
        f"Swap:        {ram['swap_auslastung_prozent']} %",
        f"Laufzeit:    {dauer_formatieren(messwerte['laufzeit']['laufzeit_sekunden'])}",
    ]

    if temperatur["cpu_grad"] is not None:
        zeilen.append(f"Temperatur:  {temperatur['cpu_grad']} °C (CPU)")
    else:
        zeilen.append(f"Temperatur:  unbekannt ({temperatur['hinweis']})")

    if akku is not None:
        netz = "am Netz" if akku["netzteil_angeschlossen"] else "Akkubetrieb"
        zeilen.append(f"Akku:        {akku['ladestand_prozent']} % ({netz})")

    zeilen.append("Festplatten:")
    for festplatte in messwerte["festplatten"]:
        zeilen.append(
            f"    {festplatte['pfad']}: {festplatte['auslastung_prozent']} % belegt, "
            f"{festplatte['frei_gib']} GiB frei")

    zeilen.append(
        f"Netzwerk:    {netzwerk['gesendet_mib']} MiB gesendet, "
        f"{netzwerk['empfangen_mib']} MiB empfangen")

    zeilen.append(f"Prozesse:    {prozesse['anzahl']} laufen")
    zeilen.append("  Höchste CPU-Last:")
    zeilen.extend(prozesszeilen(prozesse["nach_cpu"], "cpu_prozent"))
    zeilen.append("  Höchste RAM-Last:")
    zeilen.extend(prozesszeilen(prozesse["nach_ram"], "ram_prozent"))

    zeilen.append("Angemeldete Benutzer:")
    for benutzer in messwerte["benutzer"]:
        zeilen.append(f"    {benutzer['name']} seit {benutzer['angemeldet_seit']}")
    if not messwerte["benutzer"]:
        zeilen.append("    keine")

    return "\n".join(zeilen)
