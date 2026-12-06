# 13: Auftragsfristen mit verlässlicher lokaler Zeit bewerten

**What to build:** Ein Anlagen-IPC setzt gespeicherte Aufträge nur mit plausibler Zeitbasis fort und sperrt bei erheblichen Zeitfehlern neue Aufträge.

**Blocked by:** 11: Auftragsbearbeitung nach IPC-Neustart fortsetzen.

**Status:** ready-for-agent

- [ ] Die Zeitbasis verwendet einen lokal erreichbaren Zeitdienst und erhält den vorgesehenen Offlinebetrieb ohne Internet.
- [ ] Kriterien und Toleranzen für plausible Zeit und erhebliche Zeitfehler werden festgelegt, konfigurierbar gemacht und begründet.
- [ ] Nach Neustart werden gespeicherte Aufträge erst bei plausibler Zeitbasis fortgesetzt; ursprüngliche Fristen werden niemals neu gestartet.
- [ ] Erkannte erhebliche Zeitfehler sperren den betroffenen IPC für neue Aufträge und erzeugen einen sichtbaren Betriebszustand.
- [ ] Die Rückkehr zu einer plausiblen Zeitbasis wird nachvollziehbar behandelt, ohne abgelaufene Aufträge wieder gültig zu machen.
- [ ] Eine kontrollierte Testumgebung reproduziert unplausible Zeit nach Neustart und erhebliche Zeitfehler während des Betriebs; API-Tests prüfen Sperre, Wiederanlauf und unveränderte Fristen gemäß ADR-0004.
