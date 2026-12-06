# 12: Auftragsdaten begrenzt und zugesagt aufbewahren

**What to build:** Anwendungen können Ergebnisse und Kennungszuordnungen für die zugesagte Dauer nutzen, während nicht mehr benötigte Eingabebilder entfernt und neue Aufträge bei vollem Speicher abgelehnt werden.

**Blocked by:** 09: Ausführung bei technischem Fehler begrenzt wiederholen.

**Status:** ready-for-agent

- [ ] Eingabebilder werden entfernt, sobald der Auftrag und seine noch laufenden Versuche sie nicht mehr benötigen; dies berücksichtigt auch mögliche doppelte Berechnung auf entfernten IPCs.
- [ ] Ergebnisse und Kennungszuordnungen bleiben für eine konfigurierbare Dauer erhalten. Innerhalb dieser Dauer funktionieren Abruf und Wiederholungserkennung weiter.
- [ ] Nach Ende der Dauer sind Ergebnisabruf und Wiederholungserkennung nicht mehr zugesagt; diese Grenze ist dokumentiert.
- [ ] Volle Auftragsspeicher erzeugen eine ausdrückliche Ablehnung neuer Aufträge. Laufende Aufträge und bereits zugesagte Aufbewahrungszeiten werden nicht zur Platzbeschaffung verdrängt.
- [ ] Die Wiederholungserkennung innerhalb der Aufbewahrung funktioniert auch dann, wenn nicht mehr benötigte Eingabebilder bereits entfernt wurden.
- [ ] Dokumentierte Betriebsinformationen und Integrationstests machen Datenlebenszyklus, Speicherablehnung und Aufbewahrung nachvollziehbar, ohne ein internes Datenbankschema als Testvertrag festzulegen.
