# 09: Ausführung bei technischem Fehler begrenzt wiederholen

**What to build:** Ein Auftrag kann trotz unklarem Ausgang eines Ausführungsversuchs innerhalb seiner Restzeit noch ein eindeutiges gültiges Ergebnis erhalten.

**Blocked by:** 03: Auftragsfristen bis zum Ergebnis durchsetzen; 08: Ausführungsziel nach erwarteter Ergebniszeit wählen.

**Status:** ready-for-agent

- [ ] Nach technischem Fehler oder unklarem Ausgang darf ein weiterer zulässiger Ausführungsversuch auf einer passenden Instanz erfolgen.
- [ ] Auftragskennung und ursprüngliche Frist bleiben unverändert; die dauerhaft nachvollziehbare Höchstzahl beträgt anfangs zwei Ausführungsversuche insgesamt.
- [ ] Unsicher angenommene Ausführungsversuche dürfen nicht durch neue Verbindungs- oder Aufnahmeversuche aus der Zählung verschwinden.
- [ ] Ungültige Eingabedaten lösen keine erneute Ausführung aus; vorsorgliche parallele Kopien werden nicht gestartet.
- [ ] Bei unklarem Ausgang darf ein vorheriger Versuch noch laufen. Auch bei mehreren eingehenden Ergebnissen wird höchstens ein rechtzeitiges gültiges Ergebnis dauerhaft akzeptiert.
- [ ] Betriebsinformationen zeigen Versuche und Wiederholungsgründe; Integrationstests unterbrechen die Verbindung nach Annahme und prüfen Versuchslimit, Frist und eindeutigen Abschluss.
