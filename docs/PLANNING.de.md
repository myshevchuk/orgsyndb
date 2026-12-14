# Die Produktionsplanung verstehen

Die Prognose hilft Ihnen zu entscheiden, wann Sie Gebinde aus Bulk
abfüllen, wann Sie eine Synthese beginnen und wie viel sie liefern muss.
Bulk ist das Material in offenen Gefäßen mit der Substanz des Artikels,
einschließlich Kolben. Ein Gefäß enthält eine gewogene Menge einer Charge.
Eine Charge erfasst Material aus einer Herstellung oder einem Einkauf.
Ein Gefäß ist offen, wenn es eine Menge über null enthält. Die Prognose
ersetzt eine persönliche Einschätzung der Dringlichkeit durch dieselbe
Berechnung für alle. Bestand, Bedarf, Synthesedauer und die Annahmen hinter
dem Ergebnis bleiben sichtbar.

Die englische Fassung ist [PLANNING.md](PLANNING.md).

## Die Zahlen hinter einer Priorität finden

Wählen Sie unter **Labor** den Menüpunkt **Aufträge**. Die Auftragsliste
öffnet sich auf dem gleichnamigen Reiter. Für die Planungsliste wechseln
Sie zum Reiter **Bedarf**.

Die Planungsliste zeigt Artikel mit hoher oder mittlerer Priorität und
Artikel, bei denen eine Maßnahme ansteht. Der kleinste **Spielraum** steht
zuerst: Das ist die Zeit, die bis zum nötigen Beginn einer neuen Synthese
bleibt. Kreuzen Sie **Alle Artikel** an, um jeden Artikel mit einer
Prognose zu sehen. Klicken Sie in die Zeile eines Artikels oder wechseln
Sie mit den Pfeiltasten, um neben der Liste seine **Gebinde & Bedarf** und
**Planungsdetails** zu sehen. Die Auswahl **Anzeigen** schränkt die Liste
auf **Priorität hoch**, **Mit Maßnahme** oder **Verspätet** ein; **Alle**
zeigt wieder jede Zeile. Klicken Sie auf eine Spaltenüberschrift, um nach
dieser Spalte zu sortieren, und erneut, um die Reihenfolge umzukehren.

Ein *Artikel* fasst alle Gebindegrößen mit derselben Artikelnummer
zusammen. Jede Größe hat ihren eigenen Bestand und Bedarf. Folgen Sie
einer Gebindegröße zur Bestandsseite und dort zum Abschnitt **Prognose**,
um die Berechnungsgrundlage zu sehen. Auch die Auftragsseite zeigt die
Prognose für das Produkt des Auftrags.

Der Kasten **Planungsparameter** unter der Liste nennt die aktuell
geltenden Parameter; er ist beim Öffnen der Seite geschlossen. Die
Vorgabewerte in dieser Anleitung gelten, solange das Personal sie nicht
geändert hat.

## Wie die Anwendung den Bedarf schätzt

Die Prognose verwendet die im Bestand erfassten Lieferungen als Verbrauch.
Sie betrachtet standardmäßig die letzten zwölf vollständigen Quartale.
Ein Quartal umfasst drei Monate. Quartale vor den ersten erfassten Daten
bleiben außen vor. Das aktuelle, unvollständige Quartal geht nicht in die
Bedarfsschätzung ein.

Die Anwendung wählt zwischen zwei *Bedarfsmodellen*: zwei Arten zu
beschreiben, wie viele Gebinde künftige Lieferungen benötigen können.

### Wenn genügend Bedarfsfälle vorliegen

Das **Bedarfsfallmodell** zählt alle Lieferungen einer Gebindegröße am
selben Tag an denselben Empfänger als einen Bedarfsfall. Eigener Bedarf
zählt je Größe und Tag als ein Bedarfsfall. Jeder historische Lieferschein
zählt je Größe als ein Bedarfsfall am Datum des Lieferscheins. Die Größe
eines Bedarfsfalls ist die Anzahl der gelieferten Gebinde. Das Modell
braucht standardmäßig mindestens sechs Bedarfsfälle. Diese müssen im
betrachteten Zeitraum liegen, in Quartalen nach dem letzten Quartal mit
einer manuell eingetragenen Verbrauchssumme.
Ohne eingetragene Summe steht der ganze betrachtete Zeitraum zur Verfügung.

