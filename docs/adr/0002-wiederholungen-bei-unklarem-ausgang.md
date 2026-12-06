# Wiederholungen bei unklarem Auftragsausgang erlauben

Ein ausführender Anlagen-IPC kann nach Annahme eines Auftrags unerreichbar werden, ohne dass feststeht, ob die Berechnung abgeschlossen wurde. Statt in diesem Fall auf eine Wiederholung zu verzichten, darf derselbe Auftrag mit unveränderter Kennung auf einer anderen passenden Modellinstanz erneut ausgeführt werden, sofern ausreichend Restzeit vorhanden ist. Wir akzeptieren mögliche doppelte Rechenarbeit, damit der Auftrag trotz unklarem Ausgang noch rechtzeitig ein Ergebnis liefern kann; die aufrufende Anwendung akzeptiert höchstens ein gültiges Ergebnis. Diese Entscheidung wurde in Q10 des Designinterviews bestätigt.

Angenommene Aufträge werden auf dem zuständigen IPC lokal dauerhaft gesichert; nach dessen Neustart gilt weiterhin die ursprüngliche Frist. Eine automatische Übernahme der Zuständigkeit durch andere IPCs ist zunächst nicht vorgesehen; siehe [ADR-0003](0003-lokal-gesicherte-auftragszustaendigkeit.md).

In Q22 wurde festgelegt, dass die Anwendung die Auftragskennung vor dem ersten Absenden vergibt. Solange die Zuordnung aufbewahrt wird, führt dieselbe Kennung mit gleichem Inhalt zum bestehenden Auftrag; abweichender Inhalt wird abgelehnt. Nach Q25 gilt zusätzlich zur Frist eine konfigurierbare Höchstzahl von anfangs zwei Ausführungsversuchen insgesamt. Wiederholt wird nach technischem Fehler oder unklarem Ausgang; vorsorgliche parallele Kopien und Wiederholungen wegen ungültiger Eingabedaten sind nicht vorgesehen.

Q28 begrenzt die Aufbewahrung von Ergebnissen und Kennungszuordnungen auf eine konfigurierbare Dauer. Danach enden Ergebnisabruf und Wiederholungserkennung. Es wird keine unbegrenzte Erkennung wiederholter Einreichungen zugesagt.
