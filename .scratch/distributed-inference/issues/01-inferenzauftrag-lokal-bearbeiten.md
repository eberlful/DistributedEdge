# 01: Inferenzauftrag lokal annehmen und Ergebnis abrufen

**What to build:** Eine Anwendung reicht einen vollständigen Inferenzauftrag an ihrem Anlagen-IPC ein und ruft später dessen Zustand sowie das Ergebnis einer manuell eingerichteten Testauswertung ab.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Ein ausführbarer schmaler Ablauf verbindet dokumentierte Auftrags- und Status-API, lokale Auftragsverwaltung und Modelladapter; ein Auftrag endet mit abrufbarem Ergebnis oder erkennbarem Fehler.
- [ ] Die technische Auswahl von Sprache, lokalem Auftragsspeicher und Transport wird nach CPU-Lauffähigkeit, Offlinebetrieb, Industrial-Edge-Paketierbarkeit und Wartbarkeit begründet.
- [ ] Die Anwendung liefert ihre Auftragskennung und ein Auswertungsprofil; die Annahme wird erst nach dauerhafter lokaler Sicherung bestätigt. Bereits abgeschlossene Ergebnisse sind nach Prozessneustart weiterhin abrufbar.
- [ ] Eine manuell konfigurierte, steuerbar langsame Testauswertung meldet Auswertungsprofil und Betriebsbereitschaft und erlaubt reproduzierbare Zustandsprüfungen.
- [ ] Die Anwendung kann die Verbindung nach Annahme schließen und Zustand sowie Ergebnis später wieder abfragen.
- [ ] Konfiguration, Auftragszustand und grundlegende Betriebsinformationen sind dokumentiert; Betriebslogs enthalten keine Bildinhalte.
- [ ] Ein Integrationstest demonstriert den vollständigen Ablauf ausschließlich über öffentliche Auftrags-, Ergebnis- und Statusschnittstellen.