Die Berechnung verwendet die Häufigkeit und die bisherigen Größen der
Bedarfsfälle. Sie vergleicht deren Häufigkeit im verfügbaren Zeitraum
mit der in dessen letzten vier Quartalen und nimmt den höheren Wert. Bei
weniger als vier Quartalen verwendet sie alle verfügbaren Quartale. So
geht ein zuletzt gestiegener Bedarf ein, ohne darauf zu warten, dass die
älteren Daten aufholen.

Das Modell nimmt an, dass künftige Bedarfsfälle unabhängig voneinander mit
dieser Häufigkeit eintreten. Für jeden Bedarfsfall nimmt es eine zufällig
aus den bisherigen Bedarfsfällen gezogene Größe an. Die Anwendung berechnet die
Wahrscheinlichkeit, dass der Bestand ihren gesamten Bedarf deckt. Für
diese Annahmen ist die Wahrscheinlichkeitsberechnung exakt.

Auf der Seite bedeutet **λ** Bedarfsfälle je Tag. Der **Median** ist
die mittlere Größe, wenn Sie die bisherigen Bedarfsfälle nach Größe
sortieren, oder der Mittelwert der beiden mittleren Größen. Die Seite
nennt außerdem die Zahl der Bedarfsfälle und die größte Anzahl Gebinde
in einem Bedarfsfall.

Sie können dem Modell mehr Historie geben, indem Sie alte
Papierlieferscheine mit **Historischer Lieferschein** auf der Seite
**Wartung** unter **Einstellungen** erfassen. Diese historischen
Lieferscheine gehen in den Bedarf ein, ohne den heutigen Bestand zu ändern.

### Wenn zu wenige Bedarfsfälle vorliegen

Das **Quartalsmodell** verwendet stattdessen die Verbrauchssummen je
Quartal. Es vergleicht den Durchschnitt des betrachteten Zeitraums mit
dem der letzten vier Quartale und nimmt den höheren Wert. Es
berücksichtigt auch, wie stark die Quartalssummen schwanken.

Auf der Seite ist **m** die durchschnittliche Zahl von Gebinden je Quartal,
die die Prognose verwendet. **v** misst die Schwankung zwischen den
Quartalen. Die Berechnung setzt v mindestens so hoch wie m an. Gleiche
bisherige Quartalssummen führen dadurch nicht dazu, dass die Prognose
einen vollkommen gleichmäßigen Bedarf annimmt.

Zahlen aus diesem Modell tragen die Kennzeichnung **grob**. Quartalssummen
sagen der Anwendung nicht, wann einzelne Bedarfsfälle eintraten oder
wie groß sie waren. Die angegebene Sicherheit dieser Näherung gilt daher nur
annähernd. Verwendet eine Größe dieses Modell, ist auch die Prognose des
Artikels als grob gekennzeichnet.

Für einen Eintrag ohne Verbrauch im betrachteten Zeitraum gibt es keine
Prognose. Seine Seite zeigt **Kein Verbrauch, keine Prognose.** Fehlende
Historie belegt nicht, dass der Bestand unbegrenzt reicht.

**Bedarf/Jahr** zeigt den vom Modell erwarteten Jahresverbrauch in
Gebinden, getrennt für jede Größe.

## Reichweite als Zeit bei einer gewählten Sicherheit lesen

Die **Reichweite** gibt an, wie viele Tage der Bestand den vorhergesagten
Bedarf bei der gewählten **Sicherheit** deckt. Die Vorgabe ist 95 %: Unter
den Annahmen des Modells deckt der Bestand den Bedarf dieses Zeitraums
mit mindestens 95 % Wahrscheinlichkeit. Eine höhere Sicherheit verlangt
für denselben Zeitraum mehr Bestand und verkürzt die Reichweite des
vorhandenen Bestands.

Große, gelegentliche Bedarfsfälle sind dabei entscheidend. Angenommen,
etwa einmal pro Quartal werden bei einem Bedarfsfall zehn Gebinde
benötigt, und Sie haben neun. Den nächsten Bedarfsfall können Sie nicht
decken. Bei 95 % Sicherheit ergibt das Bedarfsfallmodell eine Reichweite
von **4 Tagen**. Eine grobe Berechnung aus den Quartalssummen derselben
Historie ergibt **47 Tage**. Der durchschnittliche Verbrauch allein
verbirgt das Risiko eines einzelnen großen Bedarfsfalls.

