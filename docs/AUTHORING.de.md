# Eine Vorschrift in Markdown schreiben

Diese Anleitung führt Sie von der Vorlage bis zur geprüften Vorschrift. Die
Vorschriften liegen in einer *Sammlung*, einem eigenen Projektordner, aus
dem das Programm OrgSynDB die Website erzeugt. Sie brauchen dafür weder
Git noch Org, TOML oder Hugo zu kennen.

Markdown ist ein Textformat, das Zeichen wie `##` für Überschriften
verwendet. TOML ist der kleine Datenblock am Anfang jeder Vorschrift. Hugo
ist das Programm, das aus den Vorschriftendateien die Website macht. Sie
können dieser Anleitung folgen, ohne eines davon direkt zu benutzen.

Die Website ist auf Deutsch, sofern die oder der Verantwortliche sie nicht
auf Englisch umgestellt hat, und zeigt Vorschriften in jeder Sprache.
Diese Anleitung beschreibt, wie Sie eine Vorschrift auf Deutsch schreiben
(Abschnitte 1 bis 6) und wie Sie eine englische Vorschrift übersetzen
(Abschnitt 7). Abschnitt 8 erklärt, wie Sie mehrere Vorschriften zu einem
Syntheseweg verbinden.

Genaue Schreibweisen, erlaubte Werte und Feldregeln stehen in der
[Schema-Referenz](SCHEMA.de.md). Diese Anleitung erklärt die Arbeit der
Reihe nach, statt die Referenz zu wiederholen. Die englische Fassung ist
[AUTHORING.md](AUTHORING.md).

## 1. Eine Vorschriftendatei bekommen

Wenn Sie in Emacs schreiben, vervollständigt das Paket `orgsyndb` die
Schlüssel und Werte im Datenblock am Anfang der Datei. Es zeigt Probleme
beim Schreiben und nach dem Speichern, hält die Änderungszeit aktuell und
öffnet eine Vorschau der Seite. Die Installation erklärt die README der
Anwendung im Abschnitt „Edit in Emacs“.

Die Vorlage für deutsche Vorschriften ist
[`templates/procedure.de.md`](../templates/procedure.de.md).

Am einfachsten bitten Sie die Verantwortliche oder den Verantwortlichen der
Sammlung, Ihre Datei so anzulegen:

```sh
orgsyndb new --md --lang de "Produktname"
```

Der Befehl wird im Ordner der Sammlung ausgeführt. Er legt eine Datei wie
`md/procedures/OSDB-0003-produktname.de.md` an und trägt die zugeteilte
Vorschriftennummer, den Seitennamen, den Titel und beide Zeitangaben
ein. Umlaute und ß im Titel werden im Dateinamen ausgeschrieben: aus
„Größe“ wird `groesse`.

Ist `registry` in der `orgsyndb.toml` der Sammlung eine HTTP- oder
HTTPS-Adresse, teilt die Laboranwendung die Nummer zu. Sie brauchen einen
persönlichen Zugangsschlüssel: einen geheimen Wert, mit dem der Befehl eine
Nummer für Ihr Konto anfordert. Melden Sie sich in der Laboranwendung an
und wählen Sie **Zugangsschlüssel** neben Ihren Initialen oder öffnen Sie
`/lab/accounts/tokens/`. Tragen Sie unter **Name** einen Namen ein und wählen
Sie **Anlegen**. Kopieren Sie den Schlüssel sofort; er wird nur einmal
angezeigt.

Schreiben Sie ihn auf dem Rechner, der den Befehl ausführt, in die erste
Zeile von `~/.config/orgsyndb/token`. Ist `XDG_CONFIG_HOME` gesetzt und
nicht leer, verwenden Sie stattdessen `$XDG_CONFIG_HOME/orgsyndb/token`.
Sie können auch `ORGSYNDB_TOKEN` in der Umgebung des Befehls setzen; ein
nicht leerer Wert hat Vorrang vor der Datei. Bewahren Sie den Schlüssel
außerhalb der Sammlung auf. Mit **Widerrufen** auf derselben Seite machen
Sie ihn unbrauchbar. Auch das Deaktivieren des Kontos setzt ihn außer Kraft.

Fehlt ein Schlüssel, meldet der Befehl `no access token`. Ist die Anwendung
nicht erreichbar oder lehnt sie die Anfrage ab, zeigt er Adresse und Grund.
In jedem Fall endet er mit Rückgabewert 1 und legt keine Datei an. Er wartet
bis zu 30 Sekunden; offline können Sie keine Nummer erhalten. Prüfen Sie
bei Status 401 Ihren Schlüssel und ob Ihr Konto aktiv ist. Bei Status 409 mit
`no import of the collection has been accepted yet, so its IDs are not known`
bitten Sie die verantwortliche Person, den ersten Import der Sammlung
annehmen zu lassen, und versuchen es danach erneut.

Ist das Register eine Datei oder fehlt die Einstellung `registry`, nimmt
der Befehl die nächste Nummer oberhalb der Nummern in Vorschriftenquellen,
Exporten und der gesamten verfügbaren Git-Geschichte. Gelöschte Nummern
werden nicht erneut vergeben. Fehlt die Geschichte oder enthält die Kopie
nur einen Teil davon (flacher Klon), warnt er: Ältere gelöschte Nummern
können dann unbemerkt bleiben.
`ORGSYNDB_REGISTRY` ändert nicht, woher `new` seine Nummer bekommt.

Wenn Sie die Vorlage selbst kopieren, bitten Sie zuerst die verantwortliche
Person, mit `orgsyndb new --md --lang de` ein Gerüst für diese Datei
anzulegen und Ihnen dessen `OSDB-NNNN`-Nummer zu geben. Ersetzen Sie
`OSDB-0000` in `id` und im Dateinamen und
`osdb-0000` in `slug` durch dieselbe Nummer in Kleinbuchstaben. Speichern
Sie die Datei nach diesem Muster:

```text
OSDB-NNNN-kurzer-name.de.md
```

Das `.de` vor der Endung kennzeichnet die Datei als deutsch. Eine Datei
ohne Sprachkürzel darf ebenfalls deutsch sein; dann tragen Sie im
Datenblock `language = "de"` ein. In `kurzer-name` stehen nur
Kleinbuchstaben,
Ziffern und einzelne Bindestriche. Wenn Sie die unveränderte Vorlage
zurückschicken, kann die oder der Verantwortliche die Ersetzungen auch für
Sie vornehmen.

## 2. Den Datenblock ausfüllen

Der Datenblock, *Front Matter* genannt, ist alles zwischen den beiden
`+++`-Zeilen. Lassen Sie beide `+++`-Zeilen stehen. Zeilen, die mit `#`
beginnen, sind Hinweise und erscheinen nicht auf der Website.

Ändern Sie jeweils den Wert nach dem Gleichheitszeichen. Die Namen vor dem
Gleichheitszeichen bleiben englisch. Text steht in doppelten
Anführungszeichen. Zahlen stehen ohne Anführungszeichen und mit
Dezimalpunkt, also `88.11`, nicht `88,11`. Listen stehen in eckigen
Klammern. Texteinträge stehen in doppelten Anführungszeichen;
Produkteinträge stehen in geschweiften Klammern, wie unten gezeigt.

Die Vorlage beschreibt eine **Einzelvorschrift**, also einen einzelnen
Ansatz. Für eine gemeinsame Methode mit mehreren Substraten verwenden Sie
stattdessen eine **allgemeine Vorschrift**, wie unten erklärt.

