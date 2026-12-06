# 07: Auftragsprioritäten mit Wartezeitanhebung anwenden

**What to build:** Wartende Aufträge werden nach fachlicher Dringlichkeit bearbeitet, während länger wartende Arbeit schrittweise eine höhere Ausführungschance erhält.

**Blocked by:** 04: Parallele Ausführung und Auftragsaufnahme begrenzen; 06: Inferenzauftrag sicher an einen freigegebenen IPC senden.

**Status:** ready-for-agent

- [ ] Die Stufen niedrig, normal und hoch beeinflussen die Auswahl des höchstpriorisierten aktuell ausführbaren Auftrags.
- [ ] Innerhalb derselben effektiven Priorität werden ältere Aufträge zuerst bearbeitet.
- [ ] Nach konfigurierbarer Wartezeit steigt die effektive Priorität schrittweise; ursprüngliche und effektive Priorität bleiben nachvollziehbar.
- [ ] Prioritätswechsel unterbrechen keine laufende Berechnung und machen abgelaufene Aufträge nicht wieder gültig.
- [ ] Eigene und fremde Aufträge folgen derselben Auswahlregel; Herkunft allein erzeugt keinen Vorrang.
- [ ] Integrationstests mit lokalen und über einen freigegebenen IPC eingehenden Aufträgen zeigen Prioritätsreihenfolge, gleiche Behandlung der Herkunft, Wartezeitanhebung und fortgesetzte Ausführung anderer startbarer Aufträge bei blockierter Modellinstanz.
