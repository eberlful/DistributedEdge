# 03: Auftragsfristen bis zum Ergebnis durchsetzen

**What to build:** Eine Anwendung erkennt, ob ihr Ergebnis rechtzeitig vorliegt, und erhält bei Fristüberschreitung einen eindeutigen Abschluss.

**Blocked by:** 01: Inferenzauftrag lokal annehmen und Ergebnis abrufen.

**Status:** ready-for-agent

- [ ] Die ursprüngliche Frist umfasst den gesamten Auftrag ab Absenden einschließlich Übertragung und Warteschlange und wird dauerhaft festgehalten.
- [ ] Ein bis zur Frist beim zuständigen Anlagen-IPC dauerhaft gespeichertes Ergebnis bleibt bei späterem Abruf als rechtzeitig bearbeitet erkennbar; Ergebniszeitpunkt und Frist werden mitgeliefert.
- [ ] Ohne rechtzeitiges Ergebnis entsteht ein eindeutiger Fristfehler; abgelaufene wartende Aufträge werden nicht neu gestartet und verspätete Ergebnisse werden verworfen.
- [ ] Laufende Berechnungen werden bei Fristablauf nur über einen unterstützten Abbruch beendet.
- [ ] Ein belegter Ausführungsplatz wird erst nach tatsächlichem Ende oder bestätigtem Abbruch freigegeben.
- [ ] Die öffentliche API und Betriebsinformationen machen Fristverletzungen erkennbar; Integrationstests prüfen wartende, laufende, abbrechbare und nicht abbrechbare Aufträge sowie spätere Ergebnisabfragen.
