# 06: Inferenzauftrag sicher an einen freigegebenen IPC senden

**What to build:** Ein Anlagen-IPC ohne eigene passende Modellinstanz lässt den vollständigen Auftrag auf einem freigegebenen anderen Anlagen-IPC ausführen und stellt das Ergebnis seiner Anwendung bereit.

**Blocked by:** 02: Geschützte und wiederholbare Auftragsannahme.

**Status:** ready-for-agent

- [ ] Teilnehmende Anlagen-IPCs werden ausdrücklich konfiguriert und authentifizieren sich bei verschlüsselter Kommunikation gegenseitig.
- [ ] Ein neu angeschlossenes oder nicht freigegebenes Gerät erhält keinen Zugang zu Aufträgen oder Bildern.
- [ ] Freigegebene IPCs veröffentlichen beziehungsweise ermitteln erreichbare Auswertungsprofile und Betriebsbereitschaft; nur exakt passende Profile sind austauschbar.
- [ ] Ein Auftraggeber ohne eigene passende Modellinstanz erreicht über einen anderen IPC ein Ergebnis, ohne lokal ein Modell zu laden.
- [ ] Der ursprüngliche Anlagen-IPC bleibt für Auftrag und Ergebnis verantwortlich; ausführende IPCs reichen angenommene Aufträge nicht weiter.
- [ ] Ein Integrationstest mit zwei eigenständig laufenden IPC-Rollen prüft den vollständigen sicheren Austausch, Profilinkompatibilität und verweigerten Zugriff eines nicht freigegebenen Geräts.
- [ ] Der Ablauf benötigt keinen zentralen Verteiler und nach Einrichtung keine Internetverbindung.
