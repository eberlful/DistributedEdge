# 10: Bei Netztrennung im erreichbaren Inferenzverbund weiterarbeiten

**What to build:** Getrennte Gerätegruppen bearbeiten mit ihren erreichbaren Modellinstanzen weiter Aufträge und melden fehlende Fähigkeiten eindeutig.

**Blocked by:** 03: Auftragsfristen bis zum Ergebnis durchsetzen; 08: Ausführungsziel nach erwarteter Ergebniszeit wählen.

**Status:** ready-for-agent

- [ ] Nicht erreichbare oder nicht mehr hinreichend aktuell bestätigte Modellinstanzen werden nicht für neue Ausführungen ausgewählt.
- [ ] Jede noch verbundene Gruppe nutzt weiterhin ihre erreichbaren passenden Instanzen und arbeitet ohne zentrales Quorum weiter.
- [ ] Gibt es kein erreichbares passendes Profil, erhält die Anwendung einen eindeutigen Nichtverfügbarkeitsfehler.
- [ ] Bereits angenommene Aufträge behalten ihre ursprüngliche Frist und Zuständigkeit; eine Netztrennung führt zu keiner automatischen Übernahme des zuständigen IPCs.
- [ ] Erreichbarkeit, Aktualität und Fehler sind in den Betriebsinformationen sichtbar; Wiederverbindung macht freigegebene bereite Instanzen wieder nutzbar.
- [ ] Ein Integrationstest trennt und verbindet IPC-Rollen gezielt und prüft fortgesetzte Bearbeitung innerhalb der erreichbaren Gruppen sowie unveränderte Fristen.