Füllen Sie diese Pflichtfelder aus:

- `id` und `slug`: die Werte von `new` stehen lassen oder die Nummer
  verwenden, die Sie bekommen haben.
- `title`: der Produktname oder die allgemeine Methode als Seitentitel.
- `date`: wann die Vorschrift zuerst geschrieben wurde.
- `lastmod`: wann die Vorschrift zuletzt geändert wurde. Nach jeder
  späteren Änderung aktualisieren.
- `authors`: die Benutzernamen der Laborkonten aller, die die Vorschrift
  geschrieben haben, jeden genau einmal, zum Beispiel
  `authors = ["klehmann", "aschmidt"]`. Jedes Konto muss im
  Register-Snapshot der Sammlung stehen. Das ist die gespeicherte Kopie
  des Laborregisters. Das Konto darf inaktiv sein. Ersetzen Sie das
  `a.example` der Vorlage vor der Prüfung durch Ihren Benutzernamen.
- `status`: ob die Vorschrift ein Entwurf (`"draft"`), geprüft
  (`"checked"`) oder zurückgezogen (`"retired"`) ist. Der Wert bleibt
  englisch; die deutsche Seite zeigt *Entwurf*, *Geprüft* oder
  *Zurückgezogen*.
- `reaction_types`: genau ein Kürzel aus dem Vokabular `reaction-types`
  des Laborregisters, etwa `"esterification"`. Ein Vokabular ist eine Liste
  erlaubter Begriffe. Bearbeiten Sie es in der Laboranwendung, um die
  erlaubten Reaktionstypen zu ändern. Die
  [Schema-Referenz](SCHEMA.de.md#reaktionstypen) erklärt die Werte und
  Meldungen und zeigt die Reaktionstypen des Beispielregisters mit deutschen
  Bezeichnungen.
- `tags`: nützliche Suchbegriffe in Kleinbuchstaben. Ersetzen Sie das
  `change-me` der Vorlage. Das Schlagwort `sample-data` setzt einen
  Warnhinweis auf die Seite und auf Ausdrucke; verwenden Sie es nie für
  eine echte Vorschrift.
- `scale`: wie viel Produkt die Vorschrift liefert, bei einer allgemeinen
  Vorschrift die typische Ansatzgröße, etwa `"2,5 mmol"`. Hier ist ein
  Dezimalkomma erlaubt, weil der Wert Text ist.
- `hazards`: kurze Beschreibungen der wichtigsten Gefahren.
- `products`: Pflicht bei einer Einzelvorschrift; bei einer allgemeinen
  Vorschrift verwenden Sie stattdessen `scope`, wie unten erklärt. Nennen Sie
  ein oder mehrere Verbindungsschlüssel, jeden mit seiner isolierten Ausbeute.
  Ein Schlüssel bezeichnet einen Stoff im Register der Laboranwendung. Der
  nächste Abschnitt erklärt, wie Sie den passenden Eintrag finden oder anlegen.

Die Vorlage enthält außerdem auskommentierte, optionale Felder für
Ausgangsstoffe (`substrates`), Prüfende, Literaturangaben und ein KI-Modell.
Löschen Sie das `#` am Zeilenanfang, wenn Sie ein Feld brauchen. Lassen Sie
die Zeile auskommentiert, wenn es nicht zutrifft. `checked_by` ist eine
freie Liste von Namen.

In Emacs bietet die Vervollständigung für `authors` die Benutzernamen der
Konten im Register an, jeweils mit dem Namen des Kontos als Zusatz. Für
`checked_by` bietet sie Namen an, die Vorschriften bereits unter diesem
Schlüssel verwenden; Sie können auch andere Namen eingeben.

Mit `notebook` benennen Sie den Eintrag im Papierjournal, aus dem die
Vorschrift stammt. Mit `project` ordnen Sie die Vorschrift einem Projekt zu.
Diese beiden optionalen *Journalfelder* sind in jeder Sammlung fest
eingebaut; deklarieren Sie sie nicht in `orgsyndb.toml`. Weitere Felder
kann Ihre Sammlung unter `[[fields.procedure]]` deklarieren, etwa
`working_time` und `inert_atmosphere` der Beispielsammlung.
Ergänzen Sie Werte als Zeilen `key = value` im Datenblock, vor jeder
Tabelle. Die Aspirin-Vorschrift der Beispielsammlung setzt nach `scale`:

```toml
notebook = "AE-1/2"
project = "first-year-practical"
working_time = 2.5
inert_atmosphere = false
```

Text und Auswahlschlüssel stehen in doppelten Anführungszeichen. Zahlen und
`true` oder `false` stehen ohne Anführungszeichen; Zahlen haben einen
Dezimalpunkt und keine Einheit. Eine Auswahl verwendet Schlüssel aus dem
benannten Vokabular des Registers; `multiple = true` verlangt eine nicht
leere Liste verschiedener Schlüssel. Ein Feld mit `required = true` muss
gesetzt sein, auch in einer allgemeinen Vorschrift. Bei `unique = true`
darf keine andere Vorschrift denselben Wert verwenden. In der
Beispielsammlung sind alle vier Felder optional.

Schreiben Sie einen Laborjournalverweis als `<code>/<number>`, etwa `AE-1/2`
für Eintrag 2 des Journals `AE-1`. Der Code besteht aus Großbuchstaben und
Ziffern, verbunden durch einzelne Bindestriche. Die Eintragsnummer liegt
zwischen 1 und 9999 und hat keine führende Null. Das genaue Muster lautet
`[A-Z0-9]+(-[A-Z0-9]+)*/[1-9][0-9]{0,3}`. Registrieren Sie das Journal vor der
Prüfung oder dem Import der Vorschrift in der Laboranwendung unter
`/lab/journal/`. Bei `unknown notebook` prüfen Sie den Code und ob der
Register-Snapshot der Sammlung das Journal aufführt. Keine andere Vorschrift
darf denselben Eintrag verwenden; Übersetzungen einer Vorschrift teilen ihn.
Der Inhalt des Eintrags bleibt auf Papier. Auf der Seite der Vorschrift
verweist der Eintrag auf die Seite des Journals in der Laboranwendung.

Setzen Sie `project` auf einen Schlüssel aus dem Vokabular `projects` des
Laborregisters, in der Beispielsammlung etwa `first-year-practical` unter
`teaching`. Verwenden Sie einen Schlüssel in Anführungszeichen, keine
Liste. Die Arbeitszeit steht in Stunden und muss mindestens null sein.
Das Feld `vocabulary` einer Auswahl benennt `chemical-classes`, `inventory-groups`,
`projects` oder `reaction-types`. Die
[Feldreferenz](SCHEMA.de.md#felddeklarationen-für-vorschriften) nennt die genauen
Regeln.

Benennen Sie Produkte und Ausgangsstoffe durch ihre Schlüssel im Register.
Die Aspirin-Vorschrift der Beispielsammlung verwendet zum Beispiel:

```toml
substrates = ["salicylic-acid", "acetic-anhydride"]
products = [{ compound = "acetylsalicylic-acid", yield_percent = 75 }]
```

Jedes Produkt erhält ein eigenes `compound` und `yield_percent` in
geschweiften Klammern. Trennen Sie mehrere Produkteinträge innerhalb der
eckigen Klammern durch Kommas. Ausbeuten sind Zahlen von 0 bis 100, ohne
Anführungszeichen oder `%`, mit Dezimalpunkt. Nennen Sie keinen Schlüssel
doppelt in einer Liste und kein Produkt auch als Ausgangsstoff.

Die Website verlinkt die Ausgangsstoffe auf ihre Stoffseiten im Labor. Sie
leitet **Vorstufen** aus anderen Vorschriften ab, die diese Verbindungen
herstellen, und **Verwendet in** aus Vorschriften, die von Ihren Produkten
ausgehen. Die Aspirin-Seite verlinkt zum Beispiel OSDB-0001, weil diese
Vorschrift `salicylic-acid` herstellt. Diese Vorschriftenlinks tragen Sie
nicht selbst ein.

Schreiben Sie `date` und `lastmod` ohne Anführungszeichen. Verwenden Sie
die Ortszeit Europe/Berlin und hängen Sie im Winter `+01:00`, im Sommer
`+02:00` an, wie in der Vorlage. Die
[Schema-Referenz](SCHEMA.de.md#felder-des-datenblocks) nennt das genaue
Format und jeden erlaubten Wert.

### Verbindungen finden oder anlegen

Das *Verbindungsregister* ist die Stoffliste der Laboranwendung. Alle
Vorschriften, die diese Stoffe herstellen oder verwenden, teilen sich die
Daten. Wählen Sie **Bestand › Substanzen** in der Laboranwendung oder
öffnen Sie `/lab/registry/` und suchen Sie zuerst nach einem vorhandenen
Stoff. Der Schlüssel bestimmt die Identität der Verbindung; die Website
vergleicht keine Strukturen, um doppelte Einträge zu erkennen.

Legen Sie Stoffe in der Laboranwendung an und bearbeiten Sie sie dort.
Verwenden Sie den Stoffschlüssel in `products` oder `substrates`, etwa
`ethyl-acetate`. Schlüssel bestehen aus Kleinbuchstaben und Ziffern mit
einzelnen Bindestrichen. Ersetzen Sie den Vorlagenschlüssel
`example-compound` durch den tatsächlich verwendeten Schlüssel. Ein neues
Vorschriftengerüst legt keinen Stoff an.

Die `orgsyndb.toml` der Sammlung benennt das Register unter `registry`:
die Adresse eines Snapshots der Laboranwendung, also einer gespeicherten
Kopie ihres Registers, etwa
`http://localhost:8000/lab/registry/snapshot.json`, oder den Pfad einer
Snapshot-Datei. Ein relativer Pfad beginnt im Ordner der Sammlung. Eine
nicht leere Umgebungsvariable `ORGSYNDB_REGISTRY` ersetzt diese Einstellung.
Bitten Sie die oder den Verantwortlichen, das Register einzutragen, wenn
die Sammlung keines benennt.

Namen und chemische Daten kommen vom Stoff in diesem Register: Summenformel,
Molmasse in g/mol, SMILES als Textschreibweise für Molekülstrukturen und
CAS-Registriernummer. Eine englische Website verwendet `name`, eine deutsche
`name_de`, falls vorhanden, sonst `name`. Artikelnummer, Kurzname,
Stoffklassen und Gruppe bleiben fest eingebaute Registerfelder. Die Website
zeigt Artikelnummer und Kurzname nach Verbindungslinks; Stoffklassen und
Gruppe sehen Sie in der Laboranwendung. Die
[Feldreferenz](SCHEMA.de.md#felddeklarationen-der-sammlung) nennt die
Einzelheiten.

Für das Strukturbild einer Verbindung öffnen Sie deren Eintrag im
Laborregister und wählen im Formular für einen neuen Stoff oder zum
Bearbeiten **Strukturformel (Molfile)**. Laden Sie eine Molfile-Datei hoch,
eine Textdatei, die die Molekülstruktur und ihre Zeichnungskoordinaten
beschreibt. Die Datei muss UTF-8-Text sein und darf höchstens 1 MB
(1.000.000 Bytes) groß sein. RDKit, das Chemie-Toolkit der Laboranwendung,
muss daraus ein Molekül mit mindestens einem Atom lesen können. Eine
ungültige Datei führt zu einem Fehler am Feld; das Formular speichert nichts.

Eine ausgewählte Datei ersetzt die vorhandene Molfile-Datei. Zum Entfernen
aktivieren Sie **Strukturformel entfernen** im Bearbeitungsformular. Das
Kästchen erscheint nur, wenn der Stoff eine Molfile-Datei hat. Ohne neue
Datei und ohne Häkchen bleibt die vorhandene Struktur erhalten. Eine Datei
auszuwählen und zugleich das Kästchen anzukreuzen ist ein Fehler. Beim
Speichern zeichnet die Laboranwendung die Struktur schwarz auf weiß und
zeigt sie auf der Stoffseite. Sie behält Koordinaten und Keilbindungen der
Datei bei; Koordinaten berechnet sie nur, wenn alle Atome im Ursprung liegen.
Summenformel, Molmasse und SMILES berechnet sie nicht aus der
Molfile-Datei. Ohne Molfile-Datei hat ein Stoff kein Strukturbild. Die
Website zeigt das Bild im dunklen Modus auf einer weißen Fläche.

Der Build übernimmt das SVG aus der Registerquelle. Verwendet die Sammlung
eine Snapshot-Datei, muss das SVG unter `substances/<key>/structure.svg`
in deren Verzeichnis liegen; ohne dieses Bild hat der Stoff auf der Website
kein Strukturbild. In `static/structures/` liegen nur Reaktionsschemata.
Bitten Sie die oder den Verantwortlichen, die Molfile-Datei hinzuzufügen,
wenn Sie das Laborregister nicht bearbeiten können.

Sie dürfen einen Ausgangsstoff registrieren, ohne dass eine Vorschrift ihn
herstellt. Auch eine Verbindung, die keine Vorschrift verwendet, ist
zulässig. Öffnen Sie die Stoffseite unter `/lab/registry/substances/<key>/`,
um die chemischen Daten, das Strukturbild, sofern vorhanden, und die Gebinde
anzusehen. **Hergestellt nach** listet Vorschriften mit Ausbeute, sofern
bekannt, und Status, sofern gesetzt; **Verwendet in** listet Vorschriften mit
Status, sofern gesetzt. Eine allgemeine Vorschrift steht unter **Hergestellt
nach** einmal je Eintrag, der die Verbindung herstellt, als
`<ID> <Titel> · Eintrag <n> · <Ausbeute> % · <Status>`, wenn Ausbeute und
Status bekannt sind. **Verwendet in** listet jede Vorschrift einmal. Beide
Listen sind nach Vorschriftennummer geordnet, die Einträge einer allgemeinen
Vorschrift nach ihrer Reihenfolge. **Synthesewege** folgt auf **Verwendet
in** und verlinkt die Wege, die diese Verbindung als Ziel nennen, mit ihrem
Titel und nach Synthesewegnummer geordnet. Jeder Abschnitt erscheint nur bei
passenden Einträgen. Das Labor lässt Vorschriften, Einträge und Synthesewege
weg, die ein angenommener Import aus der Sammlung entfernt hat.

**Herstellungswege** folgt auf **Synthesewege**, falls vorhanden. Der
Abschnitt erscheint nur, wenn ein Weg über eine Stufe hinausgeht: Eine
Vorschrift stellt einen Ausgangsstoff für eine weitere Stufe her. Der Baum
zeigt die Stufen zur Verbindung, darunter die Ausgangsstoffe jeder Stufe und
deren Herstellungsstufen, bis zu Verbindungen, die keine Vorschrift
herstellt. Unter einer Verbindung genügt eine der Stufen; unter einer Stufe
werden alle Ausgangsstoffe benötigt. Jede Stufe zeigt den Vorschriftenlink,
gegebenenfalls die Eintragsnummer, die Ausbeute, sofern bekannt, und den
Status, sofern gesetzt, wie unter **Hergestellt nach**. Die Stufen sind nach
Vorschriftennummer geordnet, die Einträge einer allgemeinen Vorschrift nach
ihrer Reihenfolge. Der Baum verwendet die im Labor geführten Vorschriften und
Einträge der Sammlung; durch einen angenommenen Import entfernte bleiben
ausgenommen. Entwürfe, geprüfte und zurückgezogene Vorschriften können alle
erscheinen. Ein Eintrag einer allgemeinen Vorschrift verwendet nur seine
eigenen Ausgangsstoffe. Jeder Ausgangsstoff verlinkt auf seine Stoffseite im
Labor.

Beginnt eine Stufe mit einer Verbindung, die auf demselben Ast bereits weiter
oben steht, entfällt sie; Kreise werden nicht verfolgt. Würden alle Stufen
zurückführen, erscheint die Verbindung ohne Stufen und muss anders beschafft
werden. Die Anzeige verwendet eine feste Tiefengrenze von 6 Stufen und ein
festes Budget von 200 Stufen pro Baum. Ein zu großer Baum wird bis zur
größten Tiefe gezeigt, die noch passt. Stellen mehr als 200 Stufen die
Verbindung direkt her, zeigt der Baum nur diese. Eine abgeschnittene
Verbindung trägt den Zusatz **weitere Stufen auf ihrer Seite**; folgen Sie
ihrem Link, um den Weg fortzusetzen. Die Laboranwendung zeichnet die
Herstellungswege aus den Vorschriften, die sie führt. Dafür tragen Sie nichts
zusätzlich in eine Vorschrift oder `orgsyndb.toml` ein.

### Eine allgemeine Vorschrift schreiben

Wenn eine Methode mehrere Substrate abdeckt, schreiben Sie sie einmal als
**allgemeine Vorschrift**. Erfassen Sie jede Anwendung der Methode in `scope`,
einer Liste von Einträgen mit Ausgangsstoffen, Produkten und Ausbeuten. Dieses
Feld macht die Vorschrift allgemein; ein Feld `kind` tragen Sie nicht ein.

Entfernen Sie `products` und `substrates` auf oberster Ebene aus der Vorlage.
Behalten Sie die übrigen Pflichtfelder, einschließlich `scale` für die typische
Ansatzgröße. Schreiben Sie im Datenblock ein Array von Tabellen in geschweiften
Klammern. Dieser Ausschnitt verwendet die drei Einträge der allgemeinen
Beispielvorschrift:

```toml
scale = "10 mmol"
scope = [
  { substrates = ["4-acetylbiphenyl"], time = "30 min", products = [{ compound = "1-biphenyl-4-yl-ethanol", yield_percent = 90 }] },
  { substrates = ["acetophenone"], time = "20 min", products = [{ compound = "1-phenylethanol", yield_percent = 85 }] },
  { substrates = ["4-bromoacetophenone"], scale = "5 mmol", time = "30 min", products = [{ compound = "1-4-bromophenyl-ethanol", yield_percent = 88 }] },
]
```

Jeder Eintrag braucht nicht leere `substrates` und `products`. Produkte
verwenden dieselben Felder `compound` und `yield_percent` wie oben. Die
Einträge sind in ihrer Reihenfolge ab 1 nummeriert. Nennen Sie innerhalb eines
Eintrags keinen Schlüssel doppelt und kein Produkt auch als Ausgangsstoff. Eine
Verbindung darf Ausgangsstoff in einem Eintrag und Produkt in einem anderen
sein. Zwei Einträge derselben Vorschrift dürfen nicht dieselben
Ausgangsstoffe und dieselben Produktverbindungen haben, auch nicht in anderer
Reihenfolge oder mit anderen Ausbeuten. So kann eine Synthesewegstufe anhand
der Verbindungen einen Eintrag auswählen.

Optional sind `scale`, `time`, `temperature` und `note` je Eintrag. Eine Zeit
besteht aus Zahl und `min`, `h` oder `d`, etwa `"30 min"`. Eine Temperatur ist
eine Zahl in °C ohne Anführungszeichen und Einheit, etwa `temperature = 80`.
`scale` folgt der üblichen Regel für Zahl und Einheit; `note` ist nicht leerer
Text. TOML-Zahlen behalten den Dezimalpunkt. Behalten Sie die acht
Textabschnitte und beschreiben Sie darin die gemeinsame Methode. Die
vollständige [Beispielvorschrift
OSDB-0009](../examples/demo/md/procedures/OSDB-0009-benzylic-alcohols.de.md)
reduziert drei Arylmethylketone mit Natriumborhydrid. Sie ist die neunte
Vorschrift der Sammlung und enthält Beispieldaten, keine experimentell
überprüften Ergebnisse.

Um die Gesamtreaktion zu zeigen, legen Sie ein SVG oder PNG unter
`static/structures/` ab und setzen dieses optionale Vorschriftenfeld:

```toml
scheme_image = "structures/aryl-ketone-reduction.svg"
```

Der Pfad beginnt mit `structures/`, enthält kein `..` und benennt eine
vorhandene `.svg`- oder `.png`-Datei unter `static/`. Jede Vorschrift darf
`scheme_image` verwenden; es ersetzt die Produktstrukturen im Titelblock. Ohne
dieses Feld zeigt eine allgemeine Vorschrift **Keine Strukturformel**.

### So erscheinen die Felder auf der Seite

Alle Verbindungslinks auf der Website öffnen die Stoffseite unter
`/lab/registry/substances/<key>/`. Diese Links funktionieren, wenn die
Website unter `/` und die Laboranwendung unter `/lab/` auf demselben Host
bereitstehen.

Der Titelblock zeigt über dem Titel die `id` und ein Statusabzeichen. Wenn
`status` den Wert `checked` hat und `checked_by` ausgefüllt ist, folgen die
Namen der Prüfenden auf das Abzeichen: **Geprüft von** und die Namen. Unter dem
Titel erscheinen `scale` als **Ansatzgröße** und die Produktausbeuten als
**Ausbeute**. Bei einer Einzelvorschrift mit einem Produkt steht nur die
Prozentzahl, bei mehreren für jedes Produkt die Prozentzahl mit dem
Verbindungsnamen, in der Reihenfolge von `products`. Darunter steht die
Schaltfläche **Drucken / Als PDF speichern**. Bei einer allgemeinen Vorschrift
nennt **Ansatzgröße** den typischen Wert auf oberster Ebene und **Ausbeute**
die Spanne aller Produkte aller Einträge, `<min>–<max> %`, bei gleichen
Ausbeuten nur eine Prozentzahl.

Ohne `scheme_image` zeigt eine Einzelvorschrift für jedes Produkt mit
Strukturbild eine Abbildung, in der Reihenfolge von `products`. Die Bilder
eröffnen den Kasten **Verbindung** (**Produkte** bei mehreren Produkten), den
ersten Kasten des Datenfelds, auf dem Bildschirm wie im Ausdruck. Fehlen sowohl
Schema als auch Produktbilder, erscheint der Platzhalter **Keine
Strukturformel**, der im Ausdruck fehlt. Eine Linie schließt den Titelblock auf
dem Bildschirm ab.

Das Datenfeld verlinkt die Produktnamen immer unter **Produkt** oder
**Produkte** auf ihre Stoffseiten im Labor, auch bei gleichem Namen wie im
Titel. Bei einem Produkt zeigt es außerdem Summenformel, Molmasse,
gegebenenfalls die CAS-Nummer und SMILES. Bei mehreren Produkten finden Sie
diese Daten auf den Stoffseiten im Labor. **Ausgangsstoffe** verlinkt die
Verbindungen aus `substrates`. Bei einer allgemeinen Vorschrift umfassen beide
Listen alle Einträge, jede Verbindung einmal in der Reihenfolge ihres ersten
Auftretens. Auch Vorstufen- und Folgelinks berücksichtigen alle Einträge. Es
folgen Reaktionstyp, Schlagwörter, Autoren, bei Entwürfen und zurückgezogenen
Vorschriften gegebenenfalls die Prüfenden unter **Geprüft von**, Journalfelder,
deklarierte Vorschriftenfelder, Erstellungs- und Änderungszeit sowie die Links
zu Vorstufen und Folgevorschriften. Wenn Ihre Vorschrift eine Stufe eines
Synthesewegs ist, folgt auf **Verwendet in** das Feld **Synthesewege** mit
verlinkten Titeln, nach Nummer geordnet. Ziffern der Summenformel erscheinen
tiefgestellt. Molmasse und Ausbeute erscheinen mit Dezimalkomma, mit `g/mol`
und Prozentzeichen; neben SMILES steht eine Schaltfläche **Kopieren**.
Reaktionstyp und Schlagwörter verlinken auf Seiten mit verwandten Vorschriften.
Unter **Autoren** verlinkt der Name jedes Kontos auf `/authors/<user name>/`,
zum Beispiel `/authors/klehmann/`. Die Website zeigt die Namen genau wie in den
Konten gespeichert, einschließlich der Groß- und Kleinschreibung. Das
Autorenverzeichnis, die Autorenseiten und der Filter **Autor** im Katalog
zeigen ebenfalls diese Namen. Das Datenfeld besteht aus bis zu drei Kästen:
**Verbindung** (die Produkte und ihre Daten), **Angaben** (Reaktionstyp bis
Änderungszeit) und **Synthesekontext** (Ausgangsstoffe, Vorstufen, Verwendungen
und Synthesewege; nur wenn es davon etwas gibt). Jeder der acht Abschnitte des
Textes folgt in einem eigenen Kasten. Auf einem breiten Bildschirm stehen die
Kästen des Datenfelds nebeneinander über dem Text, und **Anmerkungen** steht
neben **Durchführung** und **Aufarbeitung und Reinigung**, die darauf
verweisen; in einem schmalen Fenster und im Ausdruck folgen die Kästen in ihrer
Reihenfolge aufeinander.

Nach jedem Produkt- oder Ausgangsstofflink zeigt das Datenfeld
Artikelnummer und Kurzname des Stoffs, sofern vorhanden, in dieser
Reihenfolge.
Der Linktext bleibt der Verbindungsname. Nach einem Leerzeichen folgt ein
Zusatz in Klammern und gedeckter Farbe, in der Beispielsammlung etwa
**Essigsäureanhydrid (Ac2O)**. Die Werte stehen ohne Feldnamen,
durch `, ` getrennt.
Setzt eine Verbindung keinen dieser Werte, entfällt der Zusatz.
Die Vorschriftensuche findet diese Werte, weil das Datenfeld indexiert wird.
Die Ausbeutezeile, die Katalogansicht **Details**, Alternativtexte von Bildern
und Seitentitel tragen keinen Zusatz.

Das Datenfeld zeigt zuerst die gesetzten Journalfelder, dann die Felder
der Sammlung in Deklarationsreihenfolge, vor **Erstellt**, nach
**Geprüft von**, sofern diese Angabe erscheint. In der Beispielsammlung
sind das **Laborjournal**, **Projekt**, **Arbeitszeit** und **Schutzgas**.
Auswahlwerte verwenden die
Namen aus dem Vokabular, etwa **Lehre › Grundpraktikum**. Arbeitszeit erscheint
als `2,5 h`, Wahrheitswerte als **Ja** oder **Nein**. Die Katalogsuche findet
diese angezeigten Werte.

Bei einer allgemeinen Vorschrift steht **Anwendungsbereich** vor
**Zusammenfassung**, mit einer Zeile je Eintrag. **Eintrag**,
**Ausgangsstoffe**, **Produkte** und **Ausbeute** erscheinen immer.
**Ansatzgröße**, **Zeit**, **Temperatur** und **Anmerkung** erscheinen nur,
wenn mindestens ein Eintrag das Feld setzt; sonst bleibt die jeweilige Zelle
leer. Ausgangsstoffe und Produkte verlinken auf ihre Stoffseiten im Labor;
Produkte zeigen kleine Strukturbilder, wenn der Build ihre Bilder aus
der Registerquelle übernommen hat.
Die Verbindungslinks tragen dieselben Zusätze wie im Datenfeld.
Eintrag 1 von OSDB-0009 stellt denselben Alkohol wie OSDB-0005 her, sodass die
Stoffseite im Labor beide unter **Hergestellt nach** nennt.

## 3. Die Vorschrift schreiben

Schreiben Sie unterhalb der schließenden `+++`-Zeile. Behalten Sie diese
acht `##`-Überschriften in dieser Reihenfolge:

1. Zusammenfassung
2. Reagenzien
3. Durchführung
4. Aufarbeitung und Reinigung
5. Charakterisierung
6. Anmerkungen
7. Gefahren und Entsorgung
8. Literatur

Ersetzen Sie den Beispieltext und die Tabellenzeilen. Geben Sie Mengen,
Temperaturen, Zeiten, Beobachtungen, Aufarbeitung, Reinigung,
Charakterisierung und Sicherheitshinweise so an, dass man der Vorschrift
folgen kann. Schreiben Sie im Text Dezimalkommas: „2,76 g“. Steht unter
Literatur nichts, schreiben Sie `Keine.`

Damit Lesende vom Text zur passenden Anmerkung springen können, schreiben
Sie die Anmerkungen als nummerierte Liste im Abschnitt Anmerkungen.
Schreiben Sie den Verweis als normalen Text `(Anmerkung 2)`: das
ausgeschriebene Wort, ein Leerzeichen und die Nummer in Klammern. Die
Website verlinkt ihn, wenn die Anmerkung vorhanden ist. Andere Formen wie
`(Anmerkungen 2 und 3)`, `(Anmerkung 2a)` oder `siehe Anmerkung 2`
bleiben unverlinkt. In Codeblöcken und als Code ausgezeichnetem Text
entstehen keine Links.

Der [Stilratgeber für deutsche Vorschriften](STYLE.de.md) erklärt, wie der
Text formuliert wird. Verwenden Sie das
[Glossar zur organischen Synthese](GLOSSARY.de.md) für Fachbegriffe, feste
Wendungen und wiederverwendbare Sätze mit englischen Entsprechungen.

Behalten Sie die sechs Spalten der Reagenzientabelle in dieser
Reihenfolge: **Reagenz**, **CAS**, **M (g/mol)**, **Menge**, **mmol** und
**Äquiv.** Schreiben Sie `kat.` in **mmol** und **Äquiv.** eines
Katalysators. Eine breite Tabelle lässt sich auf dem Bildschirm in ihrem
eigenen Bereich seitlich verschieben und wird beim Drucken an das Papier
angepasst.

Zum Vergleich dient
[`OSDB-0002-aspirin.de.md`](../examples/demo/md/procedures/OSDB-0002-aspirin.de.md)
in der Beispielsammlung. Die Datei enthält Beispieldaten, keine
experimentell überprüfte Vorschrift.

## 4. Die Datei speichern oder schicken

Wenn Sie den Ordner der Sammlung haben, speichern Sie die fertige Datei
direkt in dessen `md/procedures/`, nicht in einem Unterordner.

Wenn Sie die Sammlung nicht haben, schicken Sie die `.md`-Datei an die
Verantwortliche oder den Verantwortlichen. Sagen Sie dazu, ob Sie eine
zugeteilte Vorschriftennummer verwendet oder die Nummer der Vorlage stehen
gelassen haben. Dann kann die Datei abgelegt, umbenannt und geprüft
werden. Schicken Sie neue Molfile-Dateien für Verbindungen und neue
Reaktionsschemata mit. Bitten Sie darum, fehlende Stoffe und ihre
Molfile-Dateien in der Laboranwendung anzulegen.

## 5. Die Datei prüfen

Ein Validator ist ein Programm, das die Datei auf bekannte Fehler prüft.
Ein Terminal ist ein Fenster, in das man Befehle eintippt. Wenn Sie die
Sammlung und das Programm OrgSynDB haben, öffnen Sie ein Terminal im
Ordner der Sammlung und führen Sie aus:

```sh
orgsyndb validate
```

Der Befehl liest das Register ein, exportiert die Org-Vorschriften der
Sammlung und prüft dann alle Vorschriften und die Synthesewege in
`md/sequences/` gegen das Register. Die Laboranwendung prüft die Werte der
Stoffe. Jedes Problem hat diese Form:

```text
pfad/zur/datei.de.md:feld: error: Meldung
pfad/zur/datei.de.md:feld: warning: Meldung
```

Lesen Sie jede Zeile von links nach rechts:

- Der erste Teil ist die Datei, die Sie öffnen.
- Der zweite Teil ist das Feld oder der Textabschnitt, den Sie ansehen.
- `error` heißt, eine Vorschrift, ein Syntheseweg oder das Register
  ist ungültig und die Prüfung schlägt fehl.
- `warning` heißt, die Prüfung läuft durch, aber Sie sollten das Problem
  ansehen und beheben.
- Der Text am Ende sagt, was falsch ist. Die Meldungen sind englisch.

Eine Zeile mit `products[1].yield_percent` nennt die Ausbeute im ersten
Produkteintrag; die Zählung beginnt bei 1. Bei `unknown compound` prüfen
Sie den Schlüssel im Laborregister. Eine Zeile mit `body` betrifft die
Abschnittsüberschriften; `missing section "Notes"` statt
`missing section "Anmerkungen"` zeigt, dass der Dateiname kein `.de` hat
und die Datei deshalb als englisch gilt. Führen Sie den Befehl nach der
Korrektur erneut aus. Die letzte Zeile nennt die Zahl der Dateien, Fehler
und Warnungen; die Dateizahl umfasst Vorschriften und Synthesewegdateien,
einschließlich der Sprachfassungen.

Ein Fehler `unknown author` unter `authors` bedeutet, dass im
Register-Snapshot kein Konto mit diesem Benutzernamen steht. Prüfen Sie
die Schreibweise und bitten Sie bei Bedarf die zuständigen Mitarbeitenden,
das Konto anzulegen. Bei `"<name>" is named twice` entfernen Sie den
wiederholten Benutzernamen. `must be a list of user names, e.g. ["a.example"]`
verlangt eine Liste von Benutzernamen in Anführungszeichen;
`must not be empty` verlangt mindestens einen Autor. Verwenden Sie den
Schlüssel `authors` in der Mehrzahl; `author` meldet
`use authors, a list of user names`.

Bei einer allgemeinen Vorschrift bedeutet `scope[2].products[1].yield_percent`
die Ausbeute des ersten Produkts in Eintrag 2. `must not be empty` unter
`scope` verlangt mindestens einen Eintrag. Meldet ein Feld auf oberster Ebene
`a general procedure lists them in scope; move <key> into its entries`,
entfernen Sie die Zeile und tragen die Daten in den passenden Einträgen ein.
Ein Zeitfehler verlangt eine Zahl mit `min`, `h` oder `d`, ein Temperaturfehler
eine Zahl in °C ohne Anführungszeichen.
`has the same substrates and products as entry <m>` unter `scope[n]`
bedeutet, dass Eintrag n die Verbindungen von Eintrag m wiederholt; behalten
Sie nur einen solchen Eintrag.

Bei einem Syntheseweg nennt `steps[2].product` das Produkt, mit dem Sie den
Scope-Eintrag für Stufe 2 auswählen. `name its entry by a product: <keys>`
fordert Sie auf, einen Produktschlüssel zu wählen. Meldet der Validator,
dass das Produkt in mehreren Einträgen vorkommt, geben Sie statt `product`
die vollständigen Listen `substrates` und `products` des gewählten Eintrags
an. Unter `steps[2].entry` steht die Meldung
`not a key of a step; name the entry by its product`.
`must list at least two steps` verlangt mehr Stufen;
`not found in any content root` bedeutet, dass eine Vorschriftennummer nicht
gefunden wurde. `starts from none of the products of step 1` unter `steps[2]`
heißt, dass Stufe 2 kein Produkt von Stufe 1 als Ausgangsstoff verwendet.
Prüfen Sie die Reihenfolge und die gewählten Scope-Einträge.
`is not a product of the last step` unter `target` heißt, dass die letzte
Stufe das genannte Ziel nicht herstellt. Die
[Meldungstabelle](SCHEMA.de.md#meldungen-zu-synthesewegen) erklärt die weiteren
Fehler.

Wenn eine Meldung unklar ist, schlagen Sie ihr Feld in der
[Schema-Referenz](SCHEMA.de.md) nach. Wenn Sie die Datei verschickt haben,
kann die oder der Verantwortliche dieselbe Prüfung ausführen und Ihnen die
Meldungen schicken.

## 6. Die Seite ansehen

Führen Sie aus:

```sh
orgsyndb serve
```

Warten Sie auf diese Zeile:

```text
serving http://127.0.0.1:8000/ (Ctrl-C to stop)
```

Öffnen Sie <http://127.0.0.1:8000/> in einem Browser auf demselben
Rechner. Die Adresse funktioniert nur auf diesem Rechner. Drücken Sie im
Terminal `Strg+C`, um die Vorschau zu beenden.

Die Navigation steht in einer linken Seitenleiste unter dem Titel und dem
Suchfeld. Sie bleibt beim Scrollen sichtbar; in schmalen Fenstern steht sie
über der Seite. Die Menüschaltfläche vor dem Titel klappt die Seitenleiste ein
und wieder auf: Eingeklappt bleibt in breiten Fenstern nur ein schmaler
Streifen mit der Schaltfläche, in schmalen nur die Titelzeile. Der Browser
merkt sich die Wahl für alle Seiten der Website. Unter **Sammlung** wählen Sie
**Synthesewege** oder **Vorschriften**; **Hilfe** folgt
einzeln. Websites mit Laboranwendung zeigen zuerst die Gruppe **Labor** mit
**Übersicht** und **Synthese**. Darauf folgt die Gruppe **Bestand** mit
**Endprodukte**, **Laborlager** und **Substanzen**. Nach **Sammlung** folgt
**Stammdaten** mit **Stoffklassen**, **Bestandsgruppen**, **Projekte**,
**Reaktionstypen**, **Laborjournale** und **Importe**.

Auf einer Vorschriftenseite zeigt das Suchfeld **Produkt, CAS oder SMILES**;
auch Stichwörter werden gefunden.
Klicken Sie auf die Lupe rechts im Feld oder drücken Sie die Eingabetaste,
um Vorschriften zu suchen.

Die **Übersicht** der Startseite enthält **Substanzen** mit ihrer Anzahl und
dem Link auf `/lab/registry/` sowie **Synthesewege** mit einer Anzahl. Der
Syntheseweg-Link und die Navigation öffnen `/sequences/`: nach Nummer
geordnet, mit verlinkten Titeln und Zielen, Stufenzahl und Gesamtausbeute.
Eine Synthesewegseite zeigt Nummer und Titel, **Stufen** und
**Gesamtausbeute**, ein Schema, die verlinkten Vorschriften mit
gegebenenfalls Eintragsnummer, Reaktionstyp, Ausbeute und Status, danach Ihre
Anmerkungen. Das Schema zeigt Ausgangsstoffe, Zwischenprodukte und Ziel mit
passenden Strukturbildern, die der Build aus der Registerquelle übernommen
hat, sofern vorhanden. Die Verbindungslinks im Schema und die Ziele im
Synthesewegverzeichnis öffnen die Stoffseiten im Labor und tragen dieselben
Zusätze wie im Datenfeld. Ein Plus verbindet die Ausgangsstoffe der ersten
Stufe; Pfeile nennen Stufennummer, Reaktionstyp und Ausbeute. In schmalen
Fenstern verläuft das Schema nach unten. Synthesewegseiten fehlen im
Suchindex für Vorschriften; verwenden Sie ihre Links.

Auf einer Vorschriftenseite öffnet **Drucken / Als PDF speichern** den
Druckdialog des Browsers. Das Drucklayout ist A4, vollständig und schwarz
auf weiß. Firefox druckt die Kopfzeile und die Seitenzahlen nicht, die
die mit WeasyPrint erzeugten PDFs enthalten.

Die Vorschau aktualisiert sich nicht von selbst. Beenden Sie sie nach
einer Änderung und starten Sie `orgsyndb serve` erneut.

Um Ihre allgemeine Vorschrift zu finden, öffnen Sie **Vorschriften** und
verwenden den Filter **Art**: **Einzelvorschrift** oder **Allgemeine
Vorschrift**. Die Reiter heißen **Alle Vorschriften**, **Allgemeine
Vorschriften**, **Reaktionstypen**, **Schlagwörter** und **Autoren**.
**Allgemeine Vorschriften** öffnet `/general-procedures/`, den auf diese Art
begrenzten Katalog. Die Suche in der Seitenleiste heißt **Allgemeine
Vorschriften durchsuchen**, zeigt **In diesen Vorschriften** im Feld und
bleibt innerhalb dieser Liste. **Nur allgemeine Vorschriften
· Alle Vorschriften anzeigen** führt zum gesamten Katalog. **Alles
zurücksetzen** behält die Beschränkung; **Alle Vorschriften anzeigen** hebt sie
auf und übernimmt Suchtext, andere Filter, Sortierung und Ansicht. Im gesamten
Katalog wählt der Adressparameter `kind=general` dieselbe Art. Ohne JavaScript
zeigt die Seite weiterhin ihre Vorschriften nach Nummer. Die Ansicht
**Details** berücksichtigt Produkte aller Einträge und zeigt die
Ausbeutespanne.

Das fest eingebaute Feld **Projekt** und die deklarierten Wahrheits- und
Auswahlfelder Ihrer Sammlung mit `facet = true` erscheinen ebenfalls als
Filter zwischen **Status** und
**Schlagwort**, auch auf Reaktionstyp-, Schlagwort-, Autoren- und allgemeinen
Vorschriftenseiten. In der Beispielsammlung verwenden Sie **Projekt** und
**Schutzgas**. **Lehre** schließt die Praktika ein, **Forschung** die Biaryle
und Zimtsäurederivate. Jeder Katalog bietet Werte der gesamten Sammlung an.
Die Auswahl lässt sich über die Adresse weitergeben, etwa
`/procedures/?project=research&inert_atmosphere=true`.

## 7. Eine englische Vorschrift übersetzen

Dateien mit derselben Nummer sind Fassungen einer Vorschrift. Die Website
veröffentlicht jede Vorschrift genau einmal, in der Fassung, die zu ihrer
Sprache passt: auf einer deutschen Website die `.de`-Datei, sonst die
Datei ohne Sprachkürzel, sonst die `.en`-Datei. Eine Übersetzung ersetzt
also auf der deutschen Website das englische Original.

1. Kopieren Sie die englische Datei und fügen Sie `.de` vor der Endung
   ein: aus `OSDB-0002-aspirin.md` wird `OSDB-0002-aspirin.de.md`. Der
   übrige Name bleibt gleich.
2. Übersetzen Sie `title`, `hazards` und bei
   Bedarf `references`. `scale`, `authors` und `checked_by` dürfen Sie
   anpassen. Nennen Sie unter `authors` weiterhin Benutzernamen von
   Laborkonten im Register-Snapshot der Sammlung, jeden genau einmal.
3. Setzen Sie `date` und `lastmod` auf den Zeitpunkt der Übersetzung.
   Steht im Original `language = "en"`, ändern Sie es in `"de"` oder
   löschen Sie die Zeile.
4. Lassen Sie `id`, `slug`, `status`, `reaction_types`, `tags`, `products` und
   `substrates` sowie `scheme_image` wie im Original. Wiederholen Sie jedes
   Journalfeld und jedes deklarierte Vorschriftenfeld mit demselben Wert,
   oder lassen Sie es in beiden Fassungen weg. Übersetzen Sie diese Werte
   nicht; die deutschen
   Feldnamen kommen aus `label_de`. Behalten Sie `scope` und
   die Reihenfolge seiner Einträge; übersetzen Sie darin nur `note`. Die
   Prüfung meldet Abweichungen der gemeinsamen Felder als Fehler unter dem
   jeweiligen Feldnamen. Zahlen werden nach ihrem Wert verglichen: `85` und
   `85.0` stimmen überein. Verbindungsnamen kommen aus `name` und `name_de` im
   Laborregister. Tragen Sie den deutschen Verbindungsnamen in der
   Laboranwendung in `name_de` ein.

5. Übersetzen Sie den Text, ersetzen Sie die englischen Überschriften und
   Tabellenspalten durch die deutschen aus Abschnitt 3 und schreiben Sie
   Dezimalkommas. Richten Sie sich dabei nach dem
   [Stilratgeber](STYLE.de.md), und verwenden Sie das
   [Glossar](GLOSSARY.de.md) für Begriffe, feste Wendungen und
   wiederverwendbare Sätze.

Ändert sich später eine gemeinsame Angabe, etwa der Status, ändern Sie sie
in beiden Dateien. Eine Vorschrift ohne deutsche Fassung erscheint auf der
deutschen Website in ihrer vorhandenen Fassung.

## 8. Einen Syntheseweg schreiben

Wenn Sie mehrere Vorschriften nacheinander einsetzen, um eine Zielverbindung
herzustellen, halten Sie diesen Weg als **Syntheseweg** fest. Jede Stufe nennt
die Vorschrift und bei einer allgemeinen Vorschrift den gewählten
Scope-Eintrag. Die Website prüft den Zusammenhang der Stufen und berechnet die
Gesamtausbeute.
Der Syntheseweg hält den Weg fest, den Ihre Gruppe durchführt; den Baum
**Herstellungswege** auf der Stoffseite im Labor zeichnet die
Laboranwendung aus den Vorschriften, die sie führt.

Legen Sie im Ordner der Sammlung ein Gerüst an:

```sh
orgsyndb new --sequence "Aspirin-Synthese"
```

Der Befehl verwendet [templates/sequence.md](../templates/sequence.md) und
erzeugt `md/sequences/SEQ-NNNN-aspirin-synthese.md`; `NNNN` ist die zugeteilte
Nummer von `0001` bis `9999`. `orgsyndb init` legt diesen Ordner an. Der
Befehl füllt `id`, den kleingeschriebenen `slug`, den Titel und beide
Zeitangaben aus. Lassen Sie `id` und `slug` stehen. Bei einer
Registeradresse fordert er die Nummer mit Ihrem Zugangsschlüssel von der
Laboranwendung an, wie in Abschnitt 1 erklärt. Bei einer Registerdatei
oder ohne Einstellung nimmt er die nächste Nummer oberhalb der Nummern
in `md/sequences/` und dessen gesamter verfügbarer Git-Geschichte,
einschließlich gelöschter Dateien. Dieselben Fehlermeldungen und Warnungen
zur Geschichte gelten.

Synthesewege sind Markdown-Dateien, auch wenn ihre Stufen Org-Vorschriften
verwenden. Fügen Sie `--sequence` weder `--md` noch `--lang` hinzu; beide
Kombinationen enden mit Rückgabewert 2. Der Dateiname hat die Form
`SEQ-NNNN-short-slug.md`; der kurze Slug besteht aus Kleinbuchstaben,
Ziffern und einzelnen Bindestrichen. Kopieren Sie die Datei für eine
deutsche Fassung mit `.de` vor `.md` und übersetzen Sie Titel und
Anmerkungen. Eine deutsche Synthesewegvorlage gibt es nicht.

Behalten Sie die beiden `+++`-Zeilen. Setzen Sie `title` und schreiben Sie
`date` und `lastmod` wie bei einer Vorschrift ohne Anführungszeichen und mit
UTC-Versatz. `lastmod` darf nicht vor `date` liegen. Setzen Sie `target` auf
den Registerschlüssel der Zielverbindung und ersetzen Sie die Stufen der
Vorlage durch Ihre Vorschriften in Ausführungsreihenfolge. Dieses vollständige
Beispiel ist der zweite Syntheseweg der Beispielsammlung:

```markdown
+++
id = "SEQ-0002"
slug = "seq-0002"
title = "1-(Biphenyl-4-yl)ethanol aus 4′-Bromacetophenon"
date = 2026-10-23T10:05:00+02:00
lastmod = 2026-10-23T10:20:00+02:00
target = "1-biphenyl-4-yl-ethanol"
steps = [{ procedure = "OSDB-0004" }, { procedure = "OSDB-0009", product = "1-biphenyl-4-yl-ethanol" }]
+++

## Anmerkungen

Das 4-Acetylbiphenyl aus Stufe 1 wird in Stufe 2 als Eintrag 1 der
allgemeinen Vorschrift reduziert.
```

Sie brauchen mindestens zwei Stufen. Jedes `procedure` nennt eine vorhandene
Vorschriftennummer. Setzen Sie bei einer allgemeinen Vorschrift `product`
auf einen Verbindungsschlüssel, der in genau einem Scope-Eintrag als Produkt
vorkommt. Kommt das Produkt in mehreren Einträgen vor, geben Sie stattdessen
`substrates` und `products` an. Beide Listen müssen die Verbindungsschlüssel
des gewählten Eintrags vollständig enthalten, in beliebiger Reihenfolge und
ohne Wiederholungen. Schreiben Sie Produktschlüssel ohne Ausbeuten. Dies
sind die vollständigen Listen für denselben Beispieleintrag:

```toml
{ procedure = "OSDB-0009", substrates = ["4-acetylbiphenyl"], products = ["1-biphenyl-4-yl-ethanol"] }
```

Verwenden Sie nur eine der beiden Formen. Bei einer Einzelvorschrift sind
`product`, `substrates` und `products` verboten. `entry` ist kein Feld einer
Stufe. Wenn Sie die Scope-Einträge der Vorschrift umordnen, führt die Stufe
weiterhin dieselbe Reaktion aus. Der Build ermittelt die Eintragsnummer für
die Seite und das Manifest.

Vervollständigen Sie in Emacs innerhalb der Zeichenkette von `product`, um
ein Produkt der genannten allgemeinen Vorschrift auszuwählen. Jedes Produkt
erscheint einmal in der Reihenfolge in der Datei, mit den Nummern der
Einträge, die es herstellen. Das gilt für allgemeine Vorschriften in
Markdown und Org. Innerhalb der Listen `substrates` und `products` bietet
die Vervollständigung Verbindungsschlüssel an. Bei einer Einzelvorschrift
gibt es keine Vorschläge für `product`; nach `entry =` gibt es keine
Vervollständigung.

Jede Stufe nach der ersten muss ein Produkt der vorigen Stufe als
Ausgangsstoff verwenden; bei allgemeinen Vorschriften zählen nur die
Ausgangsstoffe und Produkte des gewählten Eintrags. Das Ziel muss ein Produkt
der letzten Stufe sein. Fügen Sie kein `authors` hinzu: Die Stufen nennen die
Autoren ihrer Vorschriften. Im Text stehen Anmerkungen, etwa zum Trocknen oder
Reinigen eines Zwischenprodukts; die acht Vorschriftenabschnitte sind nicht
nötig.

Die Beispielsammlung enthält außerdem
[SEQ-0001, „Aspirin aus Wintergrünöl“](../examples/demo/md/sequences/SEQ-0001-aspirin-from-wintergreen.de.md),
OSDB-0001 → OSDB-0002, mit 60 % Gesamtausbeute. SEQ-0002 verwendet Eintrag 1
von OSDB-0009 und ergibt 77 %. Dies sind Beispieldaten. Die Gesamtausbeute
multipliziert die Ausbeuten der Produkte, die jeweils in die nächste Stufe
eingehen, und die Ausbeute des Ziels in der letzten Stufe. Gehen mehrere
Produkte weiter, zählt das erste in Produktreihenfolge. Die Anzeige rundet auf
ganze Prozent, bei genau einem halben Prozent nach oben. Tragen Sie im
Syntheseweg selbst keine Ausbeute ein.

Für eine Übersetzung kopieren Sie die Datei mit `.de` oder `.en` vor `.md`.
Behalten Sie Grundnamen, `id`, `slug`, `target` und die geordneten `steps`
genau wie geschrieben, einschließlich der Reihenfolge innerhalb der Listen
`substrates` und `products`. Übersetzen Sie Titel und Anmerkungen und setzen
Sie die Zeitangaben für diese Fassung. Beide Beispielwege haben deutsche
Fassungen. Die Website
veröffentlicht je Nummer eine Fassung: zuerst die Sprache der Website, dann
eine Datei ohne Kürzel, dann die andere Sprache. Prüfen Sie mit
`orgsyndb validate` und starten Sie `orgsyndb serve` neu, um den Weg und seine
Links anzusehen. Die [Schema-Referenz](SCHEMA.de.md#synthesewege) nennt die
genauen Regeln.