Im Bedarfsfallmodell kann selbst ein Bestand von null eine kurze positive
Reichweite haben. Das ist der Zeitraum, in dem mit der gewählten Sicherheit
kein Bedarfsfall eintritt. Es bedeutet nicht, dass Gebinde vorhanden sind;
der Bestand bleibt als aufgebraucht gekennzeichnet.

### Mehrere Größen teilen sich einen Bulk-Vorrat

Die **Reichweite des Bestands** verwendet nur die abgefüllten Gebinde
dieser Größe. Die Reichweite des Artikels berücksichtigt auch nutzbares
Bulk.

Eine Synthese ergänzt das Bulk des Artikels, das allen Größen zur
Verfügung steht. Die Berechnung verwendet zuerst die abgefüllten Gebinde
jeder Größe. Dann ermittelt sie, wie das gemeinsame Bulk die fehlenden
Gebinde decken kann, damit jede Größe für denselben Zeitraum reicht. Das
Bulk zählt dabei einmal.

Damit alle Größen zusammen bei 95 % gedeckt sind, verwendet die Berechnung
für jede Größe mit Bedarf eine höhere Sicherheit. Bei zwei Größen sind es
**97,5 % je Größe**. Allgemein verteilt sie das zugelassene Risiko von 5 %
auf die Größen. Deshalb kann sich die Sicherheit einer Größe in der
Artikelberechnung von ihrer Sicherheit unter Reichweite des Bestands
unterscheiden.

### Warum nutzbares Bulk kleiner als die erfasste Menge ist

**Nutzbares Bulk** berücksichtigt, dass Sie ganze Gebinde aus getrennten
Gefäßen abfüllen. Von der Menge in jedem offenen Gefäß zieht die Berechnung
die größte umrechenbare Gebindegröße des Artikels mit Bedarf ab. Ein Gefäß
mit weniger Inhalt trägt null bei. Die Berechnung rundet auch den
Fehlbedarf auf ganze Gebinde auf.

Bei Größen von 10 mg und 20 mg und einem Gefäß mit 360 mg zählt die
Prognose zum Beispiel **340 mg** als nutzbares Bulk. Ohne abgefüllte
Gebinde und bei einem Quartalsbedarf von neun Gebinden je Größe in jedem
von zwölf Quartalen beträgt die Reichweite des Artikels bei der
vorgegebenen Sicherheit **62 Tage**. Würde jede Größe den ganzen Gefäßinhalt
erhalten, würde dasselbe Material doppelt zählen.

Zwei Gefäße mit je 6 mg können kein Gebinde von 10 mg füllen, auch wenn
sie Material derselben Charge enthalten. Ihre zusammen 12 mg zählen als
**null nutzbares Bulk**.

Für die Umrechnung zwischen mg und µmol braucht die Anwendung die molare
Masse der Verbindung. Lässt sich die Menge in einem Gefäß nicht umrechnen,
lässt die Planung sie beim nutzbaren Bulk weg und bietet **Bulk prüfen**
an. Eine nicht umrechenbare Gebindegröße ist auf ihre eigenen abgefüllten
Gebinde angewiesen und kann die Reichweite des Artikels begrenzen.

## Ermitteln, wann die Synthese beginnen muss

Die **Synthesedauer** ist die längste Dauer der letzten drei
abgeschlossenen Synthesen des Artikels. Verworfene Aufträge zählen nicht.
Bis drei abgeschlossene Synthesen vorliegen, berücksichtigt die Berechnung
auch die Vorgabe von 21 Tagen. Eine abgeschlossene Synthese mit zehn Tagen
ergibt daher weiterhin eine Schätzung von 21 Tagen; eine längere erfasste
Synthese kann sie erhöhen.

Der **Puffer** ist die Zeit zwischen dem Ende der Synthese und der
Lieferbereitschaft des Produkts. Er berücksichtigt die Qualitätskontrolle
(QC), das Abfüllen und Unvorhergesehenes. Die Vorgabe ist 28 Tage.

Die Berechnung zieht beide Zeiten von der Reichweite ab:

**Spielraum = Reichweite − Puffer − Synthesedauer.**

Der Spielraum gibt an, wie viele Tage bis zum nötigen Beginn einer neuen
Synthese bleiben. **Spätester Start** ist heute plus dieser Spielraum. Bei
negativem Spielraum liegt der späteste Start in der Vergangenheit: Ein
Beginn heute ließe unter den Annahmen der Prognose bereits zu wenig Zeit.

