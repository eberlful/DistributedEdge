# 02: Geschützte und wiederholbare Auftragsannahme

**What to build:** Berechtigte Anwendungen reichen Aufträge auch nach einer verlorenen Bestätigung erneut ein und erhalten ihren bestehenden Auftrag, ohne fremde Aufträge lesen zu können.

**Blocked by:** 01: Inferenzauftrag lokal annehmen und Ergebnis abrufen.

**Status:** ready-for-agent

- [ ] Jede Anwendung besitzt eine lokal prüfbare eigene Identität mit erlaubten Auswertungsprofilen, Prioritätsstandardwert und maximal zulässiger Auftragspriorität.
- [ ] Unberechtigte Profile und Prioritäten werden abgelehnt; Auftrags- und Ergebnisabrufe sind auf die eigene Anwendung begrenzt. Eine fremde Auftragskennung eröffnet keinen Zugriff.
- [ ] Erneute Einreichung mit gleicher Kennung und gleichem Inhalt führt innerhalb der aufbewahrten Zuordnung zum vorhandenen Auftrag und erzeugt keine zweite Auftragserstellung.
- [ ] Gleiche Kennung mit abweichendem Inhalt wird eindeutig zurückgewiesen. Die Zuordnung übersteht einen Prozessneustart.
- [ ] Ein Integrationstest unterbricht die Bestätigung nach dauerhafter Annahme und weist den wiederholbaren Abruf des bestehenden Auftrags nach.
- [ ] API-Dokumentation und Betriebsinformationen unterscheiden fehlende Berechtigung und Kennungskonflikt, ohne Bildinhalte oder fremde Ergebnisse offenzulegen.
