# 17: Drei-IPC-Pilot mit Überlastvergleich abnehmen

**What to build:** Der Betreiber kann den vollständigen Drei-IPC-Piloten reproduzierbar ausführen und anhand dokumentierter Messungen den Nutzen sowie die Betriebsgrenzen der Verteilung beurteilen.

**Blocked by:** 07: Auftragsprioritäten mit Wartezeitanhebung anwenden; 10: Bei Netztrennung im erreichbaren Inferenzverbund weiterarbeiten; 13: Auftragsfristen mit verlässlicher lokaler Zeit bewerten; 14: Gestörte Modellinstanz begrenzt wiederherstellen; 16: Inferenz innerhalb des IPC-Ressourcenbudgets betreiben.

**Status:** ready-for-agent

- [ ] Der Pilot verwendet A und B mit kompatibler CPU-OCR-Instanz sowie C als Auftraggeber ohne eigenes OCR-Modell. C erhält passende OCR-Ergebnisse ohne lokales Laden.
- [ ] Eine reproduzierbare Ablaufbeschreibung und ausführbare Prüfung nutzen die öffentliche Auftrags-, Ergebnis- und Status-API; es wird kein zentraler Verteiler benötigt.
- [ ] Die Integration weist Prioritäten, Wartezeitanhebung, begrenzte Aufnahme, Netztrennung, Modellstörung, Wiederholungen, IPC-Neustart, Rechte, Aufbewahrung und Zeitfehler unter den vereinbarten Regeln nach.
- [ ] Für denselben dokumentierten Auftragsstrom auf A werden ausschließlich lokale Bearbeitung und Bearbeitung mit Ausweichen auf B verglichen. Last, Profile, Fristen, Ressourcenbudgets und Messdauer werden festgehalten.
- [ ] Die Verteilung schließt in der definierten Überlastsituation mehr Aufträge rechtzeitig ab; Zielwahl, Übertragung, Warte- und Ausführungszeiten sowie Fehlergründe sind auswertbar.
- [ ] Die gerätespezifische Abnahme prüft Paketierung, dauerhafte Datenablage, Wiederanlauf und Ressourcenwirkung auf den vorgesehenen IEDs und hält IPC-Modell, Device-OS, relevante Konfiguration und repräsentative Produktionsdaten fest.
- [ ] Fehlende vorgesehene Geräte oder Produktionsdaten werden als externe Voraussetzung der Geräteabnahme ausgewiesen; diese Messabnahme darf dann nicht als erledigt gelten und es wird keine Produktionsfreigabe behauptet.
- [ ] Die Ergebnisse unterscheiden Funktionsnachweise, den kontrollierten Überlastvergleich und tatsächlich auf Zielgeräten gemessene Produktionsgrenzen; Bildinhalte erscheinen nicht in Betriebslogs.