Die Priorität folgt aus dem Spielraum. Mit den Vorgabewerten gilt:

| Spielraum | Priorität |
| --- | --- |
| Weniger als 14 Tage, einschließlich negativer Werte | hoch |
| Mindestens 14 Tage, weniger als 56 Tage | mittel |
| Mindestens 56 Tage | niedrig |

Ein Artikel mit zehn Gebinden zu 1 mg, ohne Bulk und mit einem
Quartalsverbrauch von neun Gebinden in jedem von zwölf Quartalen hat
beispielsweise eine angezeigte Reichweite von 60 Tagen. Mit vorgegebener
Synthesedauer und Puffer beträgt sein Spielraum 11 Tage; seine Priorität
ist hoch.

Die Anzeige rundet Reichweite und Spielraum auf ganze Tage ab. Auch der
späteste Start verwendet den abgerundeten Spielraum. Für die
Prioritätsgrenzen zählen die Werte vor der Rundung.

## Prüfen, ob ein laufender Auftrag rechtzeitig fertig wird

Die Priorität des Artikels beantwortet, wie dringend eine **neue
Synthese** nötig ist. Sie verwendet weiterhin die volle Synthesedauer,
auch wenn bereits Arbeit läuft. Die Planungsliste zeigt daneben geplante
und laufende Aufträge, die **Planungsdetails** des gewählten Artikels ihr
voraussichtliches Ende.

Der eigene Spielraum eines Auftrags beantwortet, ob **dieser Auftrag** das
Produkt rechtzeitig bereitstellen kann. Ein geplanter Auftrag braucht die
volle Synthesedauer. Ein laufender Auftrag braucht nur die geschätzte
Synthesedauer abzüglich der Tage seit seinem Beginn, mindestens null. Sein
voraussichtliches Ende ist heute plus diese Restzeit.

Der Spielraum des Auftrags ist Reichweite minus Puffer minus seine Restzeit.
Im Beispiel oben hat eine vor 14 Tagen begonnene Synthese einen eigenen
Spielraum von **25 Tagen** und eine berechnete mittlere Priorität. Der
Artikel behält die hohe Priorität. Die beiden Prioritäten beantworten
unterschiedliche Fragen.

Wenn sich für einen Auftrag ein eigener Spielraum berechnen lässt, zeigt
die Auftragsseite ihn unabhängig von der Priorität. Bei einem Spielraum
unter null kennzeichnet sie den Auftrag als **verspätet**. Die geschätzte
Restarbeit und der Puffer passen dann nicht mehr in die Reichweite.

Sie entscheiden, wie dringend ein Auftrag ist. Dabei können Sie auch
Informationen aus anderen Quellen berücksichtigen. Die Prognose schlägt
eine Priorität vor. Wählen Sie unter **Priorität** den Wert **hoch**,
**mittel** oder **niedrig**, um die Priorität des Auftrags festzulegen.
Ihre Wahl hat Vorrang vor der Prognose und ist als **manuell**
gekennzeichnet.

Die Vorgabe **automatisch** übernimmt bei geplanten und laufenden
Aufträgen mit passender Prognose deren Priorität. Sie ist als
**berechnet** gekennzeichnet. Wenn Sie darauf zeigen, sehen Sie den
Spielraum in Tagen. Gibt es keine berechnete Priorität, zeigt
**automatisch** den Wert **mittel** mit der Kennzeichnung **Standard**.
Das gilt auch für abgeschlossene und verworfene Aufträge.

Die Anwendung zeigt auf den Laborseiten dieselbe Priorität an und
verwendet sie zum Sortieren und Filtern der Aufträge. Die Admin-Oberfläche
zeigt die eingetragene Priorität und filtert danach. Bei **automatisch**
steht dort `–`.

Ein Auftrag passt zum Artikel seiner Substanz, sofern die Substanz einen
Artikel hat. Er passt damit zu höchstens einem Artikel. Ein Artikel ohne
Artikelnummer hat keinen Verbrauch und keine Prognose. Aufträge, die zu
ihm passen, zeigen bei **automatisch** den Wert **mittel** mit der
Kennzeichnung **Standard**.

## Die nächste Maßnahme wählen

