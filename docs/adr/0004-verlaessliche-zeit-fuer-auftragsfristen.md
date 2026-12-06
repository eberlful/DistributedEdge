# Verlässliche lokale Zeit für gespeicherte Auftragsfristen voraussetzen

Auftragsfristen müssen nach einem IPC-Neustart und bei geräteübergreifender Bearbeitung weiterhin nach denselben zeitlichen Grenzen bewertet werden. Wir setzen deshalb eine gemeinsame lokale Zeitbasis über einen lokalen Zeitdienst voraus. Gespeicherte Aufträge werden nach einem Neustart erst fortgesetzt, wenn die Zeitbasis plausibel ist. Erkannte erhebliche Zeitfehler sperren den betroffenen IPC für neue Aufträge; ursprüngliche Fristen werden nicht neu gestartet. Diese Entscheidung wurde in Q36 bestätigt.

Wir nehmen die lokale Zeitversorgung als Betriebsvoraussetzung in Kauf, um bei unzuverlässiger Zeit keine vermeintlich gültigen Restfristen zu verwenden. Die Lösung bleibt ohne Internet betreibbar. Kriterien für Zeitplausibilität und zulässige Abweichungen werden im technischen Entwurf festgelegt und auf den Zielgeräten geprüft; eine harte Echtzeitgarantie folgt daraus nicht.
