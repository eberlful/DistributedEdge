# 11: Auftragsbearbeitung nach IPC-Neustart fortsetzen

**What to build:** Nach einem Neustart ihres zuständigen IPCs kann die Anwendung ihre gespeicherten Aufträge wieder abrufen und deren noch zulässige Bearbeitung fortsetzen.

**Blocked by:** 09: Ausführung bei technischem Fehler begrenzt wiederholen.

**Status:** ready-for-agent

- [ ] Angenommene Aufträge, bereits abgeschlossene Ergebnisse und aufbewahrte Kennungszuordnungen sind nach Neustart wieder auffindbar.
- [ ] Gespeicherte offene Aufträge werden innerhalb ihrer ursprünglichen Restzeit fortgesetzt beziehungsweise bei abgelaufener Frist entsprechend abgeschlossen.
- [ ] Bereits gestartete oder unklar ausgegangene entfernte Versuche werden beim Wiederanlauf berücksichtigt; Frist und Versuchshöchstzahl werden nicht erneuert.
- [ ] Eine verlorene Bestätigung und erneute Einreichung nach Neustart erzeugen innerhalb der Aufbewahrung keinen zweiten Auftrag.
- [ ] Andere IPCs können weiterhin ihre eigenen Aufträge koordinieren, übernehmen die ausgefallene Zuständigkeit aber nicht automatisch.
- [ ] Integrationstests starten den zuständigen IPC in unterschiedlichen beobachtbaren Bearbeitungsphasen neu und prüfen ausschließlich über die öffentlichen Schnittstellen den fortgesetzten beziehungsweise endgültigen Zustand.
