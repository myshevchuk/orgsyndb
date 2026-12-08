"""The demo lab's procedures and sequences."""

from demo import registry

PROCEDURES = [
    {
        'id': 'OSDB-0001',
        'title': 'Salicylsäure',
        'reaction_type': registry.TERM_HYDROLYSIS,
        'general': False,
        'authors': ['klehmann', 'tbauer'],
        'notebook': 'AE-1/1',
        'project': registry.TERM_FIRST_YEAR_PRACTICAL,
        'entries': [{'substrates': [registry.METHYL_SALICYLATE],
          'products': [{'yield_percent': 80,
                        'substance': registry.SALICYLIC_ACID}],
          'signature': 'methyl-salicylate >> salicylic-acid'}],
        'reagents': [{'substance': registry.METHYL_SALICYLATE,
          'amount': 7.61,
          'unit': 'g',
          'note': '6,48 mL'},
         {'substance': registry.SODIUM_HYDROXIDE,
          'amount': 6.0,
          'unit': 'g',
          'note': ''},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': 15.0,
          'unit': 'mL',
          'note': '37 % (12,1 M)'},
         {'substance': registry.ETHANOL,
          'amount': None,
          'unit': '',
          'note': 'etwas für die Eisen(III)-chlorid-Probe'},
         {'substance': registry.IRON_III_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '1 Tropfen Lösung'}],
        'scale': '50 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Salicylsäure durch Verseifung von Methylsalicylat '
                '(Wintergrünöl) mit\n'
                'wässriger Natronlauge und anschließendes Ansäuern mit '
                'Salzsäure. Dies\n'
                'sind Beispieldaten: Die Mengen folgen der Lehrbuchmethode, '
                'sind aber\n'
                'nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Das Natriumhydroxid (6,00 g, 150 mmol) in einem '
                '250-mL-Rundkolben in\n'
                '   Wasser (60 mL) lösen und die Lösung auf Raumtemperatur '
                'abkühlen\n'
                '   lassen.\n'
                '2. Das Methylsalicylat (7,61 g, 6,48 mL, 50,0 mmol) zugeben. '
                'Anfangs\n'
                '   kann sich ein weißer Feststoff abscheiden, das Natriumsalz '
                'des Esters.\n'
                '3. Einen Rückflusskühler aufsetzen und das Gemisch 30 Minuten '
                'unter\n'
                '   schwachem Rückfluss erhitzen, bis die ölige Esterschicht '
                'und jeder\n'
                '   Feststoff verschwunden sind und die Lösung klar ist.\n'
                '4. Den Kolben auf Raumtemperatur und dann im Eisbad abkühlen.\n'
                '5. Unter Rühren die konzentrierte Salzsäure (15,0 mL, 182 '
                'mmol)\n'
                '   zutropfen, bis das Gemisch stark sauer ist (pH 1 bis 2 auf\n'
                '   Indikatorpapier). Salicylsäure fällt als weißer Feststoff '
                'aus.\n'
                '6. Die Suspension 15 Minuten im Eisbad stehen lassen, damit '
                'die Fällung\n'
                '   vollständig wird.'
            ),
            'workup': (
                'Den Feststoff absaugen und mit zwei Portionen eiskaltem Wasser'
                ' (je\n'
                '10 mL) waschen. Aus möglichst wenig siedendem Wasser '
                'umkristallisieren,\n'
                'langsam und dann im Eisbad abkühlen, absaugen und die '
                'Kristalle an der\n'
                'Luft trocknen. Erwartete Ausbeute 5,52 g (40,0 mmol, 80 %).'
            ),
            'characterization': (
                'Farblose Nadeln, Smp. 158 bis 160 °C (Literatur 159 °C). Eine '
                'Lösung in\n'
                'Ethanol färbt sich mit einem Tropfen Eisen(III)-chlorid-Lösung'
                ' violett\n'
                '(phenolische OH-Gruppe).'
            ),
            'notes': (
                '1. Bei der Hydrolyse entsteht Methanol, das im wässrigen '
                'Filtrat\n'
                '   bleibt.\n'
                '2. Die Säure langsam zugeben: Die Neutralisation ist exotherm.'
                '\n'
                '3. Salicylsäure ist in heißem Wasser merklich löslich; das '
                'Rohprodukt\n'
                '   deshalb nur mit eiskaltem Wasser waschen.'
            ),
            'hazards': (
                'Natriumhydroxid und konzentrierte Salzsäure verursachen '
                'schwere\n'
                'Verätzungen von Haut und Augen; Schutzhandschuhe und '
                'Schutzbrille tragen\n'
                'und die Säure wegen ihrer Dämpfe im Abzug zugeben. '
                'Methylsalicylat ist\n'
                'gesundheitsschädlich bei Verschlucken. Salicylsäure ist\n'
                'gesundheitsschädlich bei Verschlucken und verursacht schwere\n'
                'Augenschäden. Die wässrigen Filtrate neutralisieren und als '
                'wässrigen\n'
                'Abfall entsorgen.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                'Tatchell, A. R.\n'
                "   *Vogel's Textbook of Practical Organic Chemistry*, 5th ed.;"
                ' Longman:\n'
                '   Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0002',
        'title': 'Aspirin (Acetylsalicylsäure)',
        'reaction_type': registry.TERM_ACYLATION,
        'general': False,
        'authors': ['klehmann', 'aschmidt'],
        'notebook': 'AE-1/2',
        'project': registry.TERM_FIRST_YEAR_PRACTICAL,
        'entries': [{'substrates': [registry.SALICYLIC_ACID,
                         registry.ACETIC_ANHYDRIDE],
          'products': [{'yield_percent': 75,
                        'substance': registry.ACETYLSALICYLIC_ACID}],
          'signature': 'acetic-anhydride + salicylic-acid >> '
                       'acetylsalicylic-acid'}],
        'reagents': [{'substance': registry.SALICYLIC_ACID,
          'amount': 2.76,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ACETIC_ANHYDRIDE,
          'amount': 6.13,
          'unit': 'g',
          'note': '5,67 mL'},
         {'substance': registry.PHOSPHORIC_ACID,
          'amount': None,
          'unit': '',
          'note': '85 %, 5 Tropfen'},
         {'substance': registry.ETHANOL,
          'amount': None,
          'unit': '',
          'note': 'etwas zum Umkristallisieren und für die '
                  'Eisen(III)-chlorid-Probe'},
         {'substance': registry.IRON_III_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '1 Tropfen Lösung'}],
        'scale': '20 mmol',
        'working_time': 2.5,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Acetylsalicylsäure (Aspirin) durch Acetylierung von '
                'Salicylsäure, dem\n'
                'Produkt von OSDB-0001, mit Acetanhydrid und Phosphorsäure als\n'
                'Katalysator. Dies sind Beispieldaten: Die Mengen folgen der\n'
                'Lehrbuchmethode, sind aber nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Die trockene Salicylsäure (2,76 g, 20,0 mmol) in einen\n'
                '   100-mL-Erlenmeyerkolben geben.\n'
                '2. Im Abzug das Acetanhydrid (6,13 g, 5,67 mL, 60,0 mmol) und '
                'dann\n'
                '   5 Tropfen 85-prozentige Phosphorsäure zugeben und durch '
                'Umschwenken\n'
                '   mischen.\n'
                '3. Den Kolben 15 Minuten auf einem Wasserbad bei 70 bis 80 °C '
                'erwärmen\n'
                '   und dabei gelegentlich umschwenken, bis sich der gesamte '
                'Feststoff\n'
                '   gelöst hat.\n'
                '4. Den Kolben aus dem Bad nehmen und, solange er noch warm '
                'ist, Wasser\n'
                '   (2 mL) zutropfen, um das überschüssige Acetanhydrid zu '
                'zersetzen.\n'
                '   Die Reaktion ist heftig und setzt heiße Essigsäuredämpfe '
                'frei.\n'
                '5. Kaltes Wasser (40 mL) zugeben und den Kolben im Eisbad '
                'kühlen, bis\n'
                '   die Kristallisation vollständig ist. Bildet sich kein '
                'Kristall, die\n'
                '   Kolbeninnenwand mit einem Glasstab anreiben.'
            ),
            'workup': (
                'Das Rohprodukt absaugen und mit zwei Portionen eiskaltem '
                'Wasser (je\n'
                '5 mL) waschen. Aus wenig heißem Ethanol, verdünnt mit warmem '
                'Wasser,\n'
                'umkristallisieren, im Eisbad abkühlen, absaugen und die '
                'Kristalle an der\n'
                'Luft trocknen. Erwartete Ausbeute 2,70 g (15,0 mmol, 75 %).'
            ),
            'characterization': (
                'Farblose Nadeln, Smp. 134 bis 136 °C (Literatur 135 °C). Eine '
                'Lösung in\n'
                'Ethanol färbt sich mit einem Tropfen Eisen(III)-chlorid-Lösung'
                ' nicht\n'
                'violett; es ist also keine Salicylsäure mehr vorhanden.'
            ),
            'notes': (
                '1. Die Salicylsäure muss trocken sein: Wasser verbraucht '
                'Acetanhydrid.\n'
                '2. Das Produkt beim Umkristallisieren nur schonend erwärmen; '
                'längeres\n'
                '   Kochen in Wasser hydrolysiert es zurück zu Salicylsäure.'
            ),
            'hazards': (
                'Acetanhydrid ist entzündbar, verursacht schwere Verätzungen '
                'und ist\n'
                'gesundheitsschädlich bei Einatmen; im Abzug mit '
                'Schutzhandschuhen und\n'
                'Schutzbrille handhaben. Phosphorsäure verursacht Verätzungen.\n'
                'Salicylsäure verursacht schwere Augenschäden, und sie wie das '
                'Produkt\n'
                'sind gesundheitsschädlich bei Verschlucken. Die sauren '
                'Filtrate sammeln,\n'
                'neutralisieren und als wässrigen Abfall entsorgen.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                'Tatchell, A. R.\n'
                "   *Vogel's Textbook of Practical Organic Chemistry*, 5th ed.;"
                ' Longman:\n'
                '   Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0003',
        'title': 'Isopentylacetat',
        'reaction_type': registry.TERM_ESTERIFICATION,
        'general': False,
        'authors': ['tbauer', 'jkoch'],
        'notebook': 'AE-1/3',
        'project': registry.TERM_FIRST_YEAR_PRACTICAL,
        'entries': [{'substrates': [registry.ISOPENTYL_ALCOHOL,
                         registry.ACETIC_ACID],
          'products': [{'yield_percent': 70,
                        'substance': registry.ISOPENTYL_ACETATE}],
          'signature': 'acetic-acid + isopentyl-alcohol >> '
                       'isopentyl-acetate'}],
        'reagents': [{'substance': registry.ISOPENTYL_ALCOHOL,
          'amount': 4.41,
          'unit': 'g',
          'note': '5,44 mL'},
         {'substance': registry.ACETIC_ACID,
          'amount': 6.01,
          'unit': 'g',
          'note': 'Eisessig, 5,73 mL'},
         {'substance': registry.SULFURIC_ACID,
          'amount': 0.5,
          'unit': 'mL',
          'note': '96 %'},
         {'substance': registry.SODIUM_HYDROGEN_CARBONATE,
          'amount': None,
          'unit': '',
          'note': 'gesättigte Lösung, 2 × 15 mL'},
         {'substance': registry.SODIUM_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': 'gesättigte Lösung, 10 mL'},
         {'substance': registry.SODIUM_SULFATE,
          'amount': None,
          'unit': '',
          'note': 'nach Bedarf'}],
        'scale': '50 mmol',
        'working_time': 4,
        'sections': {
            'summary': (
                'Isopentylacetat (3-Methylbutylacetat, „Bananenöl“) durch\n'
                'Fischer-Veresterung von Isopentylalkohol mit einem Überschuss '
                'Eisessig\n'
                'und Schwefelsäure als Katalysator, gefolgt von wässriger '
                'Aufarbeitung\n'
                'und einfacher Destillation. Dies sind Beispieldaten: Die '
                'Mengen folgen\n'
                'der Lehrbuchmethode, sind aber nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Den Isopentylalkohol (4,41 g, 5,44 mL, 50,0 mmol) und den '
                'Eisessig\n'
                '   (6,01 g, 5,73 mL, 100 mmol) in einen 50-mL-Rundkolben mit\n'
                '   Magnetrührstab und zwei Siedesteinchen geben.\n'
                '2. Im Abzug die konzentrierte Schwefelsäure (0,5 mL) unter '
                'Umschwenken\n'
                '   des Kolbens mit einer Pasteurpipette zutropfen (Anmerkung '
                '1).\n'
                '3. Einen wassergekühlten Rückflusskühler aufsetzen und das '
                'Gemisch im\n'
                '   Heizpilz 60 Minuten unter schwachem Rückfluss erhitzen.\n'
                '4. Den Kolben auf Raumtemperatur abkühlen lassen. Der '
                'fruchtige Geruch\n'
                '   des Esters, der an reife Bananen erinnert, ist jetzt '
                'unverkennbar.\n'
                '5. Das abgekühlte Gemisch in einen Scheidetrichter mit kaltem '
                'Wasser\n'
                '   (25 mL) gießen und den Kolben mit weiteren 5 mL Wasser '
                'nachspülen.'
            ),
            'workup': (
                'Den Scheidetrichter schütteln, die Phasen trennen lassen und '
                'die untere,\n'
                'wässrige Phase verwerfen. Die obere Esterphase mit gesättigter'
                '\n'
                'Natriumhydrogencarbonat-Lösung in zwei Portionen zu 15 mL '
                'waschen; vor\n'
                'dem Verschließen umschwenken und häufig belüften, weil '
                'Kohlendioxid\n'
                'entsteht (Anmerkung 2), bis die Waschlösung nicht mehr sauer '
                'ist. Den\n'
                'Ester einmal mit gesättigter Natriumchlorid-Lösung (10 mL) '
                'waschen, in\n'
                'einen kleinen Erlenmeyerkolben überführen und 10 Minuten über\n'
                'wasserfreiem Natriumsulfat trocknen. In einen trockenen '
                '25-mL-Kolben\n'
                'dekantieren und bei Normaldruck destillieren; die Fraktion '
                'auffangen,\n'
                'die bei konstanter Temperatur übergeht. Erwartete Ausbeute '
                '4,56 g\n'
                '(35,0 mmol, 70 %).'
            ),
            'characterization': (
                'Farblose Flüssigkeit mit starkem, bananenartigem Geruch. Den\n'
                'Siedebereich der aufgefangenen Fraktion notieren. Das '
                'IR-Spektrum\n'
                '(Film) zeigt die Ester-C=O-Valenzschwingung bei etwa 1740 '
                'cm^-1^ und keine\n'
                'breite O–H-Bande des Alkohols. Erwartete ^1^H-NMR-Signale '
                '(CDCl~3~): δ 4,09\n'
                '(t, 2H, OCH~2~), 2,04 (s, 3H, COCH~3~), 1,68 (m, 1H, CH), 1,51'
                ' (q, 2H,\n'
                'CH~2~), 0,92 (d, 6H, 2 × CH~3~).'
            ),
            'notes': (
                '1. Beim Mischen der Schwefelsäure mit den organischen '
                'Reagenzien wird\n'
                '   Wärme frei; langsam zugeben.\n'
                '2. Die Hydrogencarbonat-Wäsche entfernt die überschüssige '
                'Essigsäure und\n'
                '   die Schwefelsäure. Den Scheidetrichter nach jeweils wenigen'
                '\n'
                '   Schüttelstößen belüften.\n'
                '3. Die Veresterung ist eine Gleichgewichtsreaktion. Der '
                'zweifache\n'
                '   Überschuss an Essigsäure verschiebt sie zum Ester; der '
                'Überschuss wird\n'
                '   bei den wässrigen Wäschen entfernt.'
            ),
            'hazards': (
                'Isopentylalkohol und das Produkt sind entzündbare '
                'Flüssigkeiten; von\n'
                'Flammen und heißen Oberflächen fernhalten. Isopentylalkohol '
                'ist\n'
                'gesundheitsschädlich bei Einatmen und reizt Haut und Augen. '
                'Eisessig und\n'
                'konzentrierte Schwefelsäure verursachen schwere Verätzungen '
                'von Haut und\n'
                'Augen; Schutzhandschuhe und Schutzbrille tragen und beide im '
                'Abzug\n'
                'handhaben. Die vereinigten wässrigen Waschlösungen '
                'neutralisieren und als\n'
                'wässrigen Abfall entsorgen. Den Destillationsrückstand als\n'
                'halogenfreien organischen Abfall sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                'Tatchell, A. R.\n'
                "   *Vogel's Textbook of Practical Organic Chemistry*, 5th ed.;"
                ' Longman:\n'
                '   Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0004',
        'title': '4-Acetylbiphenyl',
        'reaction_type': registry.TERM_CROSS_COUPLING,
        'general': False,
        'authors': ['aschmidt', 'mwolf'],
        'notebook': 'AE-2/7',
        'project': registry.TERM_BIARYLS,
        'entries': [{'substrates': [registry.SUBSTANCE_4_BROMOACETOPHENONE,
                         registry.PHENYLBORONIC_ACID],
          'products': [{'yield_percent': 85,
                        'substance': registry.SUBSTANCE_4_ACETYLBIPHENYL}],
          'signature': '4-bromoacetophenone + phenylboronic-acid >> '
                       '4-acetylbiphenyl'}],
        'reagents': [{'substance': registry.SUBSTANCE_4_BROMOACETOPHENONE,
          'amount': 1.99,
          'unit': 'g',
          'note': 'im Mörser fein gepulvert'},
         {'substance': registry.PHENYLBORONIC_ACID,
          'amount': 1.46,
          'unit': 'g',
          'note': 'trocken gelagert, zügig eingewogen'},
         {'substance': registry.POTASSIUM_CARBONATE,
          'amount': 2.76,
          'unit': 'g',
          'note': 'wasserfrei, fein gemahlen, vor Gebrauch bei 120 °C '
                  'getrocknet'},
         {'substance': registry.TETRABUTYLAMMONIUM_BROMIDE,
          'amount': 1.61,
          'unit': 'g',
          'note': 'Phasentransferreagenz, bei 60 °C im Vakuum '
                  'getrocknet'},
         {'substance': registry.PALLADIUM_ACETATE,
          'amount': 11.2,
          'unit': 'mg',
          'note': 'Katalysator, 0,5 mol-%, in ein Glasröhrchen '
                  'eingewogen'},
         {'substance': registry.ETHYL_ACETATE,
          'amount': 70.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.HEPTANE,
          'amount': None,
          'unit': '',
          'note': 'etwas für DC'},
         {'substance': registry.ETHANOL,
          'amount': None,
          'unit': '',
          'note': '10–15 mL und 2 × 3 mL'},
         {'substance': registry.SODIUM_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': 'gesättigte Lösung, 20 mL'},
         {'substance': registry.SODIUM_SULFATE,
          'amount': None,
          'unit': '',
          'note': 'nach Bedarf'},
         {'substance': registry.ACTIVATED_CARBON,
          'amount': None,
          'unit': '',
          'note': 'bei Bedarf eine Spatelspitze'},
         {'substance': registry.CELITE,
          'amount': None,
          'unit': '',
          'note': '2 cm hohe Filterschicht'}],
        'scale': '10 mmol',
        'working_time': 6,
        'inert_atmosphere': True,
        'sections': {
            'summary': (
                '4-Acetylbiphenyl (1-(Biphenyl-4-yl)ethan-1-on) durch '
                'ligandfreie\n'
                'Suzuki-Kupplung von 4′-Bromacetophenon mit Phenylboronsäure in'
                ' Wasser,\n'
                'mit Palladium(II)-acetat als Katalysator, Kaliumcarbonat als '
                'Base und\n'
                'Tetra-n-butylammoniumbromid als Phasentransferreagenz. Das '
                'Produkt ist\n'
                'das Edukt von OSDB-0005. Dies sind Beispieldaten: Die Mengen '
                'folgen der\n'
                'Lehrbuchmethode, sind aber nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Das Kaliumcarbonat (2,76 g, 20,0 mmol) und das\n'
                '   Tetra-n-butylammoniumbromid (1,61 g, 5,00 mmol) in einen\n'
                '   100-mL-Rundkolben mit ovalem Magnetrührstab einwiegen '
                '(Anmerkung 1).\n'
                '2. Entionisiertes Wasser (20 mL) zugeben und rühren, bis sich '
                'beide\n'
                '   Salze gelöst haben.\n'
                '3. Das gepulverte 4′-Bromacetophenon (1,99 g, 10,0 mmol) und '
                'die\n'
                '   Phenylboronsäure (1,46 g, 12,0 mmol) zugeben. Beide bleiben'
                ' zunächst\n'
                '   größtenteils ungelöst.\n'
                '4. Zehn Minuten lang Stickstoff durch eine lange Kanüle, die '
                'bis zum\n'
                '   Kolbenboden reicht, durch die gerührte Suspension leiten, '
                'um gelösten\n'
                '   Sauerstoff zu entfernen (Anmerkung 2).\n'
                '5. Das Palladium(II)-acetat (11,2 mg, 0,050 mmol) auf einmal '
                'zugeben\n'
                '   und das Röhrchen mit Wasser (1 mL) in den Kolben '
                'nachspülen.\n'
                '6. Einen Rückflusskühler aufsetzen und ihn mit einem Septum '
                'und einem\n'
                '   stickstoffgefüllten Ballon auf einer Kanüle verschließen.\n'
                '7. Den Kolben in einen auf 70 °C vorgeheizten Heizblock oder '
                'ein\n'
                '   Wasserbad senken und so schnell rühren, wie der Rührstab es'
                ' ohne\n'
                '   Spritzen erlaubt (Anmerkung 3).\n'
                '8. Innerhalb weniger Minuten schmelzen die organischen '
                'Feststoffe zu\n'
                '   einer öligen, im Wasser verteilten Phase, und innerhalb von'
                '\n'
                '   15 Minuten färbt sich das Gemisch grau bis schwarz, weil '
                'sich fein\n'
                '   verteiltes Palladium abscheidet (Anmerkung 4).\n'
                '9. Nach 30 Minuten mit einer Kapillare eine Probe der öligen '
                'Phase\n'
                '   nehmen, in einem Tropfen Ethylacetat lösen und neben einem\n'
                '   Vergleichsfleck von 4′-Bromacetophenon '
                'dünnschichtchromatographisch\n'
                '   prüfen (Kieselgel, Heptan–Ethylacetat 4:1) (Anmerkung 5).\n'
                '10. Die Prüfung alle 20 Minuten wiederholen. Die Reaktion ist\n'
                '    vollständig, wenn der Fleck des Bromids nicht mehr zu '
                'sehen ist,\n'
                '    meist innerhalb einer Stunde.\n'
                '11. Den Kolben aus dem Bad heben und unter Rühren auf '
                'Raumtemperatur\n'
                '    abkühlen lassen. Das Produkt erstarrt zu einem grauen, '
                'körnigen\n'
                '    Kuchen.\n'
                '12. Ethylacetat (30 mL) und Wasser (20 mL) zugeben und rühren,'
                ' bis sich\n'
                '    der Feststoff in der organischen Phase gelöst hat.\n'
                '13. Das Zweiphasengemisch unter schwachem Sog durch eine\n'
                '    Celite-Schicht aus Kieselgur (etwa 2 cm auf einer '
                'Glasfilternutsche) filtrieren,\n'
                '    um die Palladiumrückstände zu entfernen. Kolben und '
                'Filterschicht\n'
                '    mit zwei Portionen Ethylacetat zu je 10 mL nachspülen\n'
                '    (Anmerkung 6).\n'
                '14. Das Filtrat in einen Scheidetrichter überführen und die '
                'Phasen\n'
                '    trennen.\n'
                '15. Die wässrige Phase mit Ethylacetat (15 mL) extrahieren und'
                ' die\n'
                '    organischen Phasen vereinigen.\n'
                '16. Die vereinigten organischen Phasen mit Wasser (20 mL) und '
                'dann mit\n'
                '    gesättigter Natriumchlorid-Lösung (20 mL) waschen '
                '(Anmerkung 7).\n'
                '17. Die organische Lösung 10 Minuten über wasserfreiem '
                'Natriumsulfat\n'
                '    trocknen, filtrieren und das Trockenmittel mit Ethylacetat'
                ' (5 mL)\n'
                '    nachspülen.\n'
                '18. Das Lösungsmittel am Rotationsverdampfer bei 40 °C '
                'Badtemperatur\n'
                '    entfernen; das Rohprodukt bleibt als cremefarbener '
                'Feststoff zurück\n'
                '    (Anmerkung 8).'
            ),
            'workup': (
                'Den rohen Feststoff in möglichst wenig siedendem Ethanol '
                'lösen, etwa 10\n'
                'bis 15 mL, in kleinen Portionen zugegeben. Ist die Lösung '
                'grau, eine\n'
                'Spatelspitze Aktivkohle zugeben, eine Minute kochen und heiß '
                'durch ein\n'
                'Faltenfilter in einen vorgewärmten Erlenmeyerkolben '
                'filtrieren. Die\n'
                'Lösung langsam auf Raumtemperatur und dann 15 Minuten im '
                'Eisbad\n'
                'abkühlen. Die Kristalle absaugen, mit eiskaltem Ethanol (zwei '
                'Portionen\n'
                'zu 3 mL) waschen und im Vakuum bis zur Massenkonstanz '
                'trocknen.\n'
                'Erwartete Ausbeute 1,67 g (8,50 mmol, 85 %). Durch Einengen '
                'der\n'
                'Mutterlauge auf die Hälfte erhält man eine zweite Fraktion, '
                'die meist\n'
                'weniger rein ist.'
            ),
            'characterization': (
                'Farblose Plättchen. Den Schmelzpunkt bestimmen; ein Bereich '
                'von 2 °C\n'
                'oder weniger zeigt eine reine Probe an. Die '
                'Dünnschichtchromatographie\n'
                '(Kieselgel, Heptan–Ethylacetat 4:1, UV bei 254 nm) zeigt einen'
                ' Fleck,\n'
                'der sich vom Vergleichsfleck des 4′-Bromacetophenons '
                'unterscheidet.\n'
                '\n'
                'Erwartete spektroskopische Daten:\n'
                '- ^1^H-NMR (400 MHz, CDCl~3~): δ 8,04 (d, J = 8,5 Hz, 2H), '
                '7,69 (d,\n'
                '  J = 8,5 Hz, 2H), 7,63 (d, J = 7,2 Hz, 2H), 7,48 (t, J = 7,4 '
                'Hz, 2H),\n'
                '  7,41 (t, J = 7,3 Hz, 1H), 2,65 (s, 3H).\n'
                '- ^13^C-NMR (101 MHz, CDCl~3~): δ 197,8, 145,8, 139,9, 135,9, '
                '129,0, 128,9,\n'
                '  128,2, 127,3, 127,2, 26,7.\n'
                '- IR (ATR): etwa 1675 cm^-1^ (C=O-Valenzschwingung des '
                'Arylketons),\n'
                '  1600 cm^-1^ (aromatische C=C-Valenzschwingung) sowie 840 und'
                ' 765 cm^-1^\n'
                '  (aromatische C–H-Deformationsschwingungen außerhalb der '
                'Ebene).'
            ),
            'notes': (
                '1. Tetra-n-butylammoniumbromid bringt das Boronat in die '
                'organische\n'
                '   Schmelze und stabilisiert die Palladiumpartikel. Ohne den '
                'Zusatz\n'
                '   verläuft der Umsatz viel langsamer.\n'
                '2. Sauerstoff desaktiviert den Katalysator und fördert die\n'
                '   Homokupplung der Phenylboronsäure zu Biphenyl, das dann das'
                ' Produkt\n'
                '   verunreinigt.\n'
                '3. Die Kupplung findet an der Oberfläche der Schmelze statt; '
                'schnelles\n'
                '   Rühren ist deshalb wichtiger als die genaue Temperatur.\n'
                '4. Die dunkle Färbung ist normal und bedeutet nicht, dass die '
                'Reaktion\n'
                '   fehlgeschlagen ist.\n'
                '5. Die Platte unter UV-Licht bei 254 nm auswerten. '
                'Reaktionsprobe und\n'
                '   Vergleich nebeneinander auftragen, dazwischen einen '
                'Mischfleck aus\n'
                '   beiden.\n'
                '6. Die Celite-Schicht mit Lösungsmittel feucht halten; '
                'trockene\n'
                '   Palladiumrückstände auf einem Filterhilfsmittel können\n'
                '   Lösungsmitteldämpfe entzünden. Die gebrauchte Schicht als\n'
                '   schwermetallhaltigen Abfall sammeln.\n'
                '7. Der Überschuss von 0,2 Äquivalenten Phenylboronsäure '
                'gleicht ihre\n'
                '   langsame Protodeborylierung aus; die verbleibenden '
                'Borverbindungen\n'
                '   werden bei den wässrigen Wäschen entfernt.\n'
                '8. Das Produkt wird nach dem Umkristallisieren als Edukt für '
                'OSDB-0005\n'
                '   verwendet.'
            ),
            'hazards': (
                '4′-Bromacetophenon, Phenylboronsäure und '
                'Tetra-n-butylammoniumbromid\n'
                'sind gesundheitsschädlich bei Verschlucken und reizen Haut und'
                ' Augen; im\n'
                'Abzug oder in einer belüfteten Wägekabine einwiegen. '
                'Kaliumcarbonat\n'
                'reizt Haut und Augen. Palladium(II)-acetat verursacht schwere\n'
                'Augenschäden und kann allergische Hautreaktionen verursachen;\n'
                'Schutzhandschuhe und Schutzbrille tragen und Staubbildung '
                'vermeiden.\n'
                'Ethylacetat ist leicht entzündbar, und seine Dämpfe können '
                'Schläfrigkeit\n'
                'verursachen; im Abzug und fern von Zündquellen verwenden. Die\n'
                'Celite-Schicht und alle Palladiumrückstände als '
                'schwermetallhaltigen\n'
                'Feststoffabfall sammeln, weil Palladiumverbindungen sehr '
                'giftig für\n'
                'Wasserorganismen sind. Die wässrigen Phasen neutralisieren und'
                ' als\n'
                'schwermetallhaltigen wässrigen Abfall entsorgen. Die '
                'Ethylacetat- und\n'
                'Ethanol-Mutterlaugen als halogenfreien organischen Abfall '
                'sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                'Tatchell, A. R.\n'
                "   *Vogel's Textbook of Practical Organic Chemistry*, 5th ed.;"
                ' Longman:\n'
                '   Harlow, 1989.\n'
                '2. Miyaura, N.; Suzuki, A. Palladium-Catalyzed Cross-Coupling '
                'Reactions\n'
                '   of Organoboron Compounds. *Chem. Rev.* 1995, 95, 2457.'
            ),
        },
    },
    {
        'id': 'OSDB-0005',
        'title': '1-(Biphenyl-4-yl)ethanol',
        'reaction_type': registry.TERM_REDUCTION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'AE-2/8',
        'project': registry.TERM_BIARYLS,
        'entries': [{'substrates': [registry.SUBSTANCE_4_ACETYLBIPHENYL],
          'products': [{'yield_percent': 90,
                        'substance': registry.SUBSTANCE_1_BIPHENYL_4_YL_ETHANOL}],
          'signature': '4-acetylbiphenyl >> 1-biphenyl-4-yl-ethanol'}],
        'reagents': [{'substance': registry.SUBSTANCE_4_ACETYLBIPHENYL,
          'amount': 0.981,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_BOROHYDRIDE,
          'amount': 0.114,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 20.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.ETHYL_ACETATE,
          'amount': None,
          'unit': '',
          'note': '2 × 20 mL und etwas zum Umkristallisieren und für DC'},
         {'substance': registry.HEPTANE,
          'amount': None,
          'unit': '',
          'note': 'etwas zum Umkristallisieren und für DC'},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '1 M, etwa 5 mL'},
         {'substance': registry.SODIUM_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': 'gesättigte Lösung, 15 mL'},
         {'substance': registry.SODIUM_SULFATE,
          'amount': None,
          'unit': '',
          'note': 'nach Bedarf'}],
        'scale': '5 mmol',
        'working_time': 1.5,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                '1-(Biphenyl-4-yl)ethanol durch Reduktion von 4-Acetylbiphenyl,'
                ' dem\n'
                'Produkt von OSDB-0004, mit Natriumborhydrid in Ethanol bei\n'
                'Raumtemperatur, gefolgt von saurem Quenchen und Extraktion. '
                'Man erhält\n'
                'den racemischen sekundären Alkohol. Dies sind Beispieldaten: '
                'Die Mengen\n'
                'folgen der Lehrbuchmethode, sind aber nicht experimentell '
                'überprüft.'
            ),
            'procedure': (
                '1. Das 4-Acetylbiphenyl (0,981 g, 5,00 mmol) in einem\n'
                '   100-mL-Erlenmeyerkolben mit Magnetrührstab in Ethanol (20 '
                'mL) lösen,\n'
                '   falls nötig unter leichtem Erwärmen, und die Lösung dann '
                'auf\n'
                '   Raumtemperatur abkühlen. Etwas Keton kann wieder '
                'auskristallisieren;\n'
                '   das schadet nicht.\n'
                '2. Den Kolben in ein Wasserbad von Raumtemperatur stellen und '
                'das\n'
                '   Natriumborhydrid (0,114 g, 3,01 mmol) in vier kleinen '
                'Portionen\n'
                '   innerhalb von 5 Minuten zugeben (Anmerkung 1).\n'
                '3. Das Gemisch 30 Minuten bei Raumtemperatur rühren. '
                'Suspendiertes\n'
                '   Keton geht in Lösung, während es reduziert wird.\n'
                '4. Dünnschichtchromatographisch prüfen (Kieselgel, '
                'Heptan–Ethylacetat\n'
                '   3:1, UV bei 254 nm), dass kein 4-Acetylbiphenyl mehr '
                'vorhanden ist;\n'
                '   der Alkohol läuft tiefer als das Keton.\n'
                '5. Den Kolben im Eisbad kühlen und 1 M Salzsäure zutropfen '
                '(etwa\n'
                '   5 mL), bis die Gasentwicklung aufhört und das Gemisch auf\n'
                '   Indikatorpapier gerade sauer reagiert (Anmerkung 2).'
            ),
            'workup': (
                'Den größten Teil des Ethanols am Rotationsverdampfer entfernen'
                ' (Bad\n'
                '40 °C), Wasser (20 mL) zugeben und das Produkt mit zwei '
                'Portionen\n'
                'Ethylacetat zu 20 mL extrahieren. Die vereinigten Extrakte mit'
                '\n'
                'gesättigter Natriumchlorid-Lösung (15 mL) waschen, über '
                'wasserfreiem\n'
                'Natriumsulfat trocknen, filtrieren und eindampfen. Den weißen '
                'Feststoff\n'
                'aus wenig heißem Heptan mit etwas Ethylacetat '
                'umkristallisieren, im\n'
                'Eisbad abkühlen, absaugen und an der Luft trocknen. Erwartete '
                'Ausbeute\n'
                '0,892 g (4,50 mmol, 90 %).'
            ),
            'characterization': (
                'Weißer kristalliner Feststoff. Den Schmelzpunkt bestimmen. Das'
                '\n'
                'IR-Spektrum (ATR) zeigt eine breite O–H-Valenzschwingung bei '
                'etwa\n'
                '3350 cm⁻¹ und keine C=O-Valenzschwingung des Ketons bei etwa\n'
                '1675 cm⁻¹, was das Produkt vom Edukt unterscheidet. Erwartete\n'
                '¹H-NMR-Signale (CDCl₃): δ 7,62–7,55 (m, 4H), 7,48–7,40 (m, '
                '4H), 7,34\n'
                '(t, 1H), 4,96 (q, J = 6,4 Hz, 1H), 1,85 (br s, 1H, OH), 1,55 '
                '(d,\n'
                'J = 6,4 Hz, 3H).'
            ),
            'notes': (
                '1. Ein Mol Borhydrid kann bis zu vier Mol Keton reduzieren, '
                '0,6\n'
                '   Äquivalente sind also ein reichlicher Überschuss. Die '
                'portionsweise\n'
                '   Zugabe hält die leichte Erwärmung und die '
                'Wasserstoffentwicklung\n'
                '   unter Kontrolle.\n'
                '2. Die Säure zerstört das überschüssige Borhydrid und '
                'hydrolysiert die\n'
                '   Borsäureester. Dabei entsteht Wasserstoff; im Abzug und '
                'fern von\n'
                '   Flammen arbeiten.\n'
                '3. Das Produkt ist ein Racemat; die Reduktion erzeugt ein '
                'neues\n'
                '   Stereozentrum ohne Bevorzugung einer Konfiguration.'
            ),
            'hazards': (
                'Natriumborhydrid entwickelt mit Wasser und Säuren entzündbaren'
                '\n'
                'Wasserstoff, ist giftig bei Verschlucken, verursacht schwere\n'
                'Verätzungen und kann die Fruchtbarkeit beeinträchtigen oder '
                'das Kind im\n'
                'Mutterleib schädigen; im Abzug mit Schutzhandschuhen und '
                'Schutzbrille\n'
                'einwiegen und bis zur Verwendung von Wasser fernhalten. '
                'Ethanol und\n'
                'Ethylacetat sind leicht entzündbar. Alle Borhydridreste vor '
                'der\n'
                'Entsorgung mit verdünnter Säure zersetzen. Die wässrigen '
                'Phasen\n'
                'neutralisieren und als wässrigen Abfall entsorgen; die '
                'organischen\n'
                'Filtrate als halogenfreien organischen Abfall sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                'Tatchell, A. R.\n'
                "   *Vogel's Textbook of Practical Organic Chemistry*, 5th ed.;"
                ' Longman:\n'
                '   Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0006',
        'title': 'Dibenzylidenaceton',
        'reaction_type': registry.TERM_ALDOL_CONDENSATION,
        'general': False,
        'authors': ['jkoch', 'klehmann'],
        'notebook': 'CE-1/4',
        'project': registry.TERM_FIRST_YEAR_PRACTICAL,
        'entries': [{'substrates': [registry.BENZALDEHYDE, registry.ACETONE],
          'products': [{'yield_percent': 85,
                        'substance': registry.DIBENZYLIDENEACETONE}],
          'signature': 'acetone + benzaldehyde >> dibenzylideneacetone'}],
        'reagents': [{'substance': registry.BENZALDEHYDE,
          'amount': 2.12,
          'unit': 'g',
          'note': '2,03 mL'},
         {'substance': registry.ACETONE,
          'amount': 0.581,
          'unit': 'g',
          'note': '0,735 mL'},
         {'substance': registry.SODIUM_HYDROXIDE,
          'amount': 2.0,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 17.0,
          'unit': 'mL',
          'note': 'und wenig zum Waschen'},
         {'substance': registry.ETHYL_ACETATE,
          'amount': None,
          'unit': '',
          'note': 'ca. 2,5 mL je g Rohprodukt'}],
        'scale': '10 mmol',
        'working_time': 2,
        'sections': {
            'summary': (
                '(1E,4E)-Dibenzylidenaceton (1,5-Diphenylpenta-1,4-dien-3-on) '
                'durch\n'
                'zweifache Claisen-Schmidt-Kondensation von Benzaldehyd mit '
                'Aceton in\n'
                'wässrig-ethanolischer Natronlauge. Das gelbe Produkt fällt aus'
                ' dem\n'
                'Reaktionsgemisch aus und wird aus Ethylacetat '
                'umkristallisiert. Dies\n'
                'sind Beispieldaten: Die Mengen folgen der Lehrbuchmethode, '
                'sind aber\n'
                'nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Das Natriumhydroxid (2,00 g, 50,0 mmol) in einem\n'
                '   100-mL-Erlenmeyerkolben in Wasser (20 mL) lösen, Ethanol '
                '(16 mL)\n'
                '   zugeben und die Lösung im Wasserbad auf 20 bis 25 °C '
                'abkühlen lassen\n'
                '   (Anmerkung 1).\n'
                '2. In einem kleinen Becherglas den Benzaldehyd (2,12 g, 2,03 '
                'mL,\n'
                '   20,0 mmol) mit dem Aceton (0,581 g, 0,735 mL, 10,0 mmol) '
                'mischen.\n'
                '3. Die Hälfte dieser Mischung zu der kräftig gerührten '
                'alkalischen\n'
                '   Lösung geben. Innerhalb einer Minute tritt eine gelbe '
                'Trübung auf,\n'
                '   und bald darauf bildet sich ein flockiger Niederschlag.\n'
                '4. Nach 15 Minuten den Rest der Mischung zugeben, das '
                'Becherglas mit\n'
                '   Ethanol (1 mL) nachspülen und weitere 30 Minuten rühren; '
                'das Bad\n'
                '   dabei auf 20 bis 25 °C halten (Anmerkung 2).\n'
                '5. Den gelben Feststoff absaugen und auf dem Filter mit '
                'reichlich\n'
                '   kaltem Wasser waschen, bis die Waschlösung auf '
                'Indikatorpapier\n'
                '   neutral reagiert (Anmerkung 3).'
            ),
            'workup': (
                'Den Feststoff auf dem Filter trocken pressen und an der Luft '
                'trocknen,\n'
                'dann aus heißem Ethylacetat umkristallisieren, mit etwa 2,5 mL'
                '\n'
                'Lösungsmittel je Gramm Rohprodukt. Die Lösung auf '
                'Raumtemperatur und\n'
                'dann im Eisbad abkühlen, die Kristalle absaugen, mit wenig '
                'eiskaltem\n'
                'Ethanol waschen und an der Luft trocknen. Erwartete Ausbeute '
                '1,99 g\n'
                '(8,50 mmol, 85 %).'
            ),
            'characterization': (
                'Hellgelbe Kristalle. Den Schmelzpunkt bestimmen. Das '
                'IR-Spektrum (ATR)\n'
                'zeigt die C=O-Valenzschwingung des konjugierten Ketons bei '
                'etwa\n'
                '1650 cm⁻¹. Erwartete ¹H-NMR-Signale (CDCl₃): δ 7,75 (d, J = '
                '15,9 Hz,\n'
                '2H), 7,62 (m, 4H), 7,42 (m, 6H), 7,10 (d, J = 15,9 Hz, 2H). '
                'Die große\n'
                'Kopplungskonstante der vinylischen Dubletts belegt die\n'
                '(E,E)-Konfiguration.'
            ),
            'notes': (
                '1. Die Temperatur unter 30 °C halten. Wärmere Gemische geben '
                'ein\n'
                '   klebriges, durch harzige Nebenprodukte verunreinigtes '
                'Produkt.\n'
                '2. Die Zugabe von Aldehyd und Keton in zwei Portionen begrenzt'
                ' die\n'
                '   Bildung von Benzalaceton, dem Produkt einer einfachen '
                'Kondensation.\n'
                '3. Reste von Natriumhydroxid lassen das Produkt beim Lagern '
                'dunkel\n'
                '   werden; deshalb gründlich waschen.'
            ),
            'hazards': (
                'Natronlauge verursacht schwere Verätzungen von Haut und Augen;'
                '\n'
                'Schutzhandschuhe und Schutzbrille tragen. Benzaldehyd ist\n'
                'gesundheitsschädlich bei Verschlucken. Aceton, Ethanol und '
                'Ethylacetat\n'
                'sind leicht entzündbar; von Flammen und Heizplatten '
                'fernhalten.\n'
                'Dibenzylidenaceton kann Haut und Augen reizen. Das alkalische '
                'Filtrat\n'
                'und die Waschlösungen mit verdünnter Säure neutralisieren und '
                'als\n'
                'wässrigen Abfall entsorgen. Die Mutterlauge der '
                'Umkristallisation als\n'
                'halogenfreien organischen Abfall sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                'Tatchell, A. R.\n'
                "   *Vogel's Textbook of Practical Organic Chemistry*, 5th ed.;"
                ' Longman:\n'
                '   Harlow, 1989.\n'
                '2. Conard, C. R.; Dolliver, M. A. Dibenzalacetone. *Org. '
                'Synth.* 1932,\n'
                '   12, 22.'
            ),
        },
    },
    {
        'id': 'OSDB-0007',
        'title': 'Zimtsäureethylester',
        'reaction_type': registry.TERM_OLEFINATION,
        'general': False,
        'authors': ['aschmidt'],
        'notebook': 'AE-2/11',
        'project': registry.TERM_CINNAMATES,
        'entries': [{'substrates': [registry.BENZALDEHYDE,
                         registry.ETHYL_TRIPHENYLPHOSPHORANYLIDENE_ACETATE],
          'products': [{'yield_percent': 80,
                        'substance': registry.ETHYL_CINNAMATE}],
          'signature': 'benzaldehyde + '
                       'ethyl-triphenylphosphoranylidene-acetate >> '
                       'ethyl-cinnamate'}],
        'reagents': [{'substance': registry.BENZALDEHYDE,
          'amount': 0.531,
          'unit': 'g',
          'note': '0,509 mL'},
         {'substance': registry.ETHYL_TRIPHENYLPHOSPHORANYLIDENE_ACETATE,
          'amount': 2.09,
          'unit': 'g',
          'note': ''},
         {'substance': registry.HEPTANE,
          'amount': 15.0,
          'unit': 'mL',
          'note': '2 × 5 mL und bei Bedarf 5 mL'}],
        'scale': '5 mmol',
        'working_time': 5,
        'inert_atmosphere': True,
        'sections': {
            'summary': (
                '(E)-Zimtsäureethylester durch lösungsmittelfreie '
                'Wittig-Olefinierung\n'
                'von Benzaldehyd mit dem stabilisierten Ylid\n'
                '(Triphenylphosphoranyliden)essigsäureethylester bei '
                'Raumtemperatur. Der\n'
                'Ester wird durch Digerieren mit Heptan vom '
                'Triphenylphosphanoxid\n'
                'getrennt. Das Produkt ist das Edukt von OSDB-0008. Dies sind\n'
                'Beispieldaten: Die Mengen folgen der Lehrbuchmethode, sind '
                'aber nicht\n'
                'experimentell überprüft.'
            ),
            'procedure': (
                '1. Den (Triphenylphosphoranyliden)essigsäureethylester (2,09 '
                'g,\n'
                '   6,00 mmol) in einen 25-mL-Erlenmeyerkolben mit kleinem\n'
                '   Magnetrührstab einwiegen.\n'
                '2. Den Benzaldehyd (0,531 g, 0,509 mL, 5,00 mmol) mit einer\n'
                '   Messpipette direkt auf den Feststoff geben (Anmerkung 1).\n'
                '3. Die Paste 20 Minuten bei Raumtemperatur rühren und dabei '
                'die Wände\n'
                '   von Zeit zu Zeit mit einem Spatel abkratzen. Mit '
                'fortschreitender\n'
                '   Reaktion wird das Gemisch zu einem dicken, fast homogenen '
                'Brei\n'
                '   (Anmerkung 2).\n'
                '4. Heptan (15 mL) zugeben und 5 Minuten kräftig rühren. Der '
                'Ester löst\n'
                '   sich, und Triphenylphosphanoxid bleibt als weißes Pulver '
                'zurück.\n'
                '5. Die Suspension durch einen kleinen Wattebausch in einer\n'
                '   Pasteurpipette oder durch ein Faltenfilter filtrieren und '
                'den\n'
                '   Feststoff mit zwei Portionen Heptan zu 5 mL nachwaschen\n'
                '   (Anmerkung 3).'
            ),
            'workup': (
                'Die vereinigten Heptanfiltrate am Rotationsverdampfer '
                'eindampfen (Bad\n'
                '40 °C). Scheidet sich aus dem Rückstand weiterer weißer '
                'Feststoff ab,\n'
                'diesen in Heptan (5 mL) aufnehmen, erneut filtrieren und '
                'eindampfen. Das\n'
                'Produkt bleibt als farbloses bis hellgelbes Öl zurück. '
                'Erwartete\n'
                'Ausbeute 0,705 g (4,00 mmol, 80 %).'
            ),
            'characterization': (
                'Farbloses bis hellgelbes Öl mit süßem, balsamischem Geruch. '
                'Das\n'
                'E/Z-Verhältnis aus dem ^1^H-NMR-Spektrum bestimmen. Erwartete '
                'Signale des\n'
                '(E)-Isomers (CDCl~3~): δ 7,69 (d, J = 16,0 Hz, 1H), 7,55–7,50 '
                '(m, 2H),\n'
                '7,40–7,36 (m, 3H), 6,44 (d, J = 16,0 Hz, 1H), 4,27 (q, J = 7,1'
                ' Hz,\n'
                '2H), 1,34 (t, J = 7,1 Hz, 3H). Beim (Z)-Isomer haben die '
                'vinylischen\n'
                'Dubletts eine kleinere Kopplungskonstante von etwa 12,5 Hz. '
                'Das\n'
                'IR-Spektrum (Film) zeigt die C=O-Valenzschwingung des '
                'konjugierten\n'
                'Esters bei etwa 1710 cm^-1^ und die C=C-Valenzschwingung bei '
                'etwa\n'
                '1637 cm^-1^.'
            ),
            'notes': (
                '1. Benzaldehyd oxidiert an der Luft zu Benzoesäure; eine '
                'frisch\n'
                '   geöffnete oder kürzlich destillierte Probe verwenden.\n'
                '2. Stabilisierte Ylide reagieren mit Aldehyden ohne '
                'Lösungsmittel und\n'
                '   ohne starke Base und liefern überwiegend das (E)-Alken.\n'
                '3. Triphenylphosphanoxid ist in kaltem Heptan fast unlöslich; '
                'darauf\n'
                '   beruht diese einfache Trennung.'
            ),
            'hazards': (
                'Benzaldehyd ist gesundheitsschädlich bei Verschlucken. Das '
                'Ylid reizt\n'
                'Haut, Augen und Atemwege; im Abzug einwiegen. Heptan ist '
                'leicht\n'
                'entzündbar, kann Schläfrigkeit verursachen und kann bei '
                'Verschlucken und\n'
                'Eindringen in die Atemwege tödlich sein; von Zündquellen '
                'fernhalten.\n'
                'Triphenylphosphanoxid ist gesundheitsschädlich bei '
                'Verschlucken. Das\n'
                'Triphenylphosphanoxid als festen organischen Abfall und das\n'
                'Heptandestillat als halogenfreien organischen Abfall sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                'Tatchell, A. R.\n'
                "   *Vogel's Textbook of Practical Organic Chemistry*, 5th ed.;"
                ' Longman:\n'
                '   Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0008',
        'title': 'Zimtsäure',
        'reaction_type': registry.TERM_HYDROLYSIS,
        'general': False,
        'authors': ['aschmidt', 'tbauer'],
        'notebook': 'AE-2/12',
        'project': registry.TERM_CINNAMATES,
        'entries': [{'substrates': [registry.ETHYL_CINNAMATE],
          'products': [{'yield_percent': 90,
                        'substance': registry.CINNAMIC_ACID}],
          'signature': 'ethyl-cinnamate >> cinnamic-acid'}],
        'reagents': [{'substance': registry.ETHYL_CINNAMATE,
          'amount': 0.529,
          'unit': 'g',
          'note': '0,504 mL'},
         {'substance': registry.SODIUM_HYDROXIDE,
          'amount': 0.36,
          'unit': 'g',
          'note': ''},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': 1.0,
          'unit': 'mL',
          'note': '37 % (12,1 M)'},
         {'substance': registry.ETHANOL,
          'amount': 5.0,
          'unit': 'mL',
          'note': 'und etwas zum Umkristallisieren'}],
        'scale': '3 mmol',
        'sections': {
            'summary': (
                '(E)-Zimtsäure durch Verseifung von (E)-Zimtsäureethylester, '
                'dem Produkt\n'
                'von OSDB-0007, mit wässriger Natronlauge in Ethanol unter '
                'Rückfluss und\n'
                'anschließendes Ansäuern mit Salzsäure, wie in OSDB-0001. Dies '
                'sind\n'
                'Beispieldaten: Die Mengen folgen der Lehrbuchmethode, sind '
                'aber nicht\n'
                'experimentell überprüft.'
            ),
            'procedure': (
                '1. Das Natriumhydroxid (0,360 g, 9,00 mmol) in einem '
                '50-mL-Rundkolben\n'
                '   in Wasser (5 mL) lösen und Ethanol (5 mL) und einen '
                'Magnetrührstab\n'
                '   zugeben.\n'
                '2. Den (E)-Zimtsäureethylester (0,529 g, 0,504 mL, 3,00 mmol) '
                'zugeben.\n'
                '   Der Ester bildet zunächst ölige Tröpfchen.\n'
                '3. Einen Rückflusskühler aufsetzen und das Gemisch 30 Minuten '
                'unter\n'
                '   schwachem Rückfluss erhitzen, bis die Tröpfchen '
                'verschwunden sind und\n'
                '   die Lösung homogen ist (Anmerkung 1).\n'
                '4. Den Kolben abkühlen lassen, die Lösung unter Nachspülen mit'
                ' Wasser\n'
                '   (10 mL) in ein 100-mL-Becherglas überführen und das '
                'Becherglas im\n'
                '   Eisbad kühlen.\n'
                '5. Unter Rühren die konzentrierte Salzsäure (1,00 mL, 12,1 '
                'mmol)\n'
                '   zutropfen, bis das Gemisch stark sauer ist (pH 1 bis 2 auf\n'
                '   Indikatorpapier). Zimtsäure fällt als voluminöser weißer '
                'Feststoff\n'
                '   aus (Anmerkung 2).\n'
                '6. Die Suspension 15 Minuten im Eisbad stehen lassen, damit '
                'die Fällung\n'
                '   vollständig wird.'
            ),
            'workup': (
                'Den Feststoff absaugen und mit zwei Portionen eiskaltem Wasser'
                ' (je\n'
                '5 mL) waschen. Aus heißem Wasser mit etwas Ethanol '
                'umkristallisieren,\n'
                'langsam und dann im Eisbad abkühlen, absaugen und die '
                'Kristalle an der\n'
                'Luft bis zur Massenkonstanz trocknen. Erwartete Ausbeute 0,400'
                ' g\n'
                '(2,70 mmol, 90 %).'
            ),
            'characterization': (
                'Farblose Kristalle. Den Schmelzpunkt bestimmen. Das '
                'IR-Spektrum (ATR)\n'
                'zeigt eine breite O–H-Bande der Carbonsäure von etwa 3300 bis\n'
                '2500 cm⁻¹, die konjugierte C=O-Valenzschwingung bei etwa 1680 '
                'cm⁻¹ und\n'
                'keine Ester-C=O-Bande bei etwa 1710 cm⁻¹. Erwartete '
                '¹H-NMR-Signale\n'
                '(DMSO-d₆): δ 12,4 (br s, 1H, CO₂H), 7,70–7,64 (m, 2H), 7,58 '
                '(d,\n'
                'J = 16,0 Hz, 1H), 7,44–7,38 (m, 3H), 6,53 (d, J = 16,0 Hz, '
                '1H).'
            ),
            'notes': (
                '1. Ethanol hält den Ester in Lösung, sodass die Hydrolyse '
                'schnell\n'
                '   verläuft; Ethanol ist zugleich das Nebenprodukt und bleibt '
                'im\n'
                '   Filtrat.\n'
                '2. Die Säure langsam zugeben: Die Neutralisation ist exotherm,'
                ' und eine\n'
                '   warme Suspension gibt kleinere, weniger reine Kristalle.\n'
                '3. Die Doppelbindung behält unter diesen Bedingungen ihre\n'
                '   (E)-Konfiguration.'
            ),
            'hazards': (
                'Natriumhydroxid und konzentrierte Salzsäure verursachen '
                'schwere\n'
                'Verätzungen von Haut und Augen; Schutzhandschuhe und '
                'Schutzbrille tragen\n'
                'und die Säure wegen ihrer Dämpfe im Abzug zugeben. Ethanol ist'
                ' leicht\n'
                'entzündbar; mit einem Heizpilz oder Wasserbad erhitzen, nie '
                'über einer\n'
                'Flamme. Zimtsäure reizt Haut und Augen. Das saure Filtrat vor '
                'der\n'
                'Entsorgung als wässriger Abfall neutralisieren und die '
                'Mutterlauge der\n'
                'Umkristallisation als wässrigen Abfall sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                'Tatchell, A. R.\n'
                "   *Vogel's Textbook of Practical Organic Chemistry*, 5th ed.;"
                ' Longman:\n'
                '   Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0009',
        'title': 'Sekundäre Benzylalkohole durch Reduktion mit Natriumborhydrid',
        'reaction_type': registry.TERM_REDUCTION,
        'general': True,
        'authors': ['mwolf'],
        'notebook': 'CE-3/1',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.SUBSTANCE_4_ACETYLBIPHENYL],
          'products': [{'yield_percent': 90,
                        'substance': registry.SUBSTANCE_1_BIPHENYL_4_YL_ETHANOL}],
          'signature': '4-acetylbiphenyl >> 1-biphenyl-4-yl-ethanol'},
         {'substrates': [registry.ACETOPHENONE],
          'products': [{'yield_percent': 85,
                        'substance': registry.SUBSTANCE_1_PHENYLETHANOL}],
          'signature': 'acetophenone >> 1-phenylethanol'},
         {'substrates': [registry.SUBSTANCE_4_BROMOACETOPHENONE],
          'products': [{'yield_percent': 88,
                        'substance': registry.SUBSTANCE_1_4_BROMOPHENYL_ETHANOL}],
          'signature': '4-bromoacetophenone >> 1-4-bromophenyl-ethanol'}],
        'reagents': [{'substance': registry.SUBSTANCE_4_ACETYLBIPHENYL,
          'amount': 1.96,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_BOROHYDRIDE,
          'amount': 0.227,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 40.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.ETHYL_ACETATE,
          'amount': None,
          'unit': '',
          'note': '2 × 30 mL und etwas zum Umkristallisieren und für DC'},
         {'substance': registry.HEPTANE,
          'amount': None,
          'unit': '',
          'note': 'etwas zum Umkristallisieren und für DC'},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '1 M, etwa 10 mL'},
         {'substance': registry.SODIUM_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': 'gesättigte Lösung, 30 mL'},
         {'substance': registry.SODIUM_SULFATE,
          'amount': None,
          'unit': '',
          'note': 'nach Bedarf'}],
        'scale': '10 mmol',
        'working_time': 3.5,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Eine allgemeine Vorschrift für die Reduktion von '
                'Arylmethylketonen zu\n'
                'den racemischen sekundären Benzylalkoholen mit '
                'Natriumborhydrid in\n'
                'Ethanol bei Raumtemperatur, gefolgt von saurem Quenchen und '
                'Extraktion.\n'
                'Die Tabelle des Anwendungsbereichs führt drei Ketone auf, '
                'darunter\n'
                '4-Acetylbiphenyl, das Produkt von OSDB-0004, das den Alkohol '
                'von\n'
                'OSDB-0005 liefert. Dies sind Beispieldaten: Die Mengen folgen '
                'der\n'
                'Lehrbuchmethode, sind aber nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Das Keton (Eintrag 1: 4-Acetylbiphenyl, 1,96 g, 10,0 mmol) '
                'in einem\n'
                '   100-mL-Erlenmeyerkolben mit Magnetrührstab in Ethanol (40 '
                'mL) lösen,\n'
                '   falls nötig unter leichtem Erwärmen, und die Lösung dann '
                'auf\n'
                '   Raumtemperatur abkühlen. Etwas Keton kann wieder '
                'auskristallisieren;\n'
                '   das schadet nicht.\n'
                '2. Den Kolben in ein Wasserbad von Raumtemperatur stellen und '
                'das\n'
                '   Natriumborhydrid (0,227 g, 6,00 mmol) in vier kleinen '
                'Portionen\n'
                '   innerhalb von 5 Minuten zugeben (Anmerkung 1).\n'
                '3. Das Gemisch so lange bei Raumtemperatur rühren, wie die '
                'Tabelle des\n'
                '   Anwendungsbereichs für das Keton angibt, bei Eintrag 1 30 '
                'Minuten\n'
                '   (Anmerkung 2).\n'
                '4. Dünnschichtchromatographisch prüfen (Kieselgel, '
                'Heptan–Ethylacetat\n'
                '   3:1, UV bei 254 nm), dass kein Keton mehr vorhanden ist; '
                'der Alkohol\n'
                '   läuft tiefer als das Keton.\n'
                '5. Den Kolben im Eisbad kühlen und 1 M Salzsäure zutropfen '
                '(etwa\n'
                '   10 mL), bis die Gasentwicklung aufhört und das Gemisch auf\n'
                '   Indikatorpapier gerade sauer reagiert (Anmerkung 3).\n'
                '6. Bei einem homologen Keton die Schritte 1 bis 5 im Maßstab '
                'seines\n'
                '   Eintrags wiederholen (10 mmol, sofern die Tabelle keinen '
                'anderen\n'
                '   angibt), mit 0,6 Äquivalenten Natriumborhydrid und der '
                'Rührzeit\n'
                '   seines Eintrags.'
            ),
            'workup': (
                'Den größten Teil des Ethanols am Rotationsverdampfer entfernen'
                ' (Bad\n'
                '40 °C), Wasser (40 mL) zugeben und das Produkt mit zwei '
                'Portionen\n'
                'Ethylacetat zu 30 mL extrahieren. Die vereinigten Extrakte mit'
                '\n'
                'gesättigter Natriumchlorid-Lösung (30 mL) waschen, über '
                'wasserfreiem\n'
                'Natriumsulfat trocknen, filtrieren und eindampfen. Den weißen '
                'Feststoff\n'
                'von Eintrag 1 aus wenig heißem Heptan mit etwas Ethylacetat\n'
                'umkristallisieren, im Eisbad abkühlen, absaugen und an der '
                'Luft\n'
                'trocknen. Erwartete Ausbeute für Eintrag 1: 1,78 g (9,00 mmol,'
                ' 90 %).'
            ),
            'characterization': (
                'Bei einem festen Produkt den Schmelzpunkt bestimmen. Das '
                'IR-Spektrum\n'
                '(ATR) jedes Produkts zeigt eine breite O–H-Valenzschwingung '
                'bei etwa\n'
                '3350 cm⁻¹ und keine C=O-Valenzschwingung des Ketons bei etwa\n'
                '1675 cm⁻¹, was es vom Edukt unterscheidet. Das ¹H-NMR-Spektrum'
                ' (CDCl₃)\n'
                'jedes Produkts zeigt für die CH(OH)CH₃-Gruppe ein Quartett bei'
                ' etwa\n'
                'δ 4,9 (1H) und ein Duplett bei etwa δ 1,5 (3H); für Eintrag 1 '
                'werden\n'
                'erwartet: δ 7,62–7,55 (m, 4H), 7,48–7,40 (m, 4H), 7,34 (t, '
                '1H), 4,96\n'
                '(q, J = 6,4 Hz, 1H), 1,85 (br s, 1H, OH), 1,55 (d, J = 6,4 Hz,'
                ' 3H).'
            ),
            'notes': (
                '1. Ein Mol Borhydrid kann bis zu vier Mol Keton reduzieren, '
                '0,6\n'
                '   Äquivalente sind also ein reichlicher Überschuss. Die '
                'portionsweise\n'
                '   Zugabe hält die leichte Erwärmung und die '
                'Wasserstoffentwicklung\n'
                '   unter Kontrolle.\n'
                '2. Die Zeiten der Tabelle des Anwendungsbereichs sind die '
                'Rührzeiten von\n'
                '   Schritt 3. Den Verlauf wie in Schritt 4 '
                'dünnschichtchromatographisch\n'
                '   verfolgen und länger rühren, wenn noch Keton vorhanden ist.'
                '\n'
                '3. Die Säure zerstört das überschüssige Borhydrid und '
                'hydrolysiert die\n'
                '   Borsäureester. Dabei entsteht Wasserstoff; im Abzug und '
                'fern von\n'
                '   Flammen arbeiten.\n'
                '4. Die Produkte sind Racemate; die Reduktion erzeugt ein neues'
                '\n'
                '   Stereozentrum ohne Bevorzugung einer Konfiguration.'
            ),
            'hazards': (
                'Natriumborhydrid entwickelt mit Wasser und Säuren entzündbaren'
                '\n'
                'Wasserstoff, ist giftig bei Verschlucken, verursacht schwere\n'
                'Verätzungen und kann die Fruchtbarkeit beeinträchtigen oder '
                'das Kind im\n'
                'Mutterleib schädigen; im Abzug mit Schutzhandschuhen und '
                'Schutzbrille\n'
                'einwiegen und bis zur Verwendung von Wasser fernhalten. '
                'Ethanol und\n'
                'Ethylacetat sind leicht entzündbar. Alle Borhydridreste vor '
                'der\n'
                'Entsorgung mit verdünnter Säure zersetzen. Die wässrigen '
                'Phasen\n'
                'neutralisieren und als wässrigen Abfall entsorgen; die '
                'organischen\n'
                'Filtrate als halogenfreien organischen Abfall sammeln, die '
                'Filtrate von\n'
                'Eintrag 3 enthalten jedoch Brom und gehören in den '
                'halogenhaltigen\n'
                'organischen Abfall.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                'Tatchell, A. R.\n'
                "   *Vogel's Textbook of Practical Organic Chemistry*, 5th ed.;"
                ' Longman:\n'
                '   Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0010',
        'title': 'Benzoin aus Benzaldehyd',
        'reaction_type': registry.TERM_BENZOIN_CONDENSATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/40',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.BENZALDEHYDE],
          'products': [{'yield_percent': 70,
                        'substance': registry.BENZOIN}],
          'signature': 'benzaldehyde >> benzoin'}],
        'reagents': [{'substance': registry.BENZALDEHYDE,
          'amount': 2.122,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_HYDROXIDE,
          'amount': 0.08,
          'unit': 'g',
          'note': ''},
         {'substance': registry.THIAMINE_HYDROCHLORIDE,
          'amount': 0.337,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 10.0,
          'unit': 'mL',
          'note': 'zusätzlich zum Umkristallisieren'}],
        'scale': '20 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Die thiaminkatalysierte Kondensation von Benzaldehyd liefert '
                'Benzoin. Dies sind Beispieldaten; die Mengen sind nicht '
                'experimentell überprüft.'
            ),
            'procedure': (
                '1. Thiaminhydrochlorid in einem Kolben in 2 mL Wasser lösen.\n'
                '2. Ethanol zugeben und die Lösung im Eisbad kühlen.\n'
                '3. Natriumhydroxid in 2 mL Wasser lösen und unter Rühren '
                'langsam zugeben.\n'
                '4. Benzaldehyd zur kalten Mischung geben.\n'
                '5. Einen Rückflusskühler aufsetzen und die gerührte Mischung '
                '90 Minuten auf etwa 60 °C erwärmen.\n'
                '6. Auf Raumtemperatur und dann im Eisbad abkühlen.'
            ),
            'workup': (
                'Den Feststoff absaugen und mit kaltem Wasser waschen. Aus '
                'wässrigem Ethanol umkristallisieren, abkühlen, absaugen und '
                'trocknen. Erwartete Ausbeute: 1,49 g (7,00 mmol, 70 %).'
            ),
            'characterization': (
                'Weiße bis hellgelbe Kristalle; erwartete IR-Banden bei etwa '
                '3400 (O–H) und 1680 cm⁻¹ (C=O).'
            ),
            'notes': (
                '1. Die Katalysatormischung während der Basenzugabe kalt '
                'halten.\n'
                '2. Vor dem Eisbad langsam abkühlen lassen.\n'
                '3. Zwei Moleküle Benzaldehyd ergeben ein Molekül Benzoin.'
            ),
            'hazards': (
                'Benzaldehyd: gesundheitsschädlich beim Verschlucken; '
                'hautreizend; Natriumhydroxid: verursacht schwere Verätzungen '
                'und Augenschäden; Thiaminhydrochlorid: Staub kann Augen und '
                'Atemwege reizen; Ethanol: leicht entzündbar; augenreizend; '
                'Benzoin: kann Haut und Augen reizen. Im Abzug arbeiten; '
                'Schutzhandschuhe und Schutzbrille tragen. Die alkoholischen '
                'Filtrate als organischen Abfall und die wässrigen '
                'Waschlösungen getrennt sammeln.'
            ),
            'references': (
                '1. Pavia, D. L.; Lampman, G. M.; Kriz, G. S.; Engel, R. G. A '
                'Small Scale Approach to Organic Laboratory Techniques, 3rd '
                'ed.; Brooks/Cole: Belmont, 2011.'
            ),
        },
    },
    {
        'id': 'OSDB-0011',
        'title': 'Benzil aus Benzoin',
        'reaction_type': registry.TERM_OXIDATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/41',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.BENZOIN],
          'products': [{'yield_percent': 70,
                        'substance': registry.BENZIL}],
          'signature': 'benzoin >> benzil'}],
        'reagents': [{'substance': registry.BENZOIN,
          'amount': 2.122,
          'unit': 'g',
          'note': ''},
         {'substance': registry.AMMONIUM_NITRATE,
          'amount': 2.001,
          'unit': 'g',
          'note': ''},
         {'substance': registry.COPPER_II_ACETATE,
          'amount': 0.046,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ACETIC_ACID,
          'amount': 8.0,
          'unit': 'mL',
          'note': ''}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Benzoin wird mit Ammoniumnitrat und Kupfer(II)-acetat zu '
                'Benzil oxidiert. Dies sind Beispieldaten; die Mengen sind '
                'nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Benzoin und Ammoniumnitrat in einen Kolben geben.\n'
                '2. Essigsäure und 2 mL Wasser, danach Kupfer(II)-acetat '
                'zugeben.\n'
                '3. Einen Rückflusskühler aufsetzen und die Mischung rühren.\n'
                '4. Im Abzug 90 Minuten unter Rückfluss erhitzen.\n'
                '5. Die Mischung auf Raumtemperatur abkühlen lassen.\n'
                '6. Unter Rühren langsam Wasser zugeben und im Eisbad kühlen.'
            ),
            'workup': (
                'Den gelben Feststoff absaugen, mit kaltem Wasser waschen und '
                'an der Luft trocknen. Erwartete Ausbeute: 1,47 g (7,00 mmol, '
                '70 %).'
            ),
            'characterization': (
                'Gelbe Kristalle; erwartete IR-Absorption bei etwa 1660 cm⁻¹ '
                'für das konjugierte Diketon.'
            ),
            'notes': (
                '1. Der Kühler muss zur Atmosphäre offen bleiben.\n'
                '2. Vor dem Verdünnen abkühlen lassen.\n'
                '3. Kupferhaltige Filtrate getrennt sammeln.'
            ),
            'hazards': (
                'Benzoin: kann Haut und Augen reizen; Ammoniumnitrat: '
                'brandfördernd; kann Feuer verstärken; Kupfer(II)-acetat: '
                'gesundheitsschädlich beim Verschlucken; giftig für '
                'Wasserorganismen; Essigsäure: entzündbar und ätzend; Benzil: '
                'kann Haut und Augen reizen. Im Abzug arbeiten; '
                'Schutzhandschuhe und Schutzbrille tragen. Kupferhaltige '
                'wässrige Filtrate als schwermetallhaltigen Abfall sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0012',
        'title': 'Benzilsäure aus Benzil',
        'reaction_type': registry.TERM_REARRANGEMENT,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/42',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.BENZIL],
          'products': [{'yield_percent': 70,
                        'substance': registry.BENZILIC_ACID}],
          'signature': 'benzil >> benzilic-acid'}],
        'reagents': [{'substance': registry.BENZIL,
          'amount': 2.102,
          'unit': 'g',
          'note': ''},
         {'substance': registry.POTASSIUM_HYDROXIDE,
          'amount': 1.122,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 15.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '2 M, 15 mL'}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Benzil wird mit Kaliumhydroxid in wässrigem Ethanol zu '
                'Benzilsäure umgelagert. Dies sind Beispieldaten; die Mengen '
                'sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Kaliumhydroxid in 3 mL Wasser lösen.\n'
                '2. Benzil und Ethanol in einen Kolben geben und die '
                'Basenlösung zugeben.\n'
                '3. Einen Rückflusskühler aufsetzen und die Mischung rühren.\n'
                '4. 45 Minuten unter Rückfluss erhitzen.\n'
                '5. Auf Raumtemperatur abkühlen und 20 mL Wasser zugeben.\n'
                '6. 2 M Salzsäure langsam bis zur sauren Reaktion auf '
                'Indikatorpapier zugeben und im Eisbad kühlen.'
            ),
            'workup': (
                'Den Niederschlag absaugen, mit kaltem Wasser waschen und '
                'trocknen. Erwartete Ausbeute: 1,60 g (7,00 mmol, 70 %).'
            ),
            'characterization': (
                'Weiße Kristalle; erwartete IR-Banden bei etwa 3400 (O–H) und '
                '1700 cm⁻¹ (Carbonsäure-C=O).'
            ),
            'notes': (
                '1. Die Säure langsam zugeben, um die Erwärmung zu begrenzen.\n'
                '2. Den pH-Wert nach gründlichem Mischen prüfen.\n'
                '3. Kühlen fördert die Kristallisation der Säure.'
            ),
            'hazards': (
                'Benzil: kann Haut und Augen reizen; Kaliumhydroxid: ätzend; '
                'verursacht schwere Verätzungen; Ethanol: leicht entzündbar; '
                'augenreizend; Chlorwasserstoff: saure Lösung reizt oder '
                'verätzt Haut und Augen; Benzilsäure: kann Haut und Augen '
                'reizen. Im Abzug arbeiten; Schutzhandschuhe und Schutzbrille '
                'tragen. Saure wässrige Filtrate und ethanolhaltige '
                'Flüssigkeiten in geeigneten gekennzeichneten Behältern '
                'sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0013',
        'title': 'Tetraphenylcyclopentadienon aus Benzil',
        'reaction_type': registry.TERM_ALDOL_CONDENSATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/43',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.BENZIL,
                         registry.SUBSTANCE_1_3_DIPHENYLACETONE],
          'products': [{'yield_percent': 70,
                        'substance': registry.TETRAPHENYLCYCLOPENTADIENONE}],
          'signature': '1-3-diphenylacetone + benzil >> '
                       'tetraphenylcyclopentadienone'}],
        'reagents': [{'substance': registry.BENZIL,
          'amount': 1.051,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SUBSTANCE_1_3_DIPHENYLACETONE,
          'amount': 1.104,
          'unit': 'g',
          'note': ''},
         {'substance': registry.POTASSIUM_HYDROXIDE,
          'amount': 0.056,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 20.0,
          'unit': 'mL',
          'note': ''}],
        'scale': '5 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Benzil und 1,3-Diphenylaceton kondensieren zu '
                'Tetraphenylcyclopentadienon. Dies sind Beispieldaten; die '
                'Mengen sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Benzil und 1,3-Diphenylaceton in einen Kolben geben.\n'
                '2. Den größten Teil des Ethanols zugeben und einen '
                'Rückflusskühler aufsetzen.\n'
                '3. Unter Rühren erwärmen, bis sich die Feststoffe lösen.\n'
                '4. Kaliumhydroxid in wenig Wasser lösen und zur warmen Lösung '
                'geben.\n'
                '5. 15 Minuten unter Rückfluss erhitzen.\n'
                '6. Auf Raumtemperatur und dann im Eisbad abkühlen.'
            ),
            'workup': (
                'Die Kristalle absaugen, mit dem übrigen kalten Ethanol waschen'
                ' und trocknen. Erwartete Ausbeute: 1,35 g (3,50 mmol, 70 %).'
            ),
            'characterization': (
                'Tiefviolette Kristalle; erwartete IR-Absorption bei etwa 1700 '
                'cm⁻¹ für die Carbonylgruppe.'
            ),
            'notes': (
                '1. Etwas Ethanol zum Waschen zurückhalten.\n'
                '2. Die intensive Farbe zeigt die Produktbildung an.\n'
                '3. Nach der Reaktion nicht unnötig lange erhitzen.'
            ),
            'hazards': (
                'Benzil: kann Haut und Augen reizen; 1,3-Diphenylaceton: kann '
                'Haut und Augen reizen; Kaliumhydroxid: ätzend; verursacht '
                'schwere Verätzungen; Ethanol: leicht entzündbar; augenreizend;'
                ' Tetraphenylcyclopentadienon: kann Haut und Augen reizen. Im '
                'Abzug arbeiten; Schutzhandschuhe und Schutzbrille tragen. '
                'Ethanolhaltige Filtrate als organischen Abfall sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0014',
        'title': 'Hexaphenylbenzol aus Tetraphenylcyclopentadienon',
        'reaction_type': registry.TERM_CYCLOADDITION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/44',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.TETRAPHENYLCYCLOPENTADIENONE,
                         registry.DIPHENYLACETYLENE],
          'products': [{'yield_percent': 70,
                        'substance': registry.HEXAPHENYLBENZENE}],
          'signature': 'diphenylacetylene + tetraphenylcyclopentadienone '
                       '>> hexaphenylbenzene'}],
        'reagents': [{'substance': registry.TETRAPHENYLCYCLOPENTADIENONE,
          'amount': 0.769,
          'unit': 'g',
          'note': ''},
         {'substance': registry.DIPHENYLACETYLENE,
          'amount': 0.392,
          'unit': 'g',
          'note': ''},
         {'substance': registry.BENZOPHENONE,
          'amount': 5.0,
          'unit': 'g',
          'note': ''},
         {'substance': registry.TOLUENE,
          'amount': None,
          'unit': '',
          'note': 'zum Verdünnen und Waschen nach Bedarf'},
         {'substance': registry.DIPHENYL_ETHER,
          'amount': None,
          'unit': '',
          'note': 'zum Umkristallisieren nach Bedarf'}],
        'scale': '2 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Tetraphenylcyclopentadienon und Diphenylacetylen bilden unter '
                'Kohlenmonoxidabspaltung Hexaphenylbenzol. Dies sind '
                'Beispieldaten; die Mengen sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Tetraphenylcyclopentadienon, Diphenylacetylen und '
                'Benzophenon in einen Kolben geben.\n'
                '2. Einen Kühler an der offenen Apparatur in einem '
                'funktionsfähigen Abzug anbringen.\n'
                '3. Die gerührte Mischung bei etwa 300 °C zum Rückfluss '
                'erhitzen.\n'
                '4. 90 Minuten unter Rückfluss halten; dabei entsteht '
                'Kohlenmonoxid.\n'
                '5. Die Heizung ausschalten und die Apparatur weit unter den '
                'Siedepunkt von Toluol abkühlen lassen.\n'
                '6. Die abgekühlte Mischung vorsichtig mit Toluol verdünnen.'
            ),
            'workup': (
                'Den Feststoff absaugen und mit Toluol waschen. Aus heißem '
                'Diphenylether umkristallisieren, abkühlen, absaugen und '
                'trocknen. Erwartete Ausbeute: 0,75 g (1,40 mmol, 70 %).'
            ),
            'characterization': (
                'Weiße Kristalle; aromatische ¹H-NMR-Signale werden bei δ '
                '6,5–7,2 erwartet.'
            ),
            'notes': (
                '1. Die Apparatur niemals verschließen: Es entsteht '
                'Kohlenmonoxid.\n'
                '2. Die heiße Apparatur bis zum Abkühlen im Abzug lassen.\n'
                '3. Nur wenig heißen Diphenylether zum Umkristallisieren '
                'verwenden.'
            ),
            'hazards': (
                'Kohlenmonoxid: giftiges Gas, das während der Reaktion '
                'entsteht; in den Abzug ableiten. Tetraphenylcyclopentadienon: '
                'Staub kann Haut und Augen reizen; Diphenylacetylen: kann Haut '
                'und Augen reizen; Benzophenon: gesundheitsschädlich beim '
                'Verschlucken; kann vermutlich Krebs erzeugen; kann die Organe '
                'bei längerer oder wiederholter Exposition schädigen; '
                'gewässergefährdend; Toluol: leicht entzündbar; '
                'gesundheitsschädlich beim Einatmen und kann vermutlich das '
                'Kind im Mutterleib schädigen; Diphenylether: '
                'gesundheitsschädlich beim Verschlucken; gewässergefährdend; '
                'Hexaphenylbenzol: kann Haut und Augen reizen. Im Abzug '
                'arbeiten; Schutzhandschuhe und Schutzbrille tragen. Toluol-, '
                'Benzophenon- und Diphenyletherfiltrate als organischen Abfall '
                'sammeln.'
            ),
            'references': '1. Fieser, L. F. Hexaphenylbenzene. Org. Synth. 1966, 46, 44.',
        },
    },
    {
        'id': 'OSDB-0015',
        'title': 'Biphenyl-4-carbonsäure durch Haloformoxidation',
        'reaction_type': registry.TERM_OXIDATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/45',
        'project': registry.TERM_BIARYLS,
        'entries': [{'substrates': [registry.SUBSTANCE_4_ACETYLBIPHENYL],
          'products': [{'yield_percent': 70,
                        'substance': registry.BIPHENYL_4_CARBOXYLIC_ACID}],
          'signature': '4-acetylbiphenyl >> biphenyl-4-carboxylic-acid'}],
        'reagents': [{'substance': registry.SUBSTANCE_4_ACETYLBIPHENYL,
          'amount': 1.962,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_HYPOCHLORITE,
          'amount': None,
          'unit': '',
          'note': '1 M wässrige Lösung, 50 mL'},
         {'substance': registry.SODIUM_HYDROXIDE,
          'amount': 0.8,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_HYDROGEN_SULFITE,
          'amount': None,
          'unit': '',
          'note': 'wässrige Lösung, nach Bedarf'},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '2 M, nach Bedarf'},
         {'substance': registry.ETHYL_ACETATE,
          'amount': None,
          'unit': '',
          'note': 'zum Waschen der alkalischen Lösung nach Bedarf'},
         {'substance': registry.HEPTANE,
          'amount': None,
          'unit': '',
          'note': 'etwas für DC'}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Die Haloformoxidation von 4-Acetylbiphenyl liefert '
                'Biphenyl-4-carbonsäure. Dies sind Beispieldaten; die Mengen '
                'sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Natriumhydroxid in der wässrigen Natriumhypochloritlösung '
                'lösen; die stark alkalische Lösung und 4-Acetylbiphenyl in '
                'einen Kolben geben.\n'
                '2. Im Abzug kräftig rühren und auf etwa 70 °C erwärmen.\n'
                '3. Die Temperatur halten und den Umsatz '
                'dünnschichtchromatographisch prüfen (Heptan–Ethylacetat 2:1).\n'
                '4. Abkühlen und wässrige Natriumhydrogensulfitlösung zugeben, '
                'bis restliches Oxidationsmittel zerstört ist.\n'
                '5. Die alkalische Mischung mit Ethylacetat waschen und die '
                'wässrige Phase abtrennen.\n'
                '6. Die wässrige Phase langsam mit 2 M Salzsäure ansäuern und '
                'im Eisbad kühlen.'
            ),
            'workup': (
                'Die ausgefallene Säure absaugen, mit kaltem Wasser waschen und'
                ' trocknen. Die organische Waschphase enthält Chloroform und '
                'gehört in den halogenhaltigen Abfall. Erwartete Ausbeute: 1,39'
                ' g (7,00 mmol, 70 %).'
            ),
            'characterization': (
                'Weißer Feststoff; erwartete IR-Banden bei etwa 1700 cm⁻¹ (C=O)'
                ' und eine breite Carbonsäure-O–H-Bande.'
            ),
            'notes': (
                '1. Kräftig rühren, um den Kontakt der Phasen zu verbessern.\n'
                '2. Vor dem Ansäuern restliches Hypochlorit zerstören, um '
                'Chlorfreisetzung zu vermeiden.\n'
                '3. Die Haloformreaktion bildet Chloroform; im Abzug arbeiten.'
            ),
            'hazards': (
                'Natriumhydroxid verursacht schwere Verätzungen und '
                'Augenschäden. Chloroform entsteht während der Reaktion; es ist'
                ' gesundheitsschädlich und krebsverdächtig. Heptan ist leicht '
                'entzündlich und umweltgefährlich. 4-Acetylbiphenyl: kann Haut '
                'und Augen reizen; Natriumhypochlorit: ätzendes '
                'Oxidationsmittel; setzt mit Säure Chlor frei; '
                'Natriumhydrogensulfit: gesundheitsschädlich beim Verschlucken;'
                ' setzt mit Säure Schwefeldioxid frei; Chlorwasserstoff: saure '
                'Lösung reizt oder verätzt Haut und Augen; Ethylacetat: leicht '
                'entzündbar; augenreizend; Biphenyl-4-carbonsäure: kann Haut '
                'und Augen reizen. Im Abzug arbeiten; Schutzhandschuhe und '
                'Schutzbrille tragen. Chloroformhaltige organische '
                'Waschlösungen als halogenhaltigen Abfall, wässrige Filtrate '
                'getrennt sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0016',
        'title': 'Biphenyl-4-carbonsäuremethylester',
        'reaction_type': registry.TERM_ESTERIFICATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/46',
        'project': registry.TERM_BIARYLS,
        'entries': [{'substrates': [registry.BIPHENYL_4_CARBOXYLIC_ACID],
          'products': [{'yield_percent': 70,
                        'substance': registry.METHYL_BIPHENYL_4_CARBOXYLATE}],
          'signature': 'biphenyl-4-carboxylic-acid >> '
                       'methyl-biphenyl-4-carboxylate'}],
        'reagents': [{'substance': registry.BIPHENYL_4_CARBOXYLIC_ACID,
          'amount': 1.982,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SULFURIC_ACID,
          'amount': 0.1,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.METHANOL,
          'amount': 30.0,
          'unit': 'mL',
          'note': ''}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Biphenyl-4-carbonsäure wird mit Methanol verestert. Dies sind '
                'Beispieldaten; die Mengen sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Biphenyl-4-carbonsäure mit Methanol in einen Kolben geben.\n'
                '2. Unter Rühren vorsichtig Schwefelsäure zugeben.\n'
                '3. Einen zur Atmosphäre offenen Rückflusskühler aufsetzen.\n'
                '4. Die Mischung 2 Stunden unter Rückfluss erhitzen.\n'
                '5. Auf Raumtemperatur abkühlen lassen.\n'
                '6. Unter Rühren langsam Wasser zugeben und die Mischung im '
                'Eisbad kühlen.'
            ),
            'workup': (
                'Den ausgefallenen Methylester absaugen, mit kaltem Wasser '
                'waschen und trocknen. Erwartete Ausbeute: 1,49 g (7,00 mmol, '
                '70 %).'
            ),
            'characterization': (
                'Weiße Kristalle; erwartete IR-Ester-C=O-Bande bei etwa 1720 '
                'cm⁻¹ und ¹H-NMR-Methoxysingulett bei etwa δ 3,9.'
            ),
            'notes': (
                '1. Die Säure vorsichtig zur gerührten Mischung geben.\n'
                '2. Zündquellen von Methanoldampf fernhalten.\n'
                '3. Für die Kristallisation vollständig abkühlen lassen.'
            ),
            'hazards': (
                'Biphenyl-4-carbonsäure: kann Haut und Augen reizen; '
                'Schwefelsäure: verursacht schwere Verätzungen und '
                'Augenschäden; Methanol: leicht entzündbar und giftig; '
                'verursacht Organschäden; Biphenyl-4-carbonsäuremethylester: '
                'kann Haut und Augen reizen. Im Abzug arbeiten; '
                'Schutzhandschuhe und Schutzbrille tragen. Das saure '
                'methanolische Filtrat als gekennzeichneten sauren organischen '
                'Abfall sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0017',
        'title': 'Biphenyl-4-ylmethanol aus Biphenyl-4-carbonsäuremethylester',
        'reaction_type': registry.TERM_REDUCTION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/47',
        'project': registry.TERM_BIARYLS,
        'entries': [{'substrates': [registry.METHYL_BIPHENYL_4_CARBOXYLATE],
          'products': [{'yield_percent': 70,
                        'substance': registry.BIPHENYL_4_YLMETHANOL}],
          'signature': 'methyl-biphenyl-4-carboxylate >> '
                       'biphenyl-4-ylmethanol'}],
        'reagents': [{'substance': registry.METHYL_BIPHENYL_4_CARBOXYLATE,
          'amount': 1.061,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_BOROHYDRIDE,
          'amount': 0.757,
          'unit': 'g',
          'note': ''},
         {'substance': registry.LITHIUM_CHLORIDE,
          'amount': 0.848,
          'unit': 'g',
          'note': ''},
         {'substance': registry.TETRAHYDROFURAN,
          'amount': 25.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 2.0,
          'unit': 'mL',
          'note': 'langsam zugeben'},
         {'substance': registry.ETHYL_ACETATE,
          'amount': 30.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '1 M, nach Bedarf'},
         {'substance': registry.SODIUM_SULFATE,
          'amount': 2.0,
          'unit': 'g',
          'note': ''}],
        'scale': '5 mmol',
        'working_time': 3,
        'inert_atmosphere': True,
        'sections': {
            'summary': (
                'Biphenyl-4-carbonsäuremethylester wird unter Schutzgas zu '
                'Biphenyl-4-ylmethanol reduziert. Dies sind Beispieldaten; die '
                'Mengen sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Die Apparatur trocknen und eine Schutzgasatmosphäre '
                'herstellen.\n'
                '2. Ester, Natriumborhydrid und Lithiumchlorid in den Kolben '
                'geben.\n'
                '3. Trockenes Tetrahydrofuran zugeben und die Suspension '
                'rühren.\n'
                '4. Ethanol unter Kontrolle der Gasentwicklung langsam zugeben.'
                '\n'
                '5. Die Mischung unter Schutzgas 2 Stunden unter Rückfluss '
                'erhitzen.\n'
                '6. Im Eisbad kühlen und vorsichtig 1 M Salzsäure zugeben, bis '
                'die Gasentwicklung aufhört.'
            ),
            'workup': (
                'Wasser zugeben und mit Ethylacetat extrahieren. Die organische'
                ' Phase über Natriumsulfat trocknen, filtrieren und zum Alkohol'
                ' einengen. Erwartete Ausbeute: 0,64 g (3,50 mmol, 70 %).'
            ),
            'characterization': (
                'Weißer Feststoff; erwartete IR-O–H-Bande bei etwa 3300 cm⁻¹ '
                'und ¹H-NMR-CH₂OH-Signal bei etwa δ 4,7.'
            ),
            'notes': (
                '1. Vor dem Abbruch trockene Apparatur und trockenes '
                'Lösungsmittel verwenden.\n'
                '2. Bei Ethanolzugabe und Abbruch entsteht entzündbarer '
                'Wasserstoff.\n'
                '3. Die Apparatur offen halten und im Abzug arbeiten.'
            ),
            'hazards': (
                'Biphenyl-4-carbonsäuremethylester: kann Haut und Augen reizen;'
                ' Natriumborhydrid: ätzend; setzt mit Wasser oder Säure '
                'entzündbaren Wasserstoff frei; Lithiumchlorid: '
                'gesundheitsschädlich beim Verschlucken; reizt Augen und Haut; '
                'Tetrahydrofuran: leicht entzündbar; kann explosionsfähige '
                'Peroxide bilden; Ethanol: leicht entzündbar; augenreizend; '
                'Ethylacetat: leicht entzündbar; augenreizend; '
                'Chlorwasserstoff: saure Lösung reizt oder verätzt Haut und '
                'Augen; Natriumsulfat: Staub kann Augen und Atemwege reizen; '
                'Biphenyl-4-ylmethanol: kann Haut und Augen reizen. Im Abzug '
                'arbeiten; Schutzhandschuhe und Schutzbrille tragen. Organische'
                ' Extrakte als halogenfreien Abfall und die wässrige Phase '
                'getrennt sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0018',
        'title': 'N-Benzylbiphenyl-4-carboxamid',
        'reaction_type': registry.TERM_AMIDE_COUPLING,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/48',
        'project': registry.TERM_BIARYLS,
        'entries': [{'substrates': [registry.BIPHENYL_4_CARBOXYLIC_ACID,
                         registry.BENZYLAMINE],
          'products': [{'yield_percent': 70,
                        'substance': registry.N_BENZYLBIPHENYL_4_CARBOXAMIDE}],
          'signature': 'benzylamine + biphenyl-4-carboxylic-acid >> '
                       'n-benzylbiphenyl-4-carboxamide'}],
        'reagents': [{'substance': registry.BIPHENYL_4_CARBOXYLIC_ACID,
          'amount': 0.991,
          'unit': 'g',
          'note': ''},
         {'substance': registry.BENZYLAMINE,
          'amount': 0.643,
          'unit': 'g',
          'note': ''},
         {'substance': registry.BORIC_ACID,
          'amount': 0.062,
          'unit': 'g',
          'note': ''},
         {'substance': registry.TOLUENE,
          'amount': 35.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 10.0,
          'unit': 'mL',
          'note': ''}],
        'scale': '5 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Borsäure katalysiert die Bildung von '
                'N-Benzylbiphenyl-4-carboxamid aus Säure und Benzylamin. Dies '
                'sind Beispieldaten; die Mengen sind nicht experimentell '
                'überprüft.'
            ),
            'procedure': (
                '1. Biphenyl-4-carbonsäure, Benzylamin und Borsäure in einen '
                'Kolben geben.\n'
                '2. Toluol und einen Rührfisch zugeben.\n'
                '3. Einen Wasserabscheider und einen zur Atmosphäre offenen '
                'Rückflusskühler aufsetzen.\n'
                '4. Unter Rühren etwa 16 Stunden unter Rückfluss erhitzen.\n'
                '5. Die Mischung abkühlen lassen und anschließend einengen.\n'
                '6. Ethanol zugeben und zum Lösen des Rohprodukts erwärmen.'
            ),
            'workup': (
                'Die ethanolische Lösung auf Raumtemperatur und dann im Eisbad '
                'abkühlen. Die Kristalle absaugen und trocknen. Erwartete '
                'Ausbeute: 1,01 g (3,50 mmol, 70 %).'
            ),
            'characterization': (
                'Weißer Feststoff; erwartete IR-Amidbanden bei etwa 3300 (N–H) '
                'und 1650 cm⁻¹ (C=O).'
            ),
            'notes': (
                'Dieses Verfahren adaptiert die Methode von Tang für '
                'Biphenyl-4-carbonsäure.\n'
                '\n'
                '1. Der Wasserabscheider entfernt das bei der Amidierung '
                'gebildete Wasser.\n'
                '2. Die Heizapparatur vor dem langen Rückfluss prüfen.\n'
                '3. Nur so viel Ethanol verwenden, wie das Rohprodukt heiß '
                'löst.'
            ),
            'hazards': (
                'Biphenyl-4-carbonsäure: kann Haut und Augen reizen; '
                'Benzylamin: ätzend und gesundheitsschädlich beim Einatmen; '
                'Borsäure: kann die Fruchtbarkeit beeinträchtigen oder das Kind'
                ' im Mutterleib schädigen; Toluol: leicht entzündbar; '
                'gesundheitsschädlich beim Einatmen und kann vermutlich das '
                'Kind im Mutterleib schädigen; Ethanol: leicht entzündbar; '
                'augenreizend; N-Benzylbiphenyl-4-carboxamid: kann Haut und '
                'Augen reizen. Im Abzug arbeiten; Schutzhandschuhe und '
                'Schutzbrille tragen. Toluol- und Ethanolmutterlaugen als '
                'organischen Abfall sammeln.'
            ),
            'references': (
                '1. Tang, P. Boric Acid Catalyzed Amide Formation from '
                'Carboxylic Acids and Amines: N-Benzyl-4-phenylbutyramide. Org.'
                ' Synth. 2005, 81, 262.'
            ),
        },
    },
    {
        'id': 'OSDB-0019',
        'title': '(E)-4-Methoxyzimtsäure',
        'reaction_type': registry.TERM_KNOEVENAGEL_CONDENSATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/49',
        'project': registry.TERM_CINNAMATES,
        'entries': [{'substrates': [registry.ANISALDEHYDE, registry.MALONIC_ACID],
          'products': [{'yield_percent': 70,
                        'substance': registry.SUBSTANCE_4_METHOXYCINNAMIC_ACID}],
          'signature': 'anisaldehyde + malonic-acid >> '
                       '4-methoxycinnamic-acid'}],
        'reagents': [{'substance': registry.ANISALDEHYDE,
          'amount': 1.361,
          'unit': 'g',
          'note': ''},
         {'substance': registry.MALONIC_ACID,
          'amount': 1.561,
          'unit': 'g',
          'note': ''},
         {'substance': registry.PIPERIDINE,
          'amount': 0.1,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.PYRIDINE,
          'amount': 10.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '2 M, nach Bedarf'}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                '4-Methoxybenzaldehyd und Malonsäure ergeben durch Kondensation'
                ' (E)-4-Methoxyzimtsäure. Dies sind Beispieldaten; die Mengen '
                'sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. 4-Methoxybenzaldehyd und Malonsäure in einen Kolben geben.\n'
                '2. Pyridin zugeben und die Mischung rühren.\n'
                '3. Piperidin zugeben und einen Rückflusskühler aufsetzen.\n'
                '4. Die Mischung im Abzug 90 Minuten unter Rückfluss erhitzen.\n'
                '5. Auf Raumtemperatur abkühlen.\n'
                '6. Unter Rühren langsam in 2 M Salzsäure gießen und im Eisbad '
                'kühlen.'
            ),
            'workup': (
                'Die ausgefallene Säure absaugen, mit kaltem Wasser waschen und'
                ' trocknen. Erwartete Ausbeute: 1,25 g (7,00 mmol, 70 %).'
            ),
            'characterization': (
                'Heller Feststoff; erwartete IR-Carbonsäure-C=O-Bande bei etwa '
                '1690 cm⁻¹ und trans-Alken-¹H-NMR-Dubletts bei etwa δ 6,3 und '
                '7,7.'
            ),
            'notes': (
                '1. Bei der Reaktion entsteht Kohlenstoffdioxid; die Apparatur '
                'nicht verschließen.\n'
                '2. Die Mischung langsam zur Säure geben, um die Erwärmung zu '
                'begrenzen.\n'
                '3. Nach dem Mischen die saure Reaktion prüfen.'
            ),
            'hazards': (
                '4-Methoxybenzaldehyd: gesundheitsschädlich beim Verschlucken; '
                'hautreizend; Malonsäure: gesundheitsschädlich beim '
                'Verschlucken; augenreizend; Piperidin: leicht entzündbar, '
                'giftig und ätzend; Pyridin: leicht entzündbar und '
                'gesundheitsschädlich beim Einatmen; Chlorwasserstoff: saure '
                'Lösung reizt oder verätzt Haut und Augen; '
                '(E)-4-Methoxyzimtsäure: kann Haut und Augen reizen. Im Abzug '
                'arbeiten; Schutzhandschuhe und Schutzbrille tragen. '
                'Pyridinhaltige saure Filtrate als gekennzeichneten '
                'Sonderabfall sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0020',
        'title': 'Anthracen-Maleinsäureanhydrid-Cycloaddukt',
        'reaction_type': registry.TERM_CYCLOADDITION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/50',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.ANTHRACENE, registry.MALEIC_ANHYDRIDE],
          'products': [{'yield_percent': 70,
                        'substance': registry.ETHANOANTHRACENE_DICARBOXYLIC_ANHYDRIDE}],
          'signature': 'anthracene + maleic-anhydride >> '
                       'ethanoanthracene-dicarboxylic-anhydride'}],
        'reagents': [{'substance': registry.ANTHRACENE,
          'amount': 0.891,
          'unit': 'g',
          'note': ''},
         {'substance': registry.MALEIC_ANHYDRIDE,
          'amount': 0.539,
          'unit': 'g',
          'note': ''},
         {'substance': registry.XYLENE,
          'amount': 20.0,
          'unit': 'mL',
          'note': 'Isomerengemisch'}],
        'scale': '5 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Anthracen und Maleinsäureanhydrid bilden ein '
                'Diels–Alder-Cycloaddukt. Dies sind Beispieldaten; die Mengen '
                'sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Anthracen und Maleinsäureanhydrid in einen Kolben geben.\n'
                '2. Den größten Teil des Xylols und einen Rührfisch zugeben.\n'
                '3. Einen zur Atmosphäre offenen Rückflusskühler aufsetzen.\n'
                '4. Unter Rühren 60 Minuten unter Rückfluss erhitzen.\n'
                '5. Die Mischung langsam auf Raumtemperatur abkühlen lassen.\n'
                '6. Zur vollständigen Kristallisation im Eisbad weiter kühlen.'
            ),
            'workup': (
                'Die Kristalle absaugen, mit dem übrigen kalten Xylol waschen '
                'und trocknen. Erwartete Ausbeute: 0,97 g (3,50 mmol, 70 %).'
            ),
            'characterization': (
                'Weiße Kristalle; erwartete Anhydrid-C=O-Banden bei etwa 1850 '
                'und 1770 cm⁻¹.'
            ),
            'notes': (
                '1. Etwas Xylol zum Waschen zurückhalten.\n'
                '2. Während des Erhitzens Kühlwasser fließen lassen.\n'
                '3. Das Anhydridprodukt vor Feuchtigkeit geschützt lagern.'
            ),
            'hazards': (
                'Anthracen: gewässergefährdend; Staub kann reizen; '
                'Maleinsäureanhydrid: ätzend; kann Atemwege und Haut '
                'sensibilisieren; Xylol (Isomerengemisch): entzündbar und '
                'gesundheitsschädlich beim Einatmen; hautreizend; '
                '9,10-Dihydro-9,10-ethanoanthracen-11,12-dicarbonsäureanhydrid:'
                ' kann Haut und Augen reizen. Im Abzug arbeiten; '
                'Schutzhandschuhe und Schutzbrille tragen. Xylolhaltige '
                'Filtrate als organischen Abfall sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0021',
        'title': '2-Butoxynaphthalin',
        'reaction_type': registry.TERM_NUCLEOPHILIC_SUBSTITUTION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/51',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.SUBSTANCE_2_NAPHTHOL,
                         registry.SUBSTANCE_1_BROMOBUTANE],
          'products': [{'yield_percent': 70,
                        'substance': registry.SUBSTANCE_2_BUTOXYNAPHTHALENE}],
          'signature': '1-bromobutane + 2-naphthol >> '
                       '2-butoxynaphthalene'}],
        'reagents': [{'substance': registry.SUBSTANCE_2_NAPHTHOL,
          'amount': 1.442,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SUBSTANCE_1_BROMOBUTANE,
          'amount': 1.644,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_HYDROXIDE,
          'amount': 0.48,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 25.0,
          'unit': 'mL',
          'note': 'zusätzlich zum Umkristallisieren'},
         {'substance': registry.ETHYL_ACETATE,
          'amount': 30.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.SODIUM_SULFATE,
          'amount': 2.0,
          'unit': 'g',
          'note': ''}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                '2-Butoxynaphthalin. Dies sind Beispieldaten; die Mengen sind '
                'nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. 2-Naphthol und Ethanol in einen Kolben geben.\n'
                '2. Natriumhydroxid in wenig Wasser lösen und unter Rühren '
                'zugeben.\n'
                '3. 1-Brombutan zugeben und einen Rückflusskühler aufsetzen.\n'
                '4. 2 Stunden unter Rückfluss erhitzen.\n'
                '5. Auf Raumtemperatur abkühlen.\n'
                '6. Wasser zugeben und in einen Scheidetrichter überführen.'
            ),
            'workup': (
                'Mit insgesamt 30 mL Ethylacetat portionsweise extrahieren. Die'
                ' vereinigten organischen Phasen über Natriumsulfat trocknen, '
                'filtrieren und das Lösungsmittel zum rohen Ether einengen. Aus'
                ' Ethanol umkristallisieren, absaugen und trocknen. Erwartete '
                'Ausbeute: 1,41 g (7,00 mmol, 70 %).'
            ),
            'characterization': (
                'Farbloser Feststoff; erwartetes ¹H-NMR: δ 7,1–7,8 (m, 7H), 4,0'
                ' (t, 2H), 1,0–1,9 (m, 7H).'
            ),
            'notes': (
                '1. Die Base setzt 2-Naphthol zum Nukleophil um; die Mischung '
                'beim Erhitzen rühren.\n'
                '2. Die Identität und Reinheit des Produkts vor einer weiteren '
                'Verwendung prüfen.'
            ),
            'hazards': (
                '2-Naphthol: gesundheitsschädlich beim Verschlucken; reizend; '
                '1-Brombutan: entzündlich; gesundheitsschädlich und reizend; '
                'kann vermutlich genetische Defekte verursachen; '
                'Natriumhydroxid: verursacht schwere Verätzungen; Ethanol: '
                'leicht entzündlich; Ethylacetat: leicht entzündlich; '
                'augenreizend; Natriumsulfat: Staub kann die Augen reizen; '
                '2-Butoxynaphthalin: Staub oder Dampf kann reizen. Im Abzug mit'
                ' Schutzhandschuhen und Schutzbrille arbeiten. Wässrige und '
                'organische Abfälle getrennt nach den örtlichen Vorschriften '
                'sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0022',
        'title': 'Campher aus Borneol',
        'reaction_type': registry.TERM_OXIDATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/52',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.BORNEOL],
          'products': [{'yield_percent': 70,
                        'substance': registry.CAMPHOR}],
          'signature': 'borneol >> camphor'}],
        'reagents': [{'substance': registry.BORNEOL,
          'amount': 1.543,
          'unit': 'g',
          'note': 'racemisch'},
         {'substance': registry.SODIUM_HYPOCHLORITE,
          'amount': None,
          'unit': '',
          'note': '1 M wässrige Lösung, 15 mL'},
         {'substance': registry.ACETIC_ACID,
          'amount': 5.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.SODIUM_HYDROGEN_SULFITE,
          'amount': None,
          'unit': '',
          'note': 'wässrige Lösung, nach Bedarf'}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Campher aus Borneol. Dies sind Beispieldaten; die Mengen sind '
                'nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Borneol in Essigsäure und Wasser suspendieren.\n'
                '2. Die gerührte Mischung im Wasserbad kühlen.\n'
                '3. Wässriges Natriumhypochlorit langsam zugeben.\n'
                '4. 45 Minuten bei Raumtemperatur rühren.\n'
                '5. Wässriges Natriumhydrogensulfit bis zur Zerstörung des '
                'restlichen Oxidationsmittels zugeben.\n'
                '6. Eine Apparatur zur Wasserdampfdestillation aufbauen.'
            ),
            'workup': (
                'Die Mischung mit Wasserdampf destillieren und das Destillat '
                'auffangen, bis kaum noch Feststoff übergeht. Das Destillat '
                'kühlen, den Campher abfiltrieren und an der Luft trocknen.'
            ),
            'characterization': (
                'Weißer kristalliner Feststoff; IR (ATR): C=O bei etwa 1740 '
                'cm⁻¹. Erwartetes ¹H-NMR: aliphatische Signale bei δ 0,8–2,5.'
            ),
            'notes': (
                '1. Angesäuertes Hypochlorit kann Chlor freisetzen; langsam im '
                'funktionierenden Abzug zugeben.\n'
                '2. Die Identität und Reinheit des Produkts vor einer weiteren '
                'Verwendung prüfen.'
            ),
            'hazards': (
                'Borneol (racemisch): brennbar; kann reizen; '
                'Natriumhypochlorit: ätzend; setzt mit Säure giftiges Chlor '
                'frei; Essigsäure: ätzend; konzentriert entzündlich; '
                'Natriumhydrogensulfit: gesundheitsschädlich beim Verschlucken;'
                ' setzt mit Säure reizendes Schwefeldioxid frei; Campher '
                '(racemisch): entzündbarer Feststoff; gesundheitsschädlich beim'
                ' Verschlucken. Im Abzug mit Schutzhandschuhen und Schutzbrille'
                ' arbeiten. Wässrige und organische Abfälle getrennt nach den '
                'örtlichen Vorschriften sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0023',
        'title': 'Isoborneol aus Campher',
        'reaction_type': registry.TERM_REDUCTION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/53',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.CAMPHOR],
          'products': [{'yield_percent': 70,
                        'substance': registry.ISOBORNEOL}],
          'signature': 'camphor >> isoborneol'}],
        'reagents': [{'substance': registry.CAMPHOR,
          'amount': 1.522,
          'unit': 'g',
          'note': 'racemisch'},
         {'substance': registry.SODIUM_BOROHYDRIDE,
          'amount': 0.189,
          'unit': 'g',
          'note': ''},
         {'substance': registry.METHANOL,
          'amount': 15.0,
          'unit': 'mL',
          'note': ''}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Isoborneol aus Campher. Dies sind Beispieldaten; die Mengen '
                'sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Campher in einem Kolben in Methanol lösen.\n'
                '2. Die Lösung im Wasserbad kühlen.\n'
                '3. Natriumborhydrid unter Rühren portionsweise zugeben.\n'
                '4. 1 Stunde bei Raumtemperatur rühren.\n'
                '5. Im Eisbad kühlen.\n'
                '6. Wasser vorsichtig zugeben und die Gasentwicklung abklingen '
                'lassen.'
            ),
            'workup': (
                'Weiteres Wasser zur vollständigen Fällung zugeben. Den '
                'Feststoff absaugen, mit Wasser waschen und trocknen. Das '
                'Produkt ist ein isoborneolreiches Gemisch mit Borneol. '
                'Erwartete Ausbeute des Gemischs: 1,08 g (7,00 mmol, 70 %); '
                'typisches Isoborneol:Borneol-Verhältnis etwa 85:15 im ¹H-NMR.'
            ),
            'characterization': (
                'Weißer Feststoff; IR (ATR): breites O–H bei etwa 3300 cm⁻¹. '
                'Das Verhältnis von Isoborneol zu Borneol durch Integration '
                'ihrer getrennten CH–OH-Signale im ¹H-NMR bei etwa δ 3,6 '
                'beziehungsweise 4,0 bestimmen.'
            ),
            'notes': (
                '1. Die Reduktion liefert kein einheitliches Alkohol-Isomer; '
                'das NMR-Verhältnis zusammen mit der Ausbeute angeben.\n'
                '2. Die Identität und Reinheit des Produkts vor einer weiteren '
                'Verwendung prüfen.'
            ),
            'hazards': (
                'Campher (racemisch): entzündlich; gesundheitsschädlich beim '
                'Verschlucken; Natriumborhydrid: ätzend; setzt mit Wasser oder '
                'Säure entzündlichen Wasserstoff frei; Methanol: leicht '
                'entzündlich und giftig; schädigt Organe; Isoborneol '
                '(racemisch): Staub oder Dampf kann reizen. Im Abzug mit '
                'Schutzhandschuhen und Schutzbrille arbeiten. Wässrige und '
                'organische Abfälle getrennt nach den örtlichen Vorschriften '
                'sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0024',
        'title': 'Triphenylmethanol durch Grignard-Addition',
        'reaction_type': registry.TERM_GRIGNARD_REACTION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/54',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.METHYL_BENZOATE, registry.BROMOBENZENE],
          'products': [{'yield_percent': 70,
                        'substance': registry.TRIPHENYLMETHANOL}],
          'signature': 'bromobenzene + methyl-benzoate >> '
                       'triphenylmethanol'}],
        'reagents': [{'substance': registry.METHYL_BENZOATE,
          'amount': 0.681,
          'unit': 'g',
          'note': ''},
         {'substance': registry.BROMOBENZENE,
          'amount': 1.884,
          'unit': 'g',
          'note': ''},
         {'substance': registry.MAGNESIUM,
          'amount': 0.292,
          'unit': 'g',
          'note': ''},
         {'substance': registry.IODINE,
          'amount': None,
          'unit': '',
          'note': 'ein kleiner Kristall'},
         {'substance': registry.DIETHYL_ETHER,
          'amount': 40.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.SULFURIC_ACID,
          'amount': None,
          'unit': '',
          'note': '1 M, 20 mL'},
         {'substance': registry.SODIUM_SULFATE,
          'amount': 2.0,
          'unit': 'g',
          'note': ''},
         {'substance': registry.PETROLEUM_ETHER,
          'amount': None,
          'unit': '',
          'note': 'zum Verreiben, nach Bedarf'},
         {'substance': registry.SUBSTANCE_2_PROPANOL,
          'amount': None,
          'unit': '',
          'note': 'zum Umkristallisieren, nach Bedarf'}],
        'scale': '5 mmol',
        'working_time': 3,
        'inert_atmosphere': True,
        'sections': {
            'summary': (
                'Triphenylmethanol durch Grignard-Addition. Dies sind '
                'Beispieldaten; die Mengen sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Die Glasgeräte trocknen und eine Schutzgasatmosphäre '
                'herstellen.\n'
                '2. Magnesium und einen kleinen Iodkristall in den Kolben '
                'geben.\n'
                '3. Etwas trockenen Diethylether und Brombenzol zur Initiierung'
                ' zugeben.\n'
                '4. Das restliche Brombenzol in Ether so zugeben, dass ein '
                'leichter Rückfluss erhalten bleibt.\n'
                '5. Rühren, bis das Magnesium weitgehend umgesetzt ist.\n'
                '6. Benzoesäuremethylester in Ether langsam zugeben und dann 1 '
                'Stunde unter Rückfluss erhitzen.\n'
                '7. Im Eisbad kühlen und verdünnte Schwefelsäure vorsichtig '
                'zugeben.'
            ),
            'workup': (
                'Die organische Phase abtrennen, über Natriumsulfat trocknen, '
                'filtrieren und einengen. Den Rückstand mit Petrolether '
                'verreiben, abfiltrieren und den Feststoff aus 2-Propanol '
                'umkristallisieren.'
            ),
            'characterization': (
                'Weiße Kristalle; Literatur-Schmelzpunkt etwa 160–163 °C. IR '
                '(ATR): breites O–H bei etwa 3400 cm⁻¹; ¹H-NMR: aromatisches '
                'Multiplett bei δ 7,2–7,5.'
            ),
            'notes': (
                '1. Feuchtigkeit zerstört das Grignard-Reagenz; den '
                'Ether-Rückfluss kontrollieren und Reagenzreste langsam '
                'zersetzen.\n'
                '2. Die Identität und Reinheit des Produkts vor einer weiteren '
                'Verwendung prüfen.'
            ),
            'hazards': (
                'Benzoesäuremethylester: gesundheitsschädlich beim '
                'Verschlucken; reizend; Brombenzol: entzündlich; '
                'gesundheitsschädlich und gewässergefährdend; Magnesium: '
                'entzündbarer Feststoff; setzt mit Säure Wasserstoff frei; Iod:'
                ' gesundheitsschädlich; reizend und gewässergefährdend; '
                'Diethylether: hochentzündlich; bildet explosionsfähige '
                'Peroxide; Schwefelsäure: verursacht schwere Verätzungen; '
                'Natriumsulfat: Staub kann die Augen reizen; Petrolether: '
                'leicht entzündlich; Aspirations- und Umweltgefahr; 2-Propanol:'
                ' leicht entzündlich; augenreizend; Triphenylmethanol: Staub '
                'oder Dampf kann reizen. Im Abzug mit Schutzhandschuhen und '
                'Schutzbrille arbeiten. Wässrige und organische Abfälle '
                'getrennt nach den örtlichen Vorschriften sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0025',
        'title': 'Acetanilid aus Anilin',
        'reaction_type': registry.TERM_ACYLATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/55',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.ANILINE, registry.ACETIC_ANHYDRIDE],
          'products': [{'yield_percent': 70,
                        'substance': registry.ACETANILIDE}],
          'signature': 'acetic-anhydride + aniline >> acetanilide'}],
        'reagents': [{'substance': registry.ANILINE,
          'amount': 0.931,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ACETIC_ANHYDRIDE,
          'amount': 1.225,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_ACETATE,
          'amount': 1.231,
          'unit': 'g',
          'note': ''},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '1 M, 10 mL'}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Acetanilid aus Anilin. Dies sind Beispieldaten; die Mengen '
                'sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Wässrige Salzsäure in einen Kolben geben.\n'
                '2. Anilin unter Rühren bis zur Lösung zugeben.\n'
                '3. Natriumacetat portionsweise zugeben.\n'
                '4. Essigsäureanhydrid unter Rühren langsam zugeben.\n'
                '5. 30 Minuten bei Raumtemperatur rühren.\n'
                '6. Die Mischung zur vollständigen Kristallisation im Eisbad '
                'kühlen.'
            ),
            'workup': (
                'Das Acetanilid absaugen, mit kaltem Wasser waschen und den '
                'Feststoff trocknen.'
            ),
            'characterization': (
                'Weiße Kristalle; Literatur-Schmelzpunkt etwa 113–115 °C. IR '
                '(ATR): Amid-C=O bei etwa 1660 cm⁻¹ und N–H bei etwa 3300 cm⁻¹.'
            ),
            'notes': (
                '1. Das Acetat puffert die Mischung und ermöglicht die Reaktion'
                ' des Amins mit dem Anhydrid.\n'
                '2. Die Identität und Reinheit des Produkts vor einer weiteren '
                'Verwendung prüfen.'
            ),
            'hazards': (
                'Anilin: giftig bei Hautkontakt, Einatmen und Verschlucken; '
                'krebsverdächtig; Essigsäureanhydrid: ätzend und '
                'gesundheitsschädlich; brennbar; Natriumacetat: Staub kann die '
                'Augen reizen; Salzsäure (1 M): kann gegenüber Metallen '
                'korrosiv sein; verursacht Haut- und Augenreizungen; '
                'Acetanilid: gesundheitsschädlich beim Verschlucken. Im Abzug '
                'mit Schutzhandschuhen und Schutzbrille arbeiten. Wässrige und '
                'organische Abfälle getrennt nach den örtlichen Vorschriften '
                'sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0026',
        'title': '4-Bromacetanilid aus Acetanilid',
        'reaction_type': registry.TERM_ELECTROPHILIC_AROMATIC_SUBSTITUTION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/56',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.ACETANILIDE],
          'products': [{'yield_percent': 70,
                        'substance': registry.SUBSTANCE_4_BROMOACETANILIDE}],
          'signature': 'acetanilide >> 4-bromoacetanilide'}],
        'reagents': [{'substance': registry.ACETANILIDE,
          'amount': 1.352,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_BROMIDE,
          'amount': 1.235,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_HYPOCHLORITE,
          'amount': None,
          'unit': '',
          'note': '1 M wässrige Lösung, 12 mL'},
         {'substance': registry.ACETIC_ACID,
          'amount': 10.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 10.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.SODIUM_HYDROGEN_SULFITE,
          'amount': None,
          'unit': '',
          'note': 'wässrige Lösung, nach Bedarf'}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                '4-Bromacetanilid aus Acetanilid. Dies sind Beispieldaten; die '
                'Mengen sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Acetanilid in Ethanol und Essigsäure lösen.\n'
                '2. Natriumbromid unter Rühren zugeben.\n'
                '3. Den Kolben im Wasserbad kühlen.\n'
                '4. Wässriges Natriumhypochlorit langsam zugeben.\n'
                '5. 30 Minuten bei Raumtemperatur rühren.\n'
                '6. Wässriges Natriumhydrogensulfit zur Zerstörung des '
                'restlichen Oxidationsmittels zugeben.\n'
                '7. Wasser zugeben und im Eisbad kühlen.'
            ),
            'workup': 'Den Niederschlag absaugen, mit Wasser waschen und trocknen.',
            'characterization': (
                'Weißer Feststoff; Literatur-Schmelzpunkt etwa 165–168 °C. IR '
                '(ATR): Amid-C=O bei etwa 1660 cm⁻¹; ¹H-NMR: zwei aromatische '
                'Dubletts bei δ 7,4–7,6.'
            ),
            'notes': (
                '1. Hypochlorit langsam im Abzug zugeben: Brom entsteht in situ'
                ' aus Bromid und Hypochlorit; angesäuertes Hypochlorit kann '
                'Chlor freisetzen.\n'
                '2. Die Identität und Reinheit des Produkts vor einer weiteren '
                'Verwendung prüfen.'
            ),
            'hazards': (
                'Brom entsteht während der Zugabe; es ist giftig und ätzend. '
                'Acetanilid: gesundheitsschädlich beim Verschlucken; '
                'Natriumbromid: kann die Augen reizen; Natriumhypochlorit: '
                'ätzend; setzt mit Säure giftiges Chlor frei; Essigsäure: '
                'ätzend; konzentriert entzündlich; Ethanol: leicht entzündlich;'
                ' Natriumhydrogensulfit: gesundheitsschädlich beim '
                'Verschlucken; setzt mit Säure reizendes Schwefeldioxid frei; '
                '4-Bromacetanilid: Staub oder Dampf kann reizen. Im Abzug mit '
                'Schutzhandschuhen und Schutzbrille arbeiten. Wässrige und '
                'organische Abfälle getrennt nach den örtlichen Vorschriften '
                'sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0027',
        'title': '(E)-Chalcon',
        'reaction_type': registry.TERM_ALDOL_CONDENSATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/57',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.ACETOPHENONE, registry.BENZALDEHYDE],
          'products': [{'yield_percent': 70,
                        'substance': registry.CHALCONE}],
          'signature': 'acetophenone + benzaldehyde >> chalcone'}],
        'reagents': [{'substance': registry.ACETOPHENONE,
          'amount': 1.202,
          'unit': 'g',
          'note': ''},
         {'substance': registry.BENZALDEHYDE,
          'amount': 1.114,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SODIUM_HYDROXIDE,
          'amount': 0.08,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ETHANOL,
          'amount': 20.0,
          'unit': 'mL',
          'note': 'zusätzlich zum Waschen'}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                '(E)-Chalcon. Dies sind Beispieldaten; die Mengen sind nicht '
                'experimentell überprüft.'
            ),
            'procedure': (
                '1. Acetophenon und Benzaldehyd in Ethanol lösen.\n'
                '2. Natriumhydroxid in wenig Wasser lösen.\n'
                '3. Die Basenlösung zur gerührten Mischung geben.\n'
                '4. 1 Stunde bei Raumtemperatur rühren.\n'
                '5. Die Mischung im Eisbad kühlen.\n'
                '6. Das gelbe Produkt auskristallisieren lassen.'
            ),
            'workup': (
                'Den Feststoff absaugen, mit kaltem wässrigem Ethanol waschen '
                'und trocknen.'
            ),
            'characterization': (
                'Gelbe Kristalle; Literatur-Schmelzpunkt etwa 55–57 °C. IR '
                '(ATR): konjugiertes C=O bei etwa 1660 cm⁻¹; ¹H-NMR: '
                'Alken-Dubletts bei δ 7,5–7,8, J etwa 16 Hz.'
            ),
            'notes': (
                '1. Die große Alken-Kopplung im NMR-Spektrum stützt die '
                'E-Konfiguration.\n'
                '2. Die Identität und Reinheit des Produkts vor einer weiteren '
                'Verwendung prüfen.'
            ),
            'hazards': (
                'Acetophenon: gesundheitsschädlich beim Verschlucken; '
                'augenreizend; Benzaldehyd: gesundheitsschädlich beim '
                'Verschlucken; reizend; Natriumhydroxid: verursacht schwere '
                'Verätzungen; Ethanol: leicht entzündlich; (E)-Chalcon: Staub '
                'oder Dampf kann reizen. Im Abzug mit Schutzhandschuhen und '
                'Schutzbrille arbeiten. Wässrige und organische Abfälle '
                'getrennt nach den örtlichen Vorschriften sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0028',
        'title': 'Benzoesäuremethylester aus Benzoesäure',
        'reaction_type': registry.TERM_ESTERIFICATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/58',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.BENZOIC_ACID],
          'products': [{'yield_percent': 70,
                        'substance': registry.METHYL_BENZOATE}],
          'signature': 'benzoic-acid >> methyl-benzoate'}],
        'reagents': [{'substance': registry.BENZOIC_ACID,
          'amount': 1.221,
          'unit': 'g',
          'note': ''},
         {'substance': registry.SULFURIC_ACID,
          'amount': 0.1,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.METHANOL,
          'amount': 20.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.DIETHYL_ETHER,
          'amount': 25.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.SODIUM_HYDROGEN_CARBONATE,
          'amount': None,
          'unit': '',
          'note': 'gesättigte Lösung, 15 mL'},
         {'substance': registry.SODIUM_SULFATE,
          'amount': 2.0,
          'unit': 'g',
          'note': ''}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Benzoesäuremethylester aus Benzoesäure. Dies sind '
                'Beispieldaten; die Mengen sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Benzoesäure und Methanol in einen Kolben geben.\n'
                '2. Schwefelsäure unter Rühren vorsichtig zugeben.\n'
                '3. Einen Rückflusskühler aufsetzen.\n'
                '4. 2 Stunden unter Rückfluss erhitzen.\n'
                '5. Auf Raumtemperatur abkühlen.\n'
                '6. Wasser zugeben und in einen Scheidetrichter überführen.'
            ),
            'workup': (
                'Mit insgesamt 25 mL Diethylether extrahieren. Die organische '
                'Phase mit gesättigter Natriumhydrogencarbonatlösung waschen '
                'und häufig entlüften. Über Natriumsulfat trocknen, filtrieren '
                'und den Ether abziehen.'
            ),
            'characterization': (
                'Farblose Flüssigkeit; IR (ATR): Ester-C=O bei etwa 1720 cm⁻¹. '
                'Erwartetes ¹H-NMR: δ 3,9 (s, 3H), 7,4–8,1 (m, 5H).'
            ),
            'notes': (
                '1. Den Scheidetrichter beim Waschen mit '
                'Natriumhydrogencarbonatlösung häufig entlüften, da '
                'Kohlenstoffdioxid entsteht.\n'
                '2. Die Identität und Reinheit des Produkts vor einer weiteren '
                'Verwendung prüfen.'
            ),
            'hazards': (
                'Benzoesäure: verursacht schwere Augenschäden; reizend; '
                'Schwefelsäure: verursacht schwere Verätzungen; Methanol: '
                'leicht entzündlich und giftig; schädigt Organe; Diethylether: '
                'hochentzündlich; bildet explosionsfähige Peroxide; '
                'Natriumhydrogencarbonat: Staub kann die Augen reizen; '
                'Natriumsulfat: Staub kann die Augen reizen; '
                'Benzoesäuremethylester: gesundheitsschädlich beim '
                'Verschlucken. Im Abzug mit Schutzhandschuhen und Schutzbrille '
                'arbeiten. Wässrige und organische Abfälle getrennt nach den '
                'örtlichen Vorschriften sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0029',
        'title': '2,5-Dimethyl-1-phenylpyrrol',
        'reaction_type': registry.TERM_CYCLOCONDENSATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/59',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.HEXANE_2_5_DIONE, registry.ANILINE],
          'products': [{'yield_percent': 70,
                        'substance': registry.SUBSTANCE_2_5_DIMETHYL_1_PHENYLPYRROLE}],
          'signature': 'aniline + hexane-2-5-dione >> '
                       '2-5-dimethyl-1-phenylpyrrole'}],
        'reagents': [{'substance': registry.HEXANE_2_5_DIONE,
          'amount': 1.141,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ANILINE,
          'amount': 0.978,
          'unit': 'g',
          'note': ''},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '1 M, 1 mL'},
         {'substance': registry.METHANOL,
          'amount': 15.0,
          'unit': 'mL',
          'note': 'zusätzlich zum Umkristallisieren'},
         {'substance': registry.DIETHYL_ETHER,
          'amount': 25.0,
          'unit': 'mL',
          'note': ''},
         {'substance': registry.SODIUM_SULFATE,
          'amount': 2.0,
          'unit': 'g',
          'note': ''}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                '2,5-Dimethyl-1-phenylpyrrol. Dies sind Beispieldaten; die '
                'Mengen sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Hexan-2,5-dion und Anilin in Methanol mischen.\n'
                '2. Wässrige Salzsäure unter Rühren zugeben.\n'
                '3. Einen Rückflusskühler aufsetzen.\n'
                '4. 2 Stunden unter Rückfluss erhitzen.\n'
                '5. Auf Raumtemperatur abkühlen.\n'
                '6. Wasser zugeben und in einen Scheidetrichter überführen.'
            ),
            'workup': (
                'Mit insgesamt 25 mL Diethylether extrahieren. Die vereinigten '
                'organischen Phasen über Natriumsulfat trocknen, filtrieren und'
                ' zum rohen öligen Pyrrol einengen. Aus wässrigem Methanol '
                'umkristallisieren, absaugen und trocknen. Erwartete Ausbeute: '
                '1,20 g (7,00 mmol, 70 %).'
            ),
            'characterization': (
                'Farblose bis blasse Kristalle; Literatur-Schmelzpunkt etwa '
                '50–51 °C nach Umkristallisieren aus wässrigem Methanol; '
                'erwartetes ¹H-NMR: δ 7,1–7,5 (m, 5H), 5,9 (s, 2H), 2,1 (s, '
                '6H).'
            ),
            'notes': (
                '1. Die Säure fördert die Cyclokondensation; Kontakt mit Anilin'
                ' auch bei der Aufarbeitung vermeiden.\n'
                '2. Die Identität und Reinheit des Produkts vor einer weiteren '
                'Verwendung prüfen.'
            ),
            'hazards': (
                'Hexan-2,5-dion: gesundheitsschädlich und nervenschädigend; '
                'Anilin: giftig bei Hautkontakt, Einatmen und Verschlucken; '
                'krebsverdächtig; Salzsäure (1 M): kann gegenüber Metallen '
                'korrosiv sein; verursacht Haut- und Augenreizungen; Methanol: '
                'leicht entzündlich und giftig; schädigt Organe; Diethylether: '
                'hochentzündlich; bildet explosionsfähige Peroxide; '
                'Natriumsulfat: Staub kann die Augen reizen; '
                '2,5-Dimethyl-1-phenylpyrrol: Staub oder Dampf kann reizen. Im '
                'Abzug mit Schutzhandschuhen und Schutzbrille arbeiten. '
                'Wässrige und organische Abfälle getrennt nach den örtlichen '
                'Vorschriften sammeln.'
            ),
            'references': (
                '1. Furniss, B. S.; Hannaford, A. J.; Smith, P. W. G.; '
                "Tatchell, A. R. Vogel's Textbook of Practical Organic "
                'Chemistry, 5th ed.; Longman: Harlow, 1989.'
            ),
        },
    },
    {
        'id': 'OSDB-0030',
        'title': 'Biginelli-Dihydropyrimidinon',
        'reaction_type': registry.TERM_CYCLOCONDENSATION,
        'general': False,
        'authors': ['mwolf'],
        'notebook': 'CE-3/60',
        'project': registry.TERM_ADVANCED_PRACTICAL,
        'entries': [{'substrates': [registry.BENZALDEHYDE,
                         registry.ETHYL_ACETOACETATE,
                         registry.UREA],
          'products': [{'yield_percent': 70,
                        'substance': registry.ETHYL_TETRAHYDROPYRIMIDINONE_CARBOXYLATE}],
          'signature': 'benzaldehyde + ethyl-acetoacetate + urea >> '
                       'ethyl-tetrahydropyrimidinone-carboxylate'}],
        'reagents': [{'substance': registry.BENZALDEHYDE,
          'amount': 1.061,
          'unit': 'g',
          'note': ''},
         {'substance': registry.ETHYL_ACETOACETATE,
          'amount': 1.366,
          'unit': 'g',
          'note': ''},
         {'substance': registry.UREA,
          'amount': 0.901,
          'unit': 'g',
          'note': ''},
         {'substance': registry.HYDROGEN_CHLORIDE,
          'amount': None,
          'unit': '',
          'note': '1 M, 1 mL'},
         {'substance': registry.ETHANOL,
          'amount': 15.0,
          'unit': 'mL',
          'note': ''}],
        'scale': '10 mmol',
        'working_time': 3,
        'inert_atmosphere': False,
        'sections': {
            'summary': (
                'Biginelli-Dihydropyrimidinon. Dies sind Beispieldaten; die '
                'Mengen sind nicht experimentell überprüft.'
            ),
            'procedure': (
                '1. Benzaldehyd, Acetessigsäureethylester und Harnstoff in '
                'Ethanol vereinigen.\n'
                '2. Wässrige Salzsäure unter Rühren zugeben.\n'
                '3. Einen Rückflusskühler aufsetzen.\n'
                '4. 2 Stunden unter Rückfluss erhitzen.\n'
                '5. Auf Raumtemperatur abkühlen.\n'
                '6. Wasser zugeben und zur vollständigen Fällung im Eisbad '
                'kühlen.'
            ),
            'workup': 'Den Feststoff absaugen, mit Wasser waschen und trocknen.',
            'characterization': (
                'Weißer Feststoff; IR (ATR): Carbonylbanden bei etwa 1700 und '
                '1650 cm⁻¹. Erwartetes ¹H-NMR: aromatische Signale bei δ '
                '7,2–7,4 und ein Ring-CH bei etwa δ 5,2.'
            ),
            'notes': (
                '1. Das Produkt kann beim Abkühlen auskristallisieren; vor dem '
                'Filtrieren Zeit zur Fällung geben.\n'
                '2. Die Identität und Reinheit des Produkts vor einer weiteren '
                'Verwendung prüfen.'
            ),
            'hazards': (
                'Benzaldehyd: gesundheitsschädlich beim Verschlucken; reizend; '
                'Acetessigsäureethylester: brennbar; kann die Augen reizen; '
                'Harnstoff: Staub kann die Augen reizen; Salzsäure (1 M): kann '
                'gegenüber Metallen korrosiv sein; verursacht Haut- und '
                'Augenreizungen; Ethanol: leicht entzündlich; 6-Methyl-2-oxo-4-'
                'phenyl-1,2,3,4-tetrahydropyrimidin-5-carbonsäureethylester: '
                'Staub oder Dampf kann reizen. Im Abzug mit Schutzhandschuhen '
                'und Schutzbrille arbeiten. Wässrige und organische Abfälle '
                'getrennt nach den örtlichen Vorschriften sammeln.'
            ),
            'references': (
                '1. Kappe, C. O. 100 Years of the Biginelli Dihydropyrimidine '
                'Synthesis. Tetrahedron 1993, 49, 6937–6963.'
            ),
        },
    },
]