Die Spalte **Maßnahmen** bietet die Aktionen an, deren Bedingungen
zutreffen:

| Maßnahme | Warum sie erscheint und was sie öffnet |
| --- | --- |
| **Abfüllen** mit einer Größe | Die abgefüllten Gebinde dieser Größe reichen kürzer als der Puffer, und ein offenes Gefäß reicht für mindestens ein Gebinde. Öffnen Sie das Abfüllformular für diese Größe und wählen Sie ein offenes Gefäß derselben Substanz. |
| **Bulk prüfen** | Die Menge in einem offenen Gefäß lässt sich wegen fehlender molarer Masse nicht umrechnen. Öffnen Sie die Gefäßliste und prüfen Sie die Menge. Sie könnte ausreichen, um eine Synthese zu vermeiden. |
| **Synthese planen** | Die Priorität ist hoch oder mittel, kein passender Auftrag ist geplant oder läuft, und die Mengen in allen offenen Gefäßen der Substanz des Artikels lassen sich umrechnen. Öffnen Sie einen neuen Auftrag mit ausgefüllter Substanz sowie Syntheseweg und vorgeschlagener Anfangsstufe, wenn ein Syntheseweg diese Substanz herstellt. |

Ein *Syntheseweg* ist eine geordnete Folge von Stufen. Für jeden
Syntheseweg, der die Substanz des Artikels herstellt und
nicht zurückgezogen ist, heißt die Maßnahme **Synthese planen über
&lt;ID&gt;**. Die Maßnahmen erscheinen nach Syntheseweg-ID sortiert. Wenn
kein Syntheseweg die Substanz herstellt, bleibt es bei **Synthese planen**;
dann ist nur die Substanz ausgefüllt.

Um Arbeit zu überspringen, deren Produkt bereits vorrätig ist, können
Sie bei Stufe 1 oder bei jeder Stufe beginnen, für die das
*Zwischenprodukt* der vorangehenden Stufe in einem offenen Gefäß
vorliegt. Das Zwischenprodukt ist das erste Produkt einer Stufe, das die
nächste Stufe als Substrat einsetzt. Jedes offene Gefäß zählt, auch ein
Kolben oder ein Gefäß einer gekauften Charge. Die Planung schlägt die
letzte der wählbaren Stufen vor. Ist keines dieser Zwischenprodukte
vorrätig, schlägt sie Stufe 1 vor. Bei einer späteren Stufe ergänzt die
Maßnahme **ab Stufe &lt;k&gt;, &lt;name&gt; vorrätig** und nennt damit das
Zwischenprodukt.

Die Planung reserviert nichts und prüft nicht, ob die Menge im Gefäß
ausreicht. Prüfen Sie die Menge und bestätigen oder ändern Sie
**Beginn ab Stufe** im Auftragsformular. Beim Speichern prüft das Formular
den Bestand erneut. Der Syntheseweg des Auftrags muss dessen Substanz
herstellen. Der Auftrag beginnt bei der gewählten Stufe. Das Überspringen
von Stufen verkürzt die Synthesedauer der Prognose nicht.

Synthese planen ist ein Link, wenn Sie angemeldet sind, sonst reiner Text.
Nach dem Speichern erscheint der neue Auftrag beim Artikel. Solange der
Auftrag geplant ist oder läuft, entfällt diese Maßnahme.

### Wie viel eine neue Synthese liefern muss

**Neue Synthese** in der Prognose des Bestandseintrags nennt die zusätzliche
Materialmenge, die diesen Zeitraum decken muss:

**Synthesedauer + Puffer + Zielreichweite.**

Die Zielreichweite beträgt standardmäßig 365 Tage. Die Berechnung
verwendet dieselbe Sicherheit je Größe wie die Reichweite des Artikels.
Sie zieht vorhandene abgefüllte Gebinde und nutzbares Bulk ab und rundet
die fehlende Materialmenge auf ganze mg oder µmol auf. Eine Menge in µmol
erscheint zusätzlich in mg. Lässt sich eine Größe nicht umrechnen, erscheint
ihre fehlende Menge als Anzahl ihrer eigenen Gebinde.

