# 16: Inferenz innerhalb des IPC-Ressourcenbudgets betreiben

**What to build:** Der Betreiber führt die Inferenzsoftware mit festen Speicher-, Ausführungs- und gerätegerechten CPU-Grenzen aus und kann deren Verhalten unter Last nachvollziehen.

**Blocked by:** 12: Auftragsdaten begrenzt und zugesagt aufbewahren; 15: CPU-OCR als Industrial Edge App bereitstellen.

**Status:** ready-for-agent

- [ ] Ein ausdrücklich konfiguriertes Ressourcenbudget umfasst die gesamte Inferenzsoftware je IPC, einschließlich Modellanbindung und Auftragsspeicher.
- [ ] Parallelitäts-, Arbeitsspeicher- und Auftragsspeichergrenzen sowie eine zum Gerät passende CPU-Zuteilung sind in Betriebskonfiguration und Paketierung umgesetzt.
- [ ] Die Verteilung erweitert diese Grenzen nicht automatisch. Abgelehnte neue Aufträge verdrängen weder laufende Aufträge noch zugesagte Aufbewahrungszeiten.
- [ ] Konfigurierte Budgets, beobachtete Auslastung und Ablehnungsgründe sind über die vorgesehenen Betriebsinformationen nachvollziehbar.
- [ ] Eine reproduzierbare Überlastprüfung zeigt die Wirkung der Grenzen und fortgesetzte Bearbeitung bestehender Aufträge.
- [ ] Die auf dem konkreten Gerät verfügbaren Begrenzungsmechanismen und erforderlichen Messungen zum Schutz übriger Anlagenanwendungen werden dokumentiert; unbekannten Geräten werden keine unbelegten Isolationsgarantien zugeschrieben.
