# 04: Parallele Ausführung und Auftragsaufnahme begrenzen

**What to build:** Ein Anlagen-IPC bearbeitet mehrere geeignete Aufträge innerhalb konfigurierter Grenzen und weist zusätzliche Last ausdrücklich zurück.

**Blocked by:** 01: Inferenzauftrag lokal annehmen und Ergebnis abrufen.

**Status:** ready-for-agent

- [ ] Die Zahl gleichzeitig laufender Berechnungen ist je Anlagen-IPC und zusätzlich je Modellinstanz konfigurierbar; anfangs läuft höchstens eine Berechnung je Modellinstanz.
- [ ] Eine gemeinsame lokale Ausführungswarteschlange berücksichtigt die Ausführbarkeit: Ein Auftrag für eine beschäftigte Instanz blockiert andere ausführbare Aufträge nicht.
- [ ] Wartende Aufträge sind sowohl nach Anzahl als auch nach gesamter Eingabedatenmenge begrenzt.
- [ ] Erreichte Aufnahmegrenzen erzeugen eine ausdrückliche Ablehnung beziehungsweise einen erkennbaren Überlastungsabschluss; bereits aufgenommene Aufträge bleiben erhalten.
- [ ] Konfigurierte Grenzen, Warteschlangenzustand und aktive Ausführungen sind in den Betriebsinformationen nachvollziehbar.
- [ ] Integrationstests belasten jede Grenze gezielt und prüfen über die öffentlichen Schnittstellen sowohl Ablehnung als auch fortgesetzte Bearbeitung bereits angenommener Aufträge.