Jede Stufe beginnt mit einem **Ansatz**. Melden Sie sich an, solange der
Auftrag geplant ist oder läuft, und wählen Sie **Charge erfassen** bei
dem Ansatz, der das Material hergestellt hat. Tragen Sie die Chargennummer
und die Ausbeute ein. Wenn der Ansatz einen Laborjournaleintrag nennt,
übernimmt ihn die Charge. Die Auftragsseite und die Chargenseite verlinken
aufeinander. Um den Auftrag erfolgreich abzuschließen, erfassen Sie
mindestens eine Charge der Substanz des Auftrags aus einem Ansatz, der
nicht fehlgeschlagen ist.

Wenn Sie einen Ort angeben, kommt die Ausbeute direkt in ein gelagertes
Gefäß. Ohne Ortsangabe kommt sie in einen Kolben. Sie können Gebinde aus
dem Kolben abfüllen oder Material mit **Umfüllen** in ein gelagertes
Gefäß derselben Charge überführen. Die Einstellung
`flask_remainder_percent` legt die Grenze für jeden Kolben als Prozentsatz
seiner Anfangsmenge fest. Die Anwendung verweigert den Abschluss, solange
der Rest in einem Kolben über seiner Grenze liegt. Beim Abschluss bucht
die Anwendung alle Reste aus, die höchstens so groß sind wie die jeweilige
Grenze.

## Den Lieferrhythmus lesen

Der **Lieferrhythmus** des Bestandseintrags zeigt die letzte Lieferung und
die Zahl der Bedarfsfälle in den letzten 365 Tagen. Mit mindestens drei
Bedarfsfällen in den letzten 730 Tagen zeigt er auch das **Übliche
Intervall**. Das ist der Median der Abstände zwischen aufeinanderfolgenden
Bedarfsfällen, auf ganze Tage gerundet.

**Nächste Lieferung erwartet** addiert dieses Intervall zum Datum der
letzten Lieferung. Es beschreibt den erfassten Rhythmus und sagt keinen
nächsten Bedarfsfall eines bestimmten Kunden vorher. Stornierte Lieferungen
und stornierte nachgetragene Lieferscheine zählen nicht.

## Wer die Annahmen ändert

Personal mit Zugang zur Verwaltung ändert einen gemeinsamen Datensatz
**Planungsparameter** unter `/admin/planning/parameters/`. Seine
Änderungshistorie hält Änderungen der Annahmen fest. Die Planungsseite
zeigt die verwendeten Werte. Ohne gespeicherten Datensatz gelten die
Vorgabewerte.

| Parameter | Vorgabe | Erlaubte Werte |
| --- | --- | --- |
| Sicherheit | 95 % | 50–99,9 % |
| Puffer in Tagen | 28 | 0–365 |
| Synthesedauer ohne Historie in Tagen | 21 | 1–730 |
| Historie in Quartalen | 12 | 4–40 |
| Mindestzahl der Bedarfsfälle | 6 | 3–100 |
| Hohe Priorität unter Tagen Spielraum | 14 | Mindestens 0; unter der Grenze für mittel |
| Mittlere Priorität unter Tagen Spielraum | 56 | Über der Grenze für hoch |
| Zielreichweite in Tagen | 365 | 30–1095 |

## Was die Prognose nicht sagen kann

Die Prognose hängt von der eingetragenen Historie ab. Das Bedarfsfallmodell
nimmt unabhängige Bedarfsfälle mit gleichbleibender Häufigkeit an. Ein
Trend zeigt sich nur durch den Vergleich mit der jüngeren Häufigkeit.
Keines der Modelle berücksichtigt Jahreszeiten oder sagt Bedarfsfälle
einzelner Kunden vorher.

Bei wenigen Bedarfsfällen geben deren bisherige Größen nur ein
begrenztes Bild künftiger Größen. Das Quartalsmodell bleibt grob. Die
gemeinsame Absicherung mehrerer Größen kann die Schätzung großzügig
machen, besonders bei vielen Größen und großen, gelegentlichen Bedarfsfällen.
Auch die zuerst erfassten Synthesedauern können ungewöhnlich sein; die
Vorgabe zählt weiter mit, bis drei abgeschlossene Synthesen vorliegen.

Die Prognose plant weder Personen noch Geräte ein und verschickt keine
Benachrichtigungen. Sie lässt die bestehenden Bestandsstufen unverändert.
Entscheiden Sie anhand der Zahlen und ihrer Grundlage, was Ihre
Aufmerksamkeit braucht; eine angezeigte Sicherheit hängt von den Annahmen
des Modells und der Qualität der erfassten Daten ab.