SEQUENCES = [
    {
        'id': 'SEQ-0001',
        'title': 'Aspirin aus Wintergrünöl',
        'target': registry.ACETYLSALICYLIC_ACID,
        'steps': [{'procedure': 'OSDB-0001', 'entry': None},
         {'procedure': 'OSDB-0002', 'entry': None}],
    },
    {
        'id': 'SEQ-0002',
        'title': '1-(Biphenyl-4-yl)ethanol aus 4′-Bromacetophenon',
        'target': registry.SUBSTANCE_1_BIPHENYL_4_YL_ETHANOL,
        'steps': [{'procedure': 'OSDB-0004', 'entry': None},
         {'procedure': 'OSDB-0009', 'entry': 1}],
    },
    {
        'id': 'SEQ-0003',
        'title': 'Benzilsäure aus Benzaldehyd',
        'target': registry.BENZILIC_ACID,
        'steps': [{'procedure': 'OSDB-0010', 'entry': None},
         {'procedure': 'OSDB-0011', 'entry': None},
         {'procedure': 'OSDB-0012', 'entry': None}],
    },
    {
        'id': 'SEQ-0004',
        'title': 'Hexaphenylbenzol aus Benzaldehyd',
        'target': registry.HEXAPHENYLBENZENE,
        'steps': [{'procedure': 'OSDB-0010', 'entry': None},
         {'procedure': 'OSDB-0011', 'entry': None},
         {'procedure': 'OSDB-0013', 'entry': None},
         {'procedure': 'OSDB-0014', 'entry': None}],
    },
    {
        'id': 'SEQ-0005',
        'title': 'N-Benzylbiphenyl-4-carboxamid aus 4-Bromacetophenon',
        'target': registry.N_BENZYLBIPHENYL_4_CARBOXAMIDE,
        'steps': [{'procedure': 'OSDB-0004', 'entry': None},
         {'procedure': 'OSDB-0015', 'entry': None},
         {'procedure': 'OSDB-0018', 'entry': None}],
    },
    {
        'id': 'SEQ-0006',
        'title': 'Biphenyl-4-ylmethanol aus 4-Bromacetophenon',
        'target': registry.BIPHENYL_4_YLMETHANOL,
        'steps': [{'procedure': 'OSDB-0004', 'entry': None},
         {'procedure': 'OSDB-0015', 'entry': None},
         {'procedure': 'OSDB-0016', 'entry': None},
         {'procedure': 'OSDB-0017', 'entry': None}],
    },
]
