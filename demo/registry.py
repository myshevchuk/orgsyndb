"""The demo lab's registry records and notebook assignments."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DemoSubstance:
    """A demo substance and its vocabulary and article assignments."""

    name: str
    name_de: str | None
    short_name: str | None
    formula: str | None
    smiles: str | None
    molfile: str | None
    cas: str | None
    note: str | None
    group: str
    chemical_classes: tuple[str, ...]
    mw: float | None
    mw_override: bool
    article_number: str | None


SUBSTANCE_1_3_DIPHENYLACETONE = DemoSubstance(
    name='1,3-Diphenylacetone',
    name_de='1,3-Diphenylaceton',
    short_name=None,
    formula='C15H14O',
    smiles='O=C(Cc1ccccc1)Cc1ccccc1',
    molfile=(
        '1-3-diphenylacetone\n'
        '     RDKit          2D\n'
        '\n'
        ' 16 17  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    0.9375    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000   -0.5625    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -1.3125    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981   -0.5625    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971   -1.3125    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.1962   -0.5625    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.1962    0.9375    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971    1.6875    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981    0.9375    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990   -1.3125    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981   -0.5625    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981    0.9375    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.8971    1.6875    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.1962    0.9375    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.1962   -0.5625    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.8971   -1.3125    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  2 10  1  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        ' 14 15  1  0\n'
        ' 15 16  2  0\n'
        '  9  4  1  0\n'
        ' 16 11  1  0\n'
        'M  END\n'
    ),
    cas='102-04-5',
    note=None,
    group='starting-materials',
    chemical_classes=('ketones',),
    mw=210.28,
    mw_override=False,
    article_number=None,
)

SUBSTANCE_1_4_BROMOPHENYL_ETHANOL = DemoSubstance(
    name='1-(4-Bromophenyl)ethanol',
    name_de='1-(4-Bromphenyl)ethanol',
    short_name=None,
    formula='C8H9BrO',
    smiles='CC(O)c1ccc(Br)cc1',
    molfile=(
        '1-4-bromophenyl-ethanol\n'
        '     RDKit          2D\n'
        '\n'
        ' 10 10  0  0  0  0  0  0  0  0999 V2000\n'
        '    3.0000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0000    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7500    0.0000    0.0000 Br  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  1  0\n'
        '  7  9  2  0\n'
        '  9 10  1  0\n'
        ' 10  4  2  0\n'
        'M  END\n'
    ),
    cas='5391-88-8',
    note=None,
    group='final-products',
    chemical_classes=('alcohols', 'aryl-halides'),
    mw=201.06,
    mw_override=False,
    article_number='CH-0001',
)

SUBSTANCE_1_BIPHENYL_4_YL_ETHANOL = DemoSubstance(
    name='1-(Biphenyl-4-yl)ethanol',
    name_de='1-(Biphenyl-4-yl)ethanol',
    short_name=None,
    formula='C14H14O',
    smiles='CC(O)c1ccc(cc1)-c1ccccc1',
    molfile=(
        '1-biphenyl-4-yl-ethanol\n'
        '     RDKit          2D\n'
        '\n'
        ' 15 16  0  0  0  0  0  0  0  0999 V2000\n'
        '    4.8500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.1000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.8500    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.6000   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.1500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.9000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.1500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  7 10  1  0\n'
        ' 10 11  2  0\n'
        ' 11 12  1  0\n'
        ' 12 13  2  0\n'
        ' 13 14  1  0\n'
        ' 14 15  2  0\n'
        '  9  4  2  0\n'
        ' 15 10  1  0\n'
        'M  END\n'
    ),
    cas='3562-73-0',
    note=None,
    group='final-products',
    chemical_classes=('alcohols',),
    mw=198.27,
    mw_override=False,
    article_number='CH-0002',
)

SUBSTANCE_1_BROMOBUTANE = DemoSubstance(
    name='1-Bromobutane',
    name_de='1-Brombutan',
    short_name=None,
    formula='C4H9Br',
    smiles='CCCCBr',
    molfile=(
        '1-bromobutane\n'
        '     RDKit          2D\n'
        '\n'
        '  5  4  0  0  0  0  0  0  0  0999 V2000\n'
        '   -2.5981   -0.3000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    0.4500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000   -0.3000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.4500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981   -0.3000    0.0000 Br  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        'M  END\n'
    ),
    cas='109-65-9',
    note=None,
    group='starting-materials',
    chemical_classes=('alkyl-halides',),
    mw=137.02,
    mw_override=False,
    article_number=None,
)

SUBSTANCE_1_PHENYLETHANOL = DemoSubstance(
    name='1-Phenylethanol',
    name_de='1-Phenylethanol',
    short_name=None,
    formula='C8H10O',
    smiles='CC(O)c1ccccc1',
    molfile=(
        '1-phenylethanol\n'
        '     RDKit          2D\n'
        '\n'
        '  9  9  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.5833   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8333    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5833    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3333   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4167    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9167    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6667    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9167   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4167   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9  4  1  0\n'
        'M  END\n'
    ),
    cas='98-85-1',
    note=None,
    group='final-products',
    chemical_classes=('alcohols',),
    mw=122.17,
    mw_override=False,
    article_number=None,
)

SUBSTANCE_2_5_DIMETHYL_1_PHENYLPYRROLE = DemoSubstance(
    name='2,5-Dimethyl-1-phenylpyrrole',
    name_de='2,5-Dimethyl-1-phenylpyrrol',
    short_name=None,
    formula='C12H13N',
    smiles='Cc1ccc(C)n1-c1ccccc1',
    molfile=(
        '2-5-dimethyl-1-phenylpyrrole\n'
        '     RDKit          2D\n'
        '\n'
        ' 13 14  0  0  0  0  0  0  0  0999 V2000\n'
        '    1.2477   -2.6401    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.7112   -1.2135    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.1378   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.1378    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.7112    1.2135    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2477    2.6401    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.8295    0.0000    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6705   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.4205    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.9205    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.6705    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.9205   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.4205   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  5  7  1  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9 10  1  0\n'
        ' 10 11  2  0\n'
        ' 11 12  1  0\n'
        ' 12 13  2  0\n'
        '  7  2  1  0\n'
        ' 13  8  1  0\n'
        'M  END\n'
    ),
    cas='83-24-9',
    note=None,
    group='final-products',
    chemical_classes=('heterocycles',),
    mw=171.24,
    mw_override=False,
    article_number='CH-0032',
)

SUBSTANCE_2_BUTOXYNAPHTHALENE = DemoSubstance(
    name='2-Butoxynaphthalene',
    name_de='2-Butoxynaphthalin',
    short_name=None,
    formula='C14H16O',
    smiles='CCCCOc1ccc2ccccc2c1',
    molfile=(
        '2-butoxynaphthalene\n'
        '     RDKit          2D\n'
        '\n'
        ' 15 16  0  0  0  0  0  0  0  0999 V2000\n'
        '   -6.6934    0.8992    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.2029    1.0677    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.3117   -0.1388    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.8212    0.0297    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9300   -1.1769    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4395   -1.0084    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4517   -2.2149    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.9422   -2.0464    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5415   -0.6714    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.0320   -0.5029    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.6313    0.8722    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7402    2.0788    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2496    1.9103    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.6503    0.5352    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.1598    0.3667    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        ' 14 15  1  0\n'
        ' 15  6  2  0\n'
        ' 14  9  1  0\n'
        'M  END\n'
    ),
    cas='10484-56-7',
    note=None,
    group='final-products',
    chemical_classes=('ethers',),
    mw=200.28,
    mw_override=False,
    article_number='CH-0027',
)

SUBSTANCE_2_NAPHTHOL = DemoSubstance(
    name='2-Naphthol',
    name_de='2-Naphthol',
    short_name=None,
    formula='C10H8O',
    smiles='Oc1ccc2ccccc2c1',
    molfile=(
        '2-naphthol\n'
        '     RDKit          2D\n'
        '\n'
        ' 11 12  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.7110    0.7996    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.3117    0.2594    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.0798   -1.2225    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6805   -1.7627    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4870   -0.8209    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8864   -1.3611    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0539   -0.4194    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.8220    1.0626    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.4227    1.6028    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.2552    0.6610    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.1442    1.2012    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11  2  2  0\n'
        ' 10  5  1  0\n'
        'M  END\n'
    ),
    cas='135-19-3',
    note=None,
    group='starting-materials',
    chemical_classes=('phenols',),
    mw=144.17,
    mw_override=False,
    article_number=None,
)

SUBSTANCE_2_PROPANOL = DemoSubstance(
    name='2-Propanol',
    name_de='2-Propanol',
    short_name=None,
    formula='C3H8O',
    smiles='CC(O)C',
    molfile=(
        '2-propanol\n'
        '     RDKit          2D\n'
        '\n'
        '  4  3  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        'M  END\n'
    ),
    cas='67-63-0',
    note=None,
    group='reagents',
    chemical_classes=('alcohols',),
    mw=60.1,
    mw_override=False,
    article_number=None,
)

SUBSTANCE_4_ACETYLBIPHENYL = DemoSubstance(
    name='4-Acetylbiphenyl',
    name_de='4-Acetylbiphenyl',
    short_name=None,
    formula='C14H12O',
    smiles='CC(=O)c1ccc(cc1)-c1ccccc1',
    molfile=(
        '4-acetylbiphenyl\n'
        '     RDKit          2D\n'
        '\n'
        ' 15 16  0  0  0  0  0  0  0  0999 V2000\n'
        '    4.8500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.1000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.8500    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.6000   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.1500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.9000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.1500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  7 10  1  0\n'
        ' 10 11  2  0\n'
        ' 11 12  1  0\n'
        ' 12 13  2  0\n'
        ' 13 14  1  0\n'
        ' 14 15  2  0\n'
        '  9  4  2  0\n'
        ' 15 10  1  0\n'
        'M  END\n'
    ),
    cas='92-91-1',
    note=None,
    group='intermediates',
    chemical_classes=('aryl-ketones',),
    mw=196.25,
    mw_override=False,
    article_number=None,
)

SUBSTANCE_4_BROMOACETANILIDE = DemoSubstance(
    name='4-Bromoacetanilide',
    name_de='4-Bromacetanilid',
    short_name=None,
    formula='C8H8BrNO',
    smiles='CC(=O)Nc1ccc(Br)cc1',
    molfile=(
        '4-bromoacetanilide\n'
        '     RDKit          2D\n'
        '\n'
        ' 11 11  0  0  0  0  0  0  0  0999 V2000\n'
        '   -4.2313   -0.2780    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.7824    0.1103    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.3942    1.5592    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.7218   -0.9504    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.2729   -0.5622    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7878   -1.6228    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2367   -1.2346    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.6249    0.2143    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.0738    0.6025    0.0000 Br  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5642    1.2750    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.1153    0.8867    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  1  0\n'
        '  8 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11  5  2  0\n'
        'M  END\n'
    ),
    cas='103-88-8',
    note=None,
    group='final-products',
    chemical_classes=('amides',),
    mw=214.06,
    mw_override=False,
    article_number='CH-0030',
)

SUBSTANCE_4_BROMOACETOPHENONE = DemoSubstance(
    name='4′-Bromoacetophenone',
    name_de='4′-Bromacetophenon',
    short_name=None,
    formula='C8H7BrO',
    smiles='CC(=O)c1ccc(Br)cc1',
    molfile=(
        '4-bromoacetophenone\n'
        '     RDKit          2D\n'
        '\n'
        ' 10 10  0  0  0  0  0  0  0  0999 V2000\n'
        '    3.0000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0000    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7500    0.0000    0.0000 Br  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  1  0\n'
        '  7  9  2  0\n'
        '  9 10  1  0\n'
        ' 10  4  2  0\n'
        'M  END\n'
    ),
    cas='99-90-1',
    note=None,
    group='starting-materials',
    chemical_classes=('aryl-halides', 'aryl-ketones'),
    mw=199.05,
    mw_override=False,
    article_number=None,
)

SUBSTANCE_4_METHOXYCINNAMIC_ACID = DemoSubstance(
    name='(E)-4-Methoxycinnamic acid',
    name_de='(E)-4-Methoxyzimtsäure',
    short_name=None,
    formula='C10H10O3',
    smiles='COc1ccc(/C=C/C(=O)O)cc1',
    molfile=(
        '4-methoxycinnamic-acid\n'
        '     RDKit          2D\n'
        '\n'
        ' 13 13  0  0  0  0  0  0  0  0999 V2000\n'
        '   -5.3053    0.4300    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.2853   -0.6698    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.8228   -0.3363    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.8028   -1.4360    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.3403   -1.1025    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.1021    0.3308    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5645    0.6643    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5846   -0.4355    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.0471   -0.1020    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.4894    1.3313    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.0671   -1.2017    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.9180    1.4305    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.3804    1.0970    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        '  9 11  1  0\n'
        '  6 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13  3  2  0\n'
        'M  END\n'
    ),
    cas='830-09-1',
    note=None,
    group='final-products',
    chemical_classes=('carboxylic-acids',),
    mw=178.19,
    mw_override=False,
    article_number='CH-0025',
)

SUBSTANCE_4_METHYLBENZALDEHYDE = DemoSubstance(
    name='4-Methylbenzaldehyde',
    name_de='4-Methylbenzaldehyd',
    short_name=None,
    formula='C8H8O',
    smiles='Cc1ccc(C=O)cc1',
    molfile=(
        '4-methylbenzaldehyde\n'
        '     RDKit          2D\n'
        '\n'
        '  9  9  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.4016   -0.3512    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9174   -0.1343    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.9874   -1.3113    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4968   -1.0944    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0511    0.2995    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5353    0.5163    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.4653   -0.6606    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.1211    1.4764    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.3631    1.2595    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  5  8  2  0\n'
        '  8  9  1  0\n'
        '  9  2  2  0\n'
        'M  END\n'
    ),
    cas='104-87-0',
    note=None,
    group='starting-materials',
    chemical_classes=('aldehydes',),
    mw=120.15,
    mw_override=False,
    article_number=None,
)

SUBSTANCE_4_METHYLBENZOIC_ACID = DemoSubstance(
    name='4-Methylbenzoic acid',
    name_de='4-Methylbenzoesäure',
    short_name=None,
    formula='C8H8O2',
    smiles='Cc1ccc(C(=O)O)cc1',
    molfile=(
        '4-methylbenzoic-acid\n'
        '     RDKit          2D\n'
        '\n'
        ' 10 10  0  0  0  0  0  0  0  0999 V2000\n'
        '    3.7500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2500   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0000   -1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0000    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  6  8  1  0\n'
        '  5  9  2  0\n'
        '  9 10  1  0\n'
        ' 10  2  2  0\n'
        'M  END\n'
    ),
    cas='99-94-5',
    note=None,
    group='starting-materials',
    chemical_classes=('carboxylic-acids',),
    mw=136.15,
    mw_override=False,
    article_number=None,
)

ACETANILIDE = DemoSubstance(
    name='Acetanilide',
    name_de='Acetanilid',
    short_name=None,
    formula='C8H9NO',
    smiles='CC(=O)Nc1ccccc1',
    molfile=(
        'acetanilide\n'
        '     RDKit          2D\n'
        '\n'
        ' 10 10  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.7985   -0.4910    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.3812    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.0977    1.4730    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2473   -0.9820    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.1701   -0.4910    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.3040   -1.4730    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.7213   -0.9820    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0048    0.4910    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8709    1.4730    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4536    0.9820    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10  5  1  0\n'
        'M  END\n'
    ),
    cas='103-84-4',
    note=None,
    group='intermediates',
    chemical_classes=('amides',),
    mw=135.17,
    mw_override=False,
    article_number=None,
)

ACETIC_ACID = DemoSubstance(
    name='Acetic acid',
    name_de='Essigsäure',
    short_name='AcOH',
    formula='C2H4O2',
    smiles='CC(=O)O',
    molfile=(
        'acetic-acid\n'
        '     RDKit          2D\n'
        '\n'
        '  4  3  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        'M  END\n'
    ),
    cas='64-19-7',
    note=None,
    group='reagents',
    chemical_classes=('carboxylic-acids',),
    mw=60.05,
    mw_override=False,
    article_number=None,
)

ACETIC_ANHYDRIDE = DemoSubstance(
    name='Acetic anhydride',
    name_de='Essigsäureanhydrid',
    short_name='Ac2O',
    formula='C4H6O3',
    smiles='CC(=O)OC(C)=O',
    molfile=(
        'acetic-anhydride\n'
        '     RDKit          2D\n'
        '\n'
        '  7  6  0  0  0  0  0  0  0  0999 V2000\n'
        '   -2.5981    0.8571    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    0.1071    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990   -1.3929    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.8571    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.1071    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981    0.8571    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -1.3929    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  5  7  2  0\n'
        'M  END\n'
    ),
    cas='108-24-7',
    note=None,
    group='reagents',
    chemical_classes=('anhydrides',),
    mw=102.09,
    mw_override=False,
    article_number=None,
)

ACETONE = DemoSubstance(
    name='Acetone',
    name_de='Aceton',
    short_name=None,
    formula='C3H6O',
    smiles='CC(C)=O',
    molfile=(
        'acetone\n'
        '     RDKit          2D\n'
        '\n'
        '  4  3  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  2  4  2  0\n'
        'M  END\n'
    ),
    cas='67-64-1',
    note=None,
    group='starting-materials',
    chemical_classes=('ketones',),
    mw=58.08,
    mw_override=False,
    article_number=None,
)

ACETOPHENONE = DemoSubstance(
    name='Acetophenone',
    name_de='Acetophenon',
    short_name=None,
    formula='C8H8O',
    smiles='CC(=O)c1ccccc1',
    molfile=(
        'acetophenone\n'
        '     RDKit          2D\n'
        '\n'
        '  9  9  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.5833   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8333    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5833    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3333   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4167    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9167    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6667    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9167   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4167   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9  4  1  0\n'
        'M  END\n'
    ),
    cas='98-86-2',
    note=None,
    group='starting-materials',
    chemical_classes=('aryl-ketones',),
    mw=120.15,
    mw_override=False,
    article_number=None,
)

ACETYLSALICYLIC_ACID = DemoSubstance(
    name='Acetylsalicylic acid',
    name_de='Acetylsalicylsäure',
    short_name='ASA',
    formula='C9H8O4',
    smiles='CC(=O)Oc1ccccc1C(=O)O',
    molfile=(
        'acetylsalicylic-acid\n'
        '     RDKit          2D\n'
        '\n'
        ' 13 13  0  0  0  0  0  0  0  0999 V2000\n'
        '    3.8123   -1.2868    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.6987   -0.2818    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0122    1.1850    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2716   -0.7438    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.1580    0.2612    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4715    1.7281    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6420    2.7330    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.0691    2.2711    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.3827    0.8043    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2691   -0.2007    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5826   -1.6676    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4690   -2.6725    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0097   -2.1295    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        ' 11 13  1  0\n'
        ' 10  5  1  0\n'
        'M  END\n'
    ),
    cas='50-78-2',
    note=None,
    group='final-products',
    chemical_classes=('carboxylic-acids', 'esters'),
    mw=180.16,
    mw_override=False,
    article_number='CH-0010',
)

ACTIVATED_CARBON = DemoSubstance(
    name='Activated carbon',
    name_de='Aktivkohle',
    short_name=None,
    formula='C',
    smiles=None,
    molfile=None,
    cas='7440-44-0',
    note=None,
    group='reagents',
    chemical_classes=('elements',),
    mw=12.01,
    mw_override=False,
    article_number=None,
)

ADIPIC_ACID = DemoSubstance(
    name='Adipic acid',
    name_de='Adipinsäure',
    short_name=None,
    formula='C6H10O4',
    smiles='O=C(O)CCCCC(=O)O',
    molfile=(
        'adipic-acid\n'
        '     RDKit          2D\n'
        '\n'
        ' 10  9  0  0  0  0  0  0  0  0999 V2000\n'
        '    3.4483   -1.4737    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.2691    0.0155    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.4693    0.9153    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8898    0.6050    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.6897   -0.2947    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6897    0.2947    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.8898   -0.6050    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.2691   -0.0155    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.4483    1.4737    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.4693   -0.9153    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  8 10  1  0\n'
        'M  END\n'
    ),
    cas='124-04-9',
    note=None,
    group='starting-materials',
    chemical_classes=('carboxylic-acids',),
    mw=146.14,
    mw_override=False,
    article_number=None,
)

AMMONIUM_NITRATE = DemoSubstance(
    name='Ammonium nitrate',
    name_de='Ammoniumnitrat',
    short_name=None,
    formula='H4N2O3',
    smiles='[NH4+].[O-][N+](=O)[O-]',
    molfile=(
        'ammonium-nitrate\n'
        '     RDKit          2D\n'
        '\n'
        '  5  3  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    0.0000    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.5981    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2990   -0.0000    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2990   -1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0000    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  3  5  1  0\n'
        'M  CHG  4   1   1   2  -1   3   1   5  -1\n'
        'M  END\n'
    ),
    cas='6484-52-2',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=80.04,
    mw_override=False,
    article_number=None,
)

ANILINE = DemoSubstance(
    name='Aniline',
    name_de='Anilin',
    short_name=None,
    formula='C6H7N',
    smiles='Nc1ccccc1',
    molfile=(
        'aniline\n'
        '     RDKit          2D\n'
        '\n'
        '  7  7  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.5714    0.0000    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0714    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3214    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.1786    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9286    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.1786   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3214   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  2  1  0\n'
        'M  END\n'
    ),
    cas='62-53-3',
    note=None,
    group='starting-materials',
    chemical_classes=('amines',),
    mw=93.13,
    mw_override=False,
    article_number=None,
)

ANISALDEHYDE = DemoSubstance(
    name='4-Methoxybenzaldehyde',
    name_de='4-Methoxybenzaldehyd',
    short_name=None,
    formula='C8H8O2',
    smiles='COc1ccc(C=O)cc1',
    molfile=(
        'anisaldehyde\n'
        '     RDKit          2D\n'
        '\n'
        ' 10 10  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.9403    0.4737    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.9317   -0.6366    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.4658   -0.3183    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4573   -1.4286    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0086   -1.1103    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.4658    0.3183    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.9317    0.6366    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.9403   -0.4737    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4573    1.4286    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.0086    1.1103    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  6  9  2  0\n'
        '  9 10  1  0\n'
        ' 10  3  2  0\n'
        'M  END\n'
    ),
    cas='123-11-5',
    note=None,
    group='starting-materials',
    chemical_classes=('aldehydes',),
    mw=136.15,
    mw_override=False,
    article_number=None,
)

ANTHRACENE = DemoSubstance(
    name='Anthracene',
    name_de='Anthracen',
    short_name=None,
    formula='C14H10',
    smiles='c1ccc2cc3ccccc3cc2c1',
    molfile=(
        'anthracene\n'
        '     RDKit          2D\n'
        '\n'
        ' 14 16  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.8971    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.8971   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981   -1.5000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -1.5000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981   -1.5000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981    1.5000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.5000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981    1.5000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        ' 14  1  1  0\n'
        ' 13  4  1  0\n'
        ' 11  6  1  0\n'
        'M  END\n'
    ),
    cas='120-12-7',
    note=None,
    group='starting-materials',
    chemical_classes=('hydrocarbons',),
    mw=178.23,
    mw_override=False,
    article_number=None,
)

BENZALDEHYDE = DemoSubstance(
    name='Benzaldehyde',
    name_de='Benzaldehyd',
    short_name=None,
    formula='C7H6O',
    smiles='O=Cc1ccccc1',
    molfile=(
        'benzaldehyde\n'
        '     RDKit          2D\n'
        '\n'
        '  8  8  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.0851    0.4695    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.0677   -0.6327    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6045   -0.3028    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4129   -1.4050    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8762   -1.0750    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.3221    0.3572    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.3047    1.4594    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.1586    1.1294    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  3  1  0\n'
        'M  END\n'
    ),
    cas='100-52-7',
    note=None,
    group='starting-materials',
    chemical_classes=('aldehydes',),
    mw=106.12,
    mw_override=False,
    article_number=None,
)

BENZIL = DemoSubstance(
    name='Benzil',
    name_de='Benzil',
    short_name=None,
    formula='C14H10O2',
    smiles='O=C(c1ccccc1)C(=O)c1ccccc1',
    molfile=(
        'benzil\n'
        '     RDKit          2D\n'
        '\n'
        ' 16 17  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0083   -1.9843    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4933   -0.5649    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.9651   -0.2753    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.9518   -1.4051    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.4236   -1.1155    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.9087    0.3039    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.9220    1.4337    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.4502    1.1441    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4933    0.5649    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0083    1.9843    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9651    0.2753    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.9518    1.4051    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.4236    1.1155    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.9087   -0.3039    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.9220   -1.4337    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.4502   -1.1441    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  2  9  1  0\n'
        '  9 10  2  0\n'
        '  9 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        ' 14 15  1  0\n'
        ' 15 16  2  0\n'
        '  8  3  1  0\n'
        ' 16 11  1  0\n'
        'M  END\n'
    ),
    cas='134-81-6',
    note=None,
    group='intermediates',
    chemical_classes=('ketones',),
    mw=210.23,
    mw_override=False,
    article_number=None,
)

BENZILIC_ACID = DemoSubstance(
    name='Benzilic acid',
    name_de='Benzilsäure',
    short_name=None,
    formula='C14H12O3',
    smiles='O=C(O)C(O)(c1ccccc1)c1ccccc1',
    molfile=(
        'benzilic-acid\n'
        '     RDKit          2D\n'
        '\n'
        ' 17 18  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -1.9853    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000   -1.2353    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -1.9853    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.2647    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.7647    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000    0.2647    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2500    1.5637    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7500    1.5637    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.5000    0.2647    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7500   -1.0343    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2500   -1.0343    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5000    0.2647    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2500   -1.0343    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7500   -1.0343    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.5000    0.2647    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7500    1.5637    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2500    1.5637    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  4  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9 10  1  0\n'
        ' 10 11  2  0\n'
        '  4 12  1  0\n'
        ' 12 13  2  0\n'
        ' 13 14  1  0\n'
        ' 14 15  2  0\n'
        ' 15 16  1  0\n'
        ' 16 17  2  0\n'
        ' 11  6  1  0\n'
        ' 17 12  1  0\n'
        'M  END\n'
    ),
    cas='76-93-7',
    note=None,
    group='final-products',
    chemical_classes=('carboxylic-acids',),
    mw=228.25,
    mw_override=False,
    article_number='CH-0021',
)

BENZOIC_ACID = DemoSubstance(
    name='Benzoic acid',
    name_de='Benzoesäure',
    short_name=None,
    formula='C7H6O2',
    smiles='O=C(O)c1ccccc1',
    molfile=(
        'benzoic-acid\n'
        '     RDKit          2D\n'
        '\n'
        '  9  9  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.5833    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8333    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5833   -1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3333   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4167    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9167    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6667    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9167   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4167   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9  4  1  0\n'
        'M  END\n'
    ),
    cas='65-85-0',
    note=None,
    group='starting-materials',
    chemical_classes=('carboxylic-acids',),
    mw=122.12,
    mw_override=False,
    article_number=None,
)

BENZOIN = DemoSubstance(
    name='Benzoin',
    name_de='Benzoin',
    short_name=None,
    formula='C14H12O2',
    smiles='O=C(C(O)c1ccccc1)c1ccccc1',
    molfile=(
        'benzoin\n'
        '     RDKit          2D\n'
        '\n'
        ' 16 17  0  0  0  0  0  0  0  0999 V2000\n'
        '   -0.0083    1.9843    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4933    0.5649    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4933   -0.5649    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0083   -1.9843    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.9651   -0.2753    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.9518   -1.4051    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.4236   -1.1155    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.9087    0.3039    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.9220    1.4337    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.4502    1.1441    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9651    0.2753    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.9518    1.4051    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.4236    1.1155    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.9087   -0.3039    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.9220   -1.4337    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.4502   -1.1441    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  3  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        '  2 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        ' 14 15  1  0\n'
        ' 15 16  2  0\n'
        ' 10  5  1  0\n'
        ' 16 11  1  0\n'
        'M  END\n'
    ),
    cas='119-53-9',
    note=None,
    group='intermediates',
    chemical_classes=('ketones',),
    mw=212.25,
    mw_override=False,
    article_number=None,
)

BENZOPHENONE = DemoSubstance(
    name='Benzophenone',
    name_de='Benzophenon',
    short_name=None,
    formula='C13H10O',
    smiles='O=C(c1ccccc1)c1ccccc1',
    molfile=(
        'benzophenone\n'
        '     RDKit          2D\n'
        '\n'
        ' 14 15  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000   -2.6786    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -1.1786    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.4286    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981   -1.1786    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971   -0.4286    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971    1.0714    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981    1.8214    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    1.0714    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990   -0.4286    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    1.0714    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981    1.8214    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.8971    1.0714    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.8971   -0.4286    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981   -1.1786    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  2  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        '  8  3  1  0\n'
        ' 14  9  1  0\n'
        'M  END\n'
    ),
    cas='119-61-9',
    note=None,
    group='reagents',
    chemical_classes=('aryl-ketones',),
    mw=182.22,
    mw_override=False,
    article_number=None,
)

BENZYLAMINE = DemoSubstance(
    name='Benzylamine',
    name_de='Benzylamin',
    short_name=None,
    formula='C7H9N',
    smiles='NCc1ccccc1',
    molfile=(
        'benzylamine\n'
        '     RDKit          2D\n'
        '\n'
        '  8  8  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.0851    0.4695    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.0677   -0.6327    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6045   -0.3028    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4129   -1.4050    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8762   -1.0750    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.3221    0.3572    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.3047    1.4594    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.1586    1.1294    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  3  1  0\n'
        'M  END\n'
    ),
    cas='100-46-9',
    note=None,
    group='starting-materials',
    chemical_classes=('amines',),
    mw=107.16,
    mw_override=False,
    article_number=None,
)

BIPHENYL_4_CARBOXYLIC_ACID = DemoSubstance(
    name='Biphenyl-4-carboxylic acid',
    name_de='Biphenyl-4-carbonsäure',
    short_name=None,
    formula='C13H10O2',
    smiles='O=C(O)c1ccc(-c2ccccc2)cc1',
    molfile=(
        'biphenyl-4-carboxylic-acid\n'
        '     RDKit          2D\n'
        '\n'
        ' 15 16  0  0  0  0  0  0  0  0999 V2000\n'
        '    4.8500    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.1000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.8500   -1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.6000   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.1500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.9000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.1500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9 10  1  0\n'
        ' 10 11  2  0\n'
        ' 11 12  1  0\n'
        ' 12 13  2  0\n'
        '  7 14  2  0\n'
        ' 14 15  1  0\n'
        ' 15  4  2  0\n'
        ' 13  8  1  0\n'
        'M  END\n'
    ),
    cas='92-92-2',
    note=None,
    group='intermediates',
    chemical_classes=('carboxylic-acids',),
    mw=198.22,
    mw_override=False,
    article_number=None,
)

BIPHENYL_4_YLMETHANOL = DemoSubstance(
    name='Biphenyl-4-ylmethanol',
    name_de='Biphenyl-4-ylmethanol',
    short_name=None,
    formula='C13H12O',
    smiles='OCc1ccc(-c2ccccc2)cc1',
    molfile=(
        'biphenyl-4-ylmethanol\n'
        '     RDKit          2D\n'
        '\n'
        ' 14 15  0  0  0  0  0  0  0  0999 V2000\n'
        '   -5.2586    0.8973    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.4332   -0.3552    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.9358   -0.2666    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.1104   -1.5191    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6130   -1.4305    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0590   -0.0895    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5563   -0.0009    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.3817   -1.2534    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8791   -1.1648    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.5511    0.1763    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7257    1.4288    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2283    1.3402    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7664    1.1630    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2638    1.0744    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        '  6 13  2  0\n'
        ' 13 14  1  0\n'
        ' 14  3  2  0\n'
        ' 12  7  1  0\n'
        'M  END\n'
    ),
    cas='3597-91-9',
    note=None,
    group='final-products',
    chemical_classes=('alcohols',),
    mw=184.24,
    mw_override=False,
    article_number='CH-0023',
)

BORIC_ACID = DemoSubstance(
    name='Boric acid',
    name_de='Borsäure',
    short_name=None,
    formula='H3BO3',
    smiles='B(O)(O)O',
    molfile=(
        'boric-acid\n'
        '     RDKit          2D\n'
        '\n'
        '  4  3  0  0  0  0  0  0  0  0999 V2000\n'
        '   -0.0000   -0.0000    0.0000 B   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  1  3  1  0\n'
        '  1  4  1  0\n'
        'M  END\n'
    ),
    cas='10043-35-3',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-acids',),
    mw=61.83,
    mw_override=False,
    article_number=None,
)

BORNEOL = DemoSubstance(
    name='Borneol (racemic)',
    name_de='Borneol (racemisch)',
    short_name=None,
    formula='C10H18O',
    smiles='CC1(C)[C@@H]2CC[C@@]1(C)[C@@H](O)C2 |&1:3,6,8|',
    molfile=(
        'borneol\n'
        '     RDKit          2D\n'
        '\n'
        '  0  0  0  0  0  0  0  0  0  0999 V3000\n'
        'M  V30 BEGIN CTAB\n'
        'M  V30 COUNTS 11 12 0 0 0\n'
        'M  V30 BEGIN ATOM\n'
        'M  V30 1 C -0.726136 -1.693012 0.000000 0\n'
        'M  V30 2 C 0.018081 -0.390652 0.000000 0\n'
        'M  V30 3 C -1.474391 -0.240555 0.000000 0\n'
        'M  V30 4 C 1.293664 -1.179884 0.000000 0\n'
        'M  V30 5 C 2.438445 -0.210618 0.000000 0\n'
        'M  V30 6 C 1.870375 1.177653 0.000000 0\n'
        'M  V30 7 C 0.374508 1.066386 0.000000 0\n'
        'M  V30 8 C -0.594758 2.211167 0.000000 0\n'
        'M  V30 9 C -0.770273 0.097120 0.000000 0\n'
        'M  V30 10 O -2.227311 0.453547 0.000000 0\n'
        'M  V30 11 C -0.202204 -1.291151 0.000000 0\n'
        'M  V30 END ATOM\n'
        'M  V30 BEGIN BOND\n'
        'M  V30 1 1 1 2\n'
        'M  V30 2 1 2 3\n'
        'M  V30 3 1 4 2 CFG=1\n'
        'M  V30 4 1 4 5\n'
        'M  V30 5 1 5 6\n'
        'M  V30 6 1 6 7\n'
        'M  V30 7 1 7 8 CFG=1\n'
        'M  V30 8 1 7 9\n'
        'M  V30 9 1 9 10 CFG=3\n'
        'M  V30 10 1 9 11\n'
        'M  V30 11 1 7 2\n'
        'M  V30 12 1 11 4\n'
        'M  V30 END BOND\n'
        'M  V30 BEGIN COLLECTION\n'
        'M  V30 MDLV30/STERAC1 ATOMS=(3 4 7 9)\n'
        'M  V30 END COLLECTION\n'
        'M  V30 END CTAB\n'
        'M  END\n'
    ),
    cas='507-70-0',
    note=None,
    group='starting-materials',
    chemical_classes=('alcohols',),
    mw=154.25,
    mw_override=False,
    article_number=None,
)

BROMOBENZENE = DemoSubstance(
    name='Bromobenzene',
    name_de='Brombenzol',
    short_name=None,
    formula='C6H5Br',
    smiles='Brc1ccccc1',
    molfile=(
        'bromobenzene\n'
        '     RDKit          2D\n'
        '\n'
        '  7  7  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.5714    0.0000    0.0000 Br  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0714    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3214    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.1786    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9286    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.1786   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3214   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  2  1  0\n'
        'M  END\n'
    ),
    cas='108-86-1',
    note=None,
    group='starting-materials',
    chemical_classes=('aryl-halides',),
    mw=157.01,
    mw_override=False,
    article_number=None,
)

CAMPHOR = DemoSubstance(
    name='Camphor (racemic)',
    name_de='Campher (racemisch)',
    short_name=None,
    formula='C10H16O',
    smiles='CC1(C)[C@@H]2CC[C@@]1(C)C(=O)C2 |&1:3,6|',
    molfile=(
        'camphor\n'
        '     RDKit          2D\n'
        '\n'
        '  0  0  0  0  0  0  0  0  0  0999 V3000\n'
        'M  V30 BEGIN CTAB\n'
        'M  V30 COUNTS 11 12 0 0 0\n'
        'M  V30 BEGIN ATOM\n'
        'M  V30 1 C -0.726136 -1.693012 0.000000 0\n'
        'M  V30 2 C 0.018081 -0.390652 0.000000 0\n'
        'M  V30 3 C -1.474391 -0.240555 0.000000 0\n'
        'M  V30 4 C 1.293664 -1.179884 0.000000 0\n'
        'M  V30 5 C 2.438445 -0.210618 0.000000 0\n'
        'M  V30 6 C 1.870375 1.177653 0.000000 0\n'
        'M  V30 7 C 0.374508 1.066386 0.000000 0\n'
        'M  V30 8 C -0.594758 2.211167 0.000000 0\n'
        'M  V30 9 C -0.770273 0.097120 0.000000 0\n'
        'M  V30 10 O -2.227311 0.453547 0.000000 0\n'
        'M  V30 11 C -0.202204 -1.291151 0.000000 0\n'
        'M  V30 END ATOM\n'
        'M  V30 BEGIN BOND\n'
        'M  V30 1 1 1 2\n'
        'M  V30 2 1 2 3\n'
        'M  V30 3 1 4 2 CFG=1\n'
        'M  V30 4 1 4 5\n'
        'M  V30 5 1 5 6\n'
        'M  V30 6 1 6 7\n'
        'M  V30 7 1 7 8 CFG=1\n'
        'M  V30 8 1 7 9\n'
        'M  V30 9 2 9 10\n'
        'M  V30 10 1 9 11\n'
        'M  V30 11 1 7 2\n'
        'M  V30 12 1 11 4\n'
        'M  V30 END BOND\n'
        'M  V30 BEGIN COLLECTION\n'
        'M  V30 MDLV30/STERAC1 ATOMS=(2 4 7)\n'
        'M  V30 END COLLECTION\n'
        'M  V30 END CTAB\n'
        'M  END\n'
    ),
    cas='76-22-2',
    note=None,
    group='intermediates',
    chemical_classes=('ketones',),
    mw=152.24,
    mw_override=False,
    article_number=None,
)

CELITE = DemoSubstance(
    name='Diatomaceous earth',
    name_de='Kieselgur',
    short_name=None,
    formula=None,
    smiles=None,
    molfile=None,
    cas='61790-53-2',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-oxides',),
    mw=None,
    mw_override=False,
    article_number=None,
)

CHALCONE = DemoSubstance(
    name='(E)-Chalcone',
    name_de='(E)-Chalcon',
    short_name=None,
    formula='C15H12O',
    smiles='O=C(/C=C/c1ccccc1)c1ccccc1',
    molfile=(
        'chalcone\n'
        '     RDKit          2D\n'
        '\n'
        ' 16 17  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2667   -2.5545    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2381   -1.0548    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0749   -0.3296    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.3595   -1.1042    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.6725   -0.3790    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.9571   -1.1536    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.2701   -0.4284    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.2987    1.0713    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.0141    1.8459    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.7011    1.1207    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5227   -0.2802    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.4941    1.2195    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7787    1.9941    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.0917    1.2689    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.1203   -0.2308    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.8357   -1.0054    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        '  2 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        ' 14 15  1  0\n'
        ' 15 16  2  0\n'
        ' 10  5  1  0\n'
        ' 16 11  1  0\n'
        'M  END\n'
    ),
    cas='94-41-7',
    note=None,
    group='final-products',
    chemical_classes=('ketones',),
    mw=208.26,
    mw_override=False,
    article_number='CH-0031',
)

CINNAMIC_ACID = DemoSubstance(
    name='(E)-Cinnamic acid',
    name_de='(E)-Zimtsäure',
    short_name=None,
    formula='C9H8O2',
    smiles='OC(=O)/C=C/c1ccccc1',
    molfile=(
        'cinnamic-acid\n'
        '     RDKit          2D\n'
        '\n'
        ' 11 11  0  0  0  0  0  0  0  0999 V2000\n'
        '   -4.2089    1.1758    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.1764    0.0877    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.6025   -1.3505    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.7178    0.4378    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6853   -0.6503    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7732   -0.3002    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8057   -1.3883    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.2643   -1.0382    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.6904    0.4000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.6579    1.4881    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.1993    1.1380    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9 10  1  0\n'
        ' 10 11  2  0\n'
        ' 11  6  1  0\n'
        'M  END\n'
    ),
    cas='140-10-3',
    note=None,
    group='final-products',
    chemical_classes=('carboxylic-acids',),
    mw=148.16,
    mw_override=False,
    article_number='CH-0012',
)

COPPER_II_ACETATE = DemoSubstance(
    name='Copper(II) acetate',
    name_de='Kupfer(II)-acetat',
    short_name=None,
    formula='C4H6CuO4',
    smiles='CC(=O)[O-].CC(=O)[O-].[Cu+2]',
    molfile=(
        'copper-ii-acetate\n'
        '     RDKit          2D\n'
        '\n'
        '  9  6  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    2.5000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    3.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    4.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    2.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2990    0.0000    0.0000 Cu  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  6  8  1  0\n'
        'M  CHG  3   4  -1   8  -1   9   2\n'
        'M  END\n'
    ),
    cas='142-71-2',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=181.63,
    mw_override=False,
    article_number=None,
)

CYCLOHEXANONE = DemoSubstance(
    name='Cyclohexanone',
    name_de='Cyclohexanon',
    short_name=None,
    formula='C6H10O',
    smiles='O=C1CCCCC1',
    molfile=(
        'cyclohexanone\n'
        '     RDKit          2D\n'
        '\n'
        '  7  7  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.5714    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0714    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3214    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.1786    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9286    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.1786   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3214   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  7  2  1  0\n'
        'M  END\n'
    ),
    cas='108-94-1',
    note=None,
    group='starting-materials',
    chemical_classes=('ketones',),
    mw=98.15,
    mw_override=False,
    article_number=None,
)

DIBENZYLIDENEACETONE = DemoSubstance(
    name='Dibenzylideneacetone',
    name_de='Dibenzylidenaceton',
    short_name='dba',
    formula='C17H14O',
    smiles='O=C(/C=C/c1ccccc1)/C=C/c1ccccc1',
    molfile=(
        'dibenzylideneacetone\n'
        '     RDKit          2D\n'
        '\n'
        ' 18 19  0  0  0  0  0  0  0  0999 V2000\n'
        '   -0.0000   -2.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -1.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981   -1.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971   -0.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.1962   -1.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    6.4952   -0.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    6.4952    1.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.1962    2.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971    1.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990   -0.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981   -1.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.8971   -0.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.8971    1.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.1962    2.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -6.4952    1.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -6.4952   -0.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.1962   -1.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        '  2 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        ' 14 15  1  0\n'
        ' 15 16  2  0\n'
        ' 16 17  1  0\n'
        ' 17 18  2  0\n'
        ' 10  5  1  0\n'
        ' 18 13  1  0\n'
        'M  END\n'
    ),
    cas='538-58-9',
    note=None,
    group='final-products',
    chemical_classes=('ketones',),
    mw=234.3,
    mw_override=False,
    article_number='CH-0013',
)

DIETHYL_ETHER = DemoSubstance(
    name='Diethyl ether',
    name_de='Diethylether',
    short_name=None,
    formula='C4H10O',
    smiles='CCOCC',
    molfile=(
        'diethyl-ether\n'
        '     RDKit          2D\n'
        '\n'
        '  5  4  0  0  0  0  0  0  0  0999 V2000\n'
        '   -2.5981   -0.3000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    0.4500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000   -0.3000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.4500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981   -0.3000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        'M  END\n'
    ),
    cas='60-29-7',
    note=None,
    group='reagents',
    chemical_classes=('ethers',),
    mw=74.12,
    mw_override=False,
    article_number=None,
)

DIMETHYL_SULFOXIDE = DemoSubstance(
    name='Dimethyl sulfoxide',
    name_de='Dimethylsulfoxid',
    short_name=None,
    formula='C2H6OS',
    smiles='CS(C)=O',
    molfile=(
        'dimethyl-sulfoxide\n'
        '     RDKit          2D\n'
        '\n'
        '  4  3  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 S   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  2  4  2  0\n'
        'M  END\n'
    ),
    cas='67-68-5',
    note=None,
    group='starting-materials',
    chemical_classes=('sulfoxides',),
    mw=78.14,
    mw_override=False,
    article_number=None,
)

DIPHENYLACETYLENE = DemoSubstance(
    name='Diphenylacetylene',
    name_de='Diphenylacetylen',
    short_name=None,
    formula='C14H10',
    smiles='c1ccccc1C#Cc1ccccc1',
    molfile=(
        'diphenylacetylene\n'
        '     RDKit          2D\n'
        '\n'
        ' 14 15  0  0  0  0  0  0  0  0999 V2000\n'
        '    3.0000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.5000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.2500   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.5000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.5000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.2500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.5000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0000   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  7  8  3  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        '  6  1  2  0\n'
        ' 14  9  1  0\n'
        'M  END\n'
    ),
    cas='501-65-5',
    note=None,
    group='starting-materials',
    chemical_classes=('hydrocarbons',),
    mw=178.23,
    mw_override=False,
    article_number=None,
)

DIPHENYL_ETHER = DemoSubstance(
    name='Diphenyl ether',
    name_de='Diphenylether',
    short_name=None,
    formula='C12H10O',
    smiles='c1ccc(Oc2ccccc2)cc1',
    molfile=(
        'diphenyl-ether\n'
        '     RDKit          2D\n'
        '\n'
        ' 13 14  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.8971    0.8654    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.8971   -0.6346    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981   -1.3846    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990   -0.6346    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000   -1.3846    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.6346    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981   -1.3846    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971   -0.6346    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971    0.8654    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981    1.6154    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.8654    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    0.8654    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981    1.6154    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9 10  1  0\n'
        ' 10 11  2  0\n'
        '  4 12  1  0\n'
        ' 12 13  2  0\n'
        ' 13  1  1  0\n'
        ' 11  6  1  0\n'
        'M  END\n'
    ),
    cas='101-84-8',
    note=None,
    group='reagents',
    chemical_classes=('ethers',),
    mw=170.21,
    mw_override=False,
    article_number=None,
)

ETHANOANTHRACENE_DICARBOXYLIC_ANHYDRIDE = DemoSubstance(
    name=(
        '9,10-Dihydro-9,10-ethanoanthracene-11,12-dicarboxylic anhydride'
    ),
    name_de='9,10-Dihydro-9,10-ethanoanthracen-11,12-dicarbonsäureanhydrid',
    short_name=None,
    formula='C18H12O3',
    smiles='O=C1OC(=O)[C@H]2[C@@H]1C1c3ccccc3C2c2ccccc21 |&1:5,6|',
    molfile=(
        'ethanoanthracene-dicarboxylic-anhydride\n'
        '     RDKit          2D\n'
        '\n'
        '  0  0  0  0  0  0  0  0  0  0999 V3000\n'
        'M  V30 BEGIN CTAB\n'
        'M  V30 COUNTS 21 25 0 0 0\n'
        'M  V30 BEGIN ATOM\n'
        'M  V30 1 O -2.330343 -2.640110 0.000000 0\n'
        'M  V30 2 C -1.866817 -1.213525 0.000000 0\n'
        'M  V30 3 O -2.748495 0.000000 0.000000 0\n'
        'M  V30 4 C -1.866817 1.213525 0.000000 0\n'
        'M  V30 5 O -2.330343 2.640110 0.000000 0\n'
        'M  V30 6 C -0.440232 0.750000 0.000000 0\n'
        'M  V30 7 C -0.440232 -0.750000 0.000000 0\n'
        'M  V30 8 C 0.858806 -1.500000 0.000000 0\n'
        'M  V30 9 C 2.157844 -0.750000 0.000000 0\n'
        'M  V30 10 C 3.456882 -1.500000 0.000000 0\n'
        'M  V30 11 C 4.755920 -0.750000 0.000000 0\n'
        'M  V30 12 C 4.755920 0.750000 0.000000 0\n'
        'M  V30 13 C 3.456882 1.500000 0.000000 0\n'
        'M  V30 14 C 2.157844 0.750000 0.000000 0\n'
        'M  V30 15 C 0.858806 1.500000 0.000000 0\n'
        'M  V30 16 C -0.440232 0.750000 0.000000 0\n'
        'M  V30 17 C -1.739271 1.500000 0.000000 0\n'
        'M  V30 18 C -3.038309 0.750000 0.000000 0\n'
        'M  V30 19 C -3.038309 -0.750000 0.000000 0\n'
        'M  V30 20 C -1.739271 -1.500000 0.000000 0\n'
        'M  V30 21 C -0.440232 -0.750000 0.000000 0\n'
        'M  V30 END ATOM\n'
        'M  V30 BEGIN BOND\n'
        'M  V30 1 2 1 2\n'
        'M  V30 2 1 2 3\n'
        'M  V30 3 1 3 4\n'
        'M  V30 4 2 4 5\n'
        'M  V30 5 1 4 6\n'
        'M  V30 6 1 6 7 CFG=3\n'
        'M  V30 7 1 7 8 CFG=3\n'
        'M  V30 8 1 8 9\n'
        'M  V30 9 2 9 10\n'
        'M  V30 10 1 10 11\n'
        'M  V30 11 2 11 12\n'
        'M  V30 12 1 12 13\n'
        'M  V30 13 2 13 14\n'
        'M  V30 14 1 14 15\n'
        'M  V30 15 1 15 16\n'
        'M  V30 16 2 16 17\n'
        'M  V30 17 1 17 18\n'
        'M  V30 18 2 18 19\n'
        'M  V30 19 1 19 20\n'
        'M  V30 20 2 20 21\n'
        'M  V30 21 1 7 2\n'
        'M  V30 22 1 21 8\n'
        'M  V30 23 1 15 6\n'
        'M  V30 24 1 21 16\n'
        'M  V30 25 1 14 9\n'
        'M  V30 END BOND\n'
        'M  V30 BEGIN COLLECTION\n'
        'M  V30 MDLV30/STERAC1 ATOMS=(2 6 7)\n'
        'M  V30 END COLLECTION\n'
        'M  V30 END CTAB\n'
        'M  END\n'
    ),
    cas='5443-16-3',
    note=None,
    group='final-products',
    chemical_classes=('anhydrides',),
    mw=276.29,
    mw_override=False,
    article_number='CH-0026',
)

ETHANOL = DemoSubstance(
    name='Ethanol',
    name_de='Ethanol',
    short_name=None,
    formula='C2H6O',
    smiles='CCO',
    molfile=(
        'ethanol\n'
        '     RDKit          2D\n'
        '\n'
        '  3  2  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -0.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.5000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.2500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        'M  END\n'
    ),
    cas='64-17-5',
    note=None,
    group='reagents',
    chemical_classes=('alcohols',),
    mw=46.07,
    mw_override=False,
    article_number=None,
)

ETHYL_ACETATE = DemoSubstance(
    name='Ethyl acetate',
    name_de='Ethylacetat',
    short_name=None,
    formula='C4H8O2',
    smiles='CCOC(C)=O',
    molfile=(
        'ethyl-acetate\n'
        '     RDKit          2D\n'
        '\n'
        '  6  5  0  0  0  0  0  0  0  0999 V2000\n'
        '   -2.8748   -0.2197    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.4825    0.3386    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.3029   -0.5880    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0893   -0.0297    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2689   -0.9563    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.3020    1.4551    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        '  4  6  2  0\n'
        'M  END\n'
    ),
    cas='141-78-6',
    note=None,
    group='reagents',
    chemical_classes=('esters',),
    mw=88.11,
    mw_override=False,
    article_number=None,
)

ETHYL_ACETOACETATE = DemoSubstance(
    name='Ethyl acetoacetate',
    name_de='Acetessigsäureethylester',
    short_name=None,
    formula='C6H10O3',
    smiles='CCOC(=O)CC(C)=O',
    molfile=(
        'ethyl-acetoacetate\n'
        '     RDKit          2D\n'
        '\n'
        '  9  8  0  0  0  0  0  0  0  0999 V2000\n'
        '   -4.2336   -0.4002    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.8768    0.2394    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.6444   -0.6157    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.2877    0.0239    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.1633    1.5188    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.9447   -0.8312    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.3014   -0.1915    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.5338   -1.0467    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.4259    1.3033    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  4  6  1  0\n'
        '  6  7  1  0\n'
        '  7  8  1  0\n'
        '  7  9  2  0\n'
        'M  END\n'
    ),
    cas='141-97-9',
    note=None,
    group='starting-materials',
    chemical_classes=('esters',),
    mw=130.14,
    mw_override=False,
    article_number=None,
)

ETHYLBENZENE = DemoSubstance(
    name='Ethylbenzene',
    name_de='Ethylbenzol',
    short_name=None,
    formula='C8H10',
    smiles='CCc1ccccc1',
    molfile=(
        'ethylbenzene\n'
        '     RDKit          2D\n'
        '\n'
        '  8  8  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.0851    0.4695    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.0677   -0.6327    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6045   -0.3028    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4129   -1.4050    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8762   -1.0750    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.3221    0.3572    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.3047    1.4594    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.1586    1.1294    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  3  1  0\n'
        'M  END\n'
    ),
    cas='100-41-4',
    note=None,
    group='starting-materials',
    chemical_classes=('hydrocarbons',),
    mw=106.17,
    mw_override=False,
    article_number=None,
)

ETHYL_CINNAMATE = DemoSubstance(
    name='Ethyl (E)-cinnamate',
    name_de='(E)-Zimtsäureethylester',
    short_name=None,
    formula='C11H12O2',
    smiles='CCOC(=O)/C=C/c1ccccc1',
    molfile=(
        'ethyl-cinnamate\n'
        '     RDKit          2D\n'
        '\n'
        ' 13 13  0  0  0  0  0  0  0  0999 V2000\n'
        '   -5.9021    1.0545    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.7552    0.0877    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.3445    0.5976    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.1976   -0.3692    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.4615   -1.8458    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7869    0.1406    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3599   -0.8262    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.7706   -0.3164    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.9175   -1.2831    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.3282   -0.7733    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.5920    0.7033    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.4452    1.6701    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.0345    1.1603    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  4  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9 10  1  0\n'
        ' 10 11  2  0\n'
        ' 11 12  1  0\n'
        ' 12 13  2  0\n'
        ' 13  8  1  0\n'
        'M  END\n'
    ),
    cas='103-36-6',
    note=None,
    group='intermediates',
    chemical_classes=('esters',),
    mw=176.22,
    mw_override=False,
    article_number=None,
)

ETHYL_LACTATE = DemoSubstance(
    name='Ethyl lactate',
    name_de='Milchsäureethylester',
    short_name=None,
    formula='C5H10O3',
    smiles='CCOC(=O)C(C)O',
    molfile=(
        'ethyl-lactate\n'
        '     RDKit          2D\n'
        '\n'
        '  8  7  0  0  0  0  0  0  0  0999 V2000\n'
        '    3.5551    0.5134    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2862   -0.2864    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.9590    0.4126    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.3100   -0.3873    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.2517   -1.8862    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.6371    0.3117    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.9061   -0.4882    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.6954    1.8105    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  4  6  1  0\n'
        '  6  7  1  0\n'
        '  6  8  1  0\n'
        'M  END\n'
    ),
    cas='97-64-3',
    note=None,
    group='starting-materials',
    chemical_classes=('esters',),
    mw=118.13,
    mw_override=False,
    article_number=None,
)

ETHYL_TETRAHYDROPYRIMIDINONE_CARBOXYLATE = DemoSubstance(
    name=(
        'Ethyl '
        '6-methyl-2-oxo-4-phenyl-1,2,3,4-tetrahydropyrimidine-5-carboxylate'
    ),
    name_de=(
        '6-Methyl-2-oxo-4-phenyl-1,2,3,4-tetrahydropyrimidin-5-carbonsäureethyl'
        'ester'
    ),
    short_name=None,
    formula='C14H16N2O3',
    smiles='CCOC(=O)C1=C(C)NC(=O)NC1c1ccccc1',
    molfile=(
        'ethyl-tetrahydropyrimidinone-carboxylate\n'
        '     RDKit          2D\n'
        '\n'
        ' 19 20  0  0  0  0  0  0  0  0999 V2000\n'
        '   -4.4873    3.1404    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0353    2.7641    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6351    1.3185    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.1831    0.9422    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.1312    2.0116    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7829   -0.5034    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.8348   -1.5728    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.2868   -1.1965    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.4346   -3.0184    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0174   -3.3947    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.4176   -4.8403    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0693   -2.3253    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.6692   -0.8797    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.7210    0.1897    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.1731   -0.1866    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.2249    0.8828    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8248    2.3284    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.3727    2.7047    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.3209    1.6353    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  4  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  7  9  1  0\n'
        '  9 10  1  0\n'
        ' 10 11  2  0\n'
        ' 10 12  1  0\n'
        ' 12 13  1  0\n'
        ' 13 14  1  0\n'
        ' 14 15  2  0\n'
        ' 15 16  1  0\n'
        ' 16 17  2  0\n'
        ' 17 18  1  0\n'
        ' 18 19  2  0\n'
        ' 13  6  1  0\n'
        ' 19 14  1  0\n'
        'M  END\n'
    ),
    cas='5395-36-8',
    note=None,
    group='final-products',
    chemical_classes=('heterocycles',),
    mw=260.29,
    mw_override=False,
    article_number='CH-0033',
)

ETHYL_TRIPHENYLPHOSPHORANYLIDENE_ACETATE = DemoSubstance(
    name='Ethyl (triphenylphosphoranylidene)acetate',
    name_de='(Triphenylphosphoranyliden)essigsäureethylester',
    short_name=None,
    formula='C22H21O2P',
    smiles='CCOC(=O)C=P(c1ccccc1)(c1ccccc1)c1ccccc1',
    molfile=(
        'ethyl-triphenylphosphoranylidene-acetate\n'
        '     RDKit          2D\n'
        '\n'
        ' 25 27  0  0  0  0  0  0  0  0999 V2000\n'
        '    6.1162   -1.9235    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.9633   -0.9639    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.5558   -1.4826    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.4029   -0.5230    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.7867    0.1757    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.9955   -1.0416    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.2367   -0.1862    0.0000 P   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5388    0.5585    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5449    2.0585    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.8469    2.8033    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.1429    2.0480    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.1368    0.5480    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.8348   -0.1967    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.5080    1.1159    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.0018    1.2527    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.6301    2.6147    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.7648    3.8400    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.2710    3.7031    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.3574    2.3411    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.9814   -1.4883    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.4814   -1.4943    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.2262   -2.7964    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.4709   -4.0924    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.9709   -4.0863    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.2262   -2.7843    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  4  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9 10  1  0\n'
        ' 10 11  2  0\n'
        ' 11 12  1  0\n'
        ' 12 13  2  0\n'
        '  7 14  1  0\n'
        ' 14 15  2  0\n'
        ' 15 16  1  0\n'
        ' 16 17  2  0\n'
        ' 17 18  1  0\n'
        ' 18 19  2  0\n'
        '  7 20  1  0\n'
        ' 20 21  2  0\n'
        ' 21 22  1  0\n'
        ' 22 23  2  0\n'
        ' 23 24  1  0\n'
        ' 24 25  2  0\n'
        ' 13  8  1  0\n'
        ' 19 14  1  0\n'
        ' 25 20  1  0\n'
        'M  END\n'
    ),
    cas='1099-45-2',
    note=None,
    group='reagents',
    chemical_classes=('esters', 'organophosphorus-compounds'),
    mw=348.38,
    mw_override=False,
    article_number=None,
)

HEPTANE = DemoSubstance(
    name='Heptane',
    name_de='Heptan',
    short_name=None,
    formula='C7H16',
    smiles='CCCCCCC',
    molfile=(
        'heptane\n'
        '     RDKit          2D\n'
        '\n'
        '  7  6  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.8971   -0.3214    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981    0.4286    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990   -0.3214    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.4286    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.3214    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981    0.4286    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971   -0.3214    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        'M  END\n'
    ),
    cas='142-82-5',
    note=None,
    group='reagents',
    chemical_classes=('hydrocarbons',),
    mw=100.21,
    mw_override=False,
    article_number=None,
)

HEXANE = DemoSubstance(
    name='Hexane',
    name_de='Hexan',
    short_name=None,
    formula='C6H14',
    smiles='CCCCCC',
    molfile=(
        'hexane\n'
        '     RDKit          2D\n'
        '\n'
        '  6  5  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.2624   -0.2097    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9270    0.4734    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6677   -0.3416    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.6677    0.3416    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.9270   -0.4734    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.2624    0.2097    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        'M  END\n'
    ),
    cas='110-54-3',
    note=None,
    group='starting-materials',
    chemical_classes=('hydrocarbons',),
    mw=86.18,
    mw_override=False,
    article_number=None,
)

HEXANE_2_5_DIONE = DemoSubstance(
    name='Hexane-2,5-dione',
    name_de='Hexan-2,5-dion',
    short_name=None,
    formula='C6H10O2',
    smiles='CC(=O)CCC(C)=O',
    molfile=(
        'hexane-2-5-dione\n'
        '     RDKit          2D\n'
        '\n'
        '  8  7  0  0  0  0  0  0  0  0999 V2000\n'
        '    3.1182    0.9820    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.9843    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2678   -1.4730    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.5669    0.4910    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.5669   -0.4910    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9843   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.1182   -0.9820    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2678    1.4730    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  6  8  2  0\n'
        'M  END\n'
    ),
    cas='110-13-4',
    note=None,
    group='starting-materials',
    chemical_classes=('ketones',),
    mw=114.14,
    mw_override=False,
    article_number=None,
)

HEXAPHENYLBENZENE = DemoSubstance(
    name='Hexaphenylbenzene',
    name_de='Hexaphenylbenzol',
    short_name=None,
    formula='C42H30',
    smiles=(
        'c1(-c2ccccc2)c(-c2ccccc2)c(-c2ccccc2)c(-c2ccccc2)c(-c2ccccc2)c1-c1cccc'
        'c1'
    ),
    molfile=(
        'hexaphenylbenzene\n'
        '     RDKit          2D\n'
        '\n'
        ' 42 48  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.5000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0000   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.2500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -6.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.2500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000   -2.5981    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0000   -2.5981    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7500   -3.8971    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0000   -5.1962    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000   -5.1962    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500   -3.8971    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5000   -2.5981    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -3.8971    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5000   -5.1962    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0000   -5.1962    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7500   -3.8971    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0000   -2.5981    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5000   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0000   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.2500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    6.0000   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.2500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5000    2.5981    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0000    2.5981    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7500    3.8971    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0000    5.1962    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5000    5.1962    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500    3.8971    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000    2.5981    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500    3.8971    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000    5.1962    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0000    5.1962    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7500    3.8971    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0000    2.5981    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  1  8  1  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        '  8 15  2  0\n'
        ' 15 16  1  0\n'
        ' 16 17  2  0\n'
        ' 17 18  1  0\n'
        ' 18 19  2  0\n'
        ' 19 20  1  0\n'
        ' 20 21  2  0\n'
        ' 15 22  1  0\n'
        ' 22 23  1  0\n'
        ' 23 24  2  0\n'
        ' 24 25  1  0\n'
        ' 25 26  2  0\n'
        ' 26 27  1  0\n'
        ' 27 28  2  0\n'
        ' 22 29  2  0\n'
        ' 29 30  1  0\n'
        ' 30 31  2  0\n'
        ' 31 32  1  0\n'
        ' 32 33  2  0\n'
        ' 33 34  1  0\n'
        ' 34 35  2  0\n'
        ' 29 36  1  0\n'
        ' 36 37  1  0\n'
        ' 37 38  2  0\n'
        ' 38 39  1  0\n'
        ' 39 40  2  0\n'
        ' 40 41  1  0\n'
        ' 41 42  2  0\n'
        ' 36  1  2  0\n'
        ' 42 37  1  0\n'
        '  7  2  1  0\n'
        ' 14  9  1  0\n'
        ' 21 16  1  0\n'
        ' 28 23  1  0\n'
        ' 35 30  1  0\n'
        'M  END\n'
    ),
    cas='992-04-1',
    note=None,
    group='final-products',
    chemical_classes=('hydrocarbons',),
    mw=534.7,
    mw_override=False,
    article_number='CH-0022',
)

HYDROGEN_CHLORIDE = DemoSubstance(
    name='Hydrogen chloride',
    name_de='Chlorwasserstoff',
    short_name=None,
    formula='HCl',
    smiles='Cl',
    molfile=(
        'hydrogen-chloride\n'
        '     RDKit          2D\n'
        '\n'
        '  1  0  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    0.0000    0.0000 Cl  0  0  0  0  0  0  0  0  0  0  0  0\n'
        'M  END\n'
    ),
    cas='7647-01-0',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-acids',),
    mw=36.46,
    mw_override=False,
    article_number=None,
)

IODINE = DemoSubstance(
    name='Iodine',
    name_de='Iod',
    short_name=None,
    formula='I2',
    smiles='II',
    molfile=(
        'iodine\n'
        '     RDKit          2D\n'
        '\n'
        '  2  1  0  0  0  0  0  0  0  0999 V2000\n'
        '   -0.7500    0.0000    0.0000 I   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -0.0000    0.0000 I   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        'M  END\n'
    ),
    cas='7553-56-2',
    note=None,
    group='reagents',
    chemical_classes=('elements',),
    mw=253.81,
    mw_override=False,
    article_number=None,
)

IRON_III_CHLORIDE = DemoSubstance(
    name='Iron(III) chloride',
    name_de='Eisen(III)-chlorid',
    short_name=None,
    formula='Cl3Fe',
    smiles='[Fe+3].[Cl-].[Cl-].[Cl-]',
    molfile=(
        'iron-iii-chloride\n'
        '     RDKit          2D\n'
        '\n'
        '  4  0  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.0000    0.0000    0.0000 Fe  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 Cl  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0000    0.0000    0.0000 Cl  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.0000    0.0000 Cl  0  0  0  0  0  0  0  0  0  0  0  0\n'
        'M  CHG  4   1   3   2  -1   3  -1   4  -1\n'
        'M  END\n'
    ),
    cas='7705-08-0',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=162.2,
    mw_override=False,
    article_number=None,
)

ISOBORNEOL = DemoSubstance(
    name='Isoborneol (racemic)',
    name_de='Isoborneol (racemisch)',
    short_name=None,
    formula='C10H18O',
    smiles='CC1(C)[C@@H]2CC[C@@]1(C)[C@H](O)C2 |&1:3,6,8|',
    molfile=(
        'isoborneol\n'
        '     RDKit          2D\n'
        '\n'
        '  0  0  0  0  0  0  0  0  0  0999 V3000\n'
        'M  V30 BEGIN CTAB\n'
        'M  V30 COUNTS 11 12 0 0 0\n'
        'M  V30 BEGIN ATOM\n'
        'M  V30 1 C -0.726136 -1.693012 0.000000 0\n'
        'M  V30 2 C 0.018081 -0.390652 0.000000 0\n'
        'M  V30 3 C -1.474391 -0.240555 0.000000 0\n'
        'M  V30 4 C 1.293664 -1.179884 0.000000 0\n'
        'M  V30 5 C 2.438445 -0.210618 0.000000 0\n'
        'M  V30 6 C 1.870375 1.177653 0.000000 0\n'
        'M  V30 7 C 0.374508 1.066386 0.000000 0\n'
        'M  V30 8 C -0.594758 2.211167 0.000000 0\n'
        'M  V30 9 C -0.770273 0.097120 0.000000 0\n'
        'M  V30 10 O -2.227311 0.453547 0.000000 0\n'
        'M  V30 11 C -0.202204 -1.291151 0.000000 0\n'
        'M  V30 END ATOM\n'
        'M  V30 BEGIN BOND\n'
        'M  V30 1 1 1 2\n'
        'M  V30 2 1 2 3\n'
        'M  V30 3 1 4 2 CFG=1\n'
        'M  V30 4 1 4 5\n'
        'M  V30 5 1 5 6\n'
        'M  V30 6 1 6 7\n'
        'M  V30 7 1 7 8 CFG=1\n'
        'M  V30 8 1 7 9\n'
        'M  V30 9 1 9 10 CFG=1\n'
        'M  V30 10 1 9 11\n'
        'M  V30 11 1 7 2\n'
        'M  V30 12 1 11 4\n'
        'M  V30 END BOND\n'
        'M  V30 BEGIN COLLECTION\n'
        'M  V30 MDLV30/STERAC1 ATOMS=(3 4 7 9)\n'
        'M  V30 END COLLECTION\n'
        'M  V30 END CTAB\n'
        'M  END\n'
    ),
    cas='124-76-5',
    note=None,
    group='final-products',
    chemical_classes=('alcohols',),
    mw=154.25,
    mw_override=False,
    article_number='CH-0028',
)

ISOPENTYL_ACETATE = DemoSubstance(
    name='Isopentyl acetate',
    name_de='Isopentylacetat',
    short_name=None,
    formula='C7H14O2',
    smiles='CC(C)CCOC(C)=O',
    molfile=(
        'isopentyl-acetate\n'
        '     RDKit          2D\n'
        '\n'
        '  9  8  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.8971    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981   -1.5000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.8971    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981   -1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  7  8  1  0\n'
        '  7  9  2  0\n'
        'M  END\n'
    ),
    cas='123-92-2',
    note=None,
    group='final-products',
    chemical_classes=('esters',),
    mw=130.19,
    mw_override=False,
    article_number='CH-0016',
)

ISOPENTYL_ALCOHOL = DemoSubstance(
    name='Isopentyl alcohol',
    name_de='Isopentylalkohol',
    short_name=None,
    formula='C5H12O',
    smiles='CC(C)CCO',
    molfile=(
        'isopentyl-alcohol\n'
        '     RDKit          2D\n'
        '\n'
        '  6  5  0  0  0  0  0  0  0  0999 V2000\n'
        '   -2.2689    0.9563    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.0893    0.0297    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.3020   -1.4551    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3029    0.5880    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.4825   -0.3386    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.8748    0.2197    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        'M  END\n'
    ),
    cas='123-51-3',
    note=None,
    group='starting-materials',
    chemical_classes=('alcohols',),
    mw=88.15,
    mw_override=False,
    article_number=None,
)

LITHIUM_CHLORIDE = DemoSubstance(
    name='Lithium chloride',
    name_de='Lithiumchlorid',
    short_name=None,
    formula='ClLi',
    smiles='[Li+].[Cl-]',
    molfile=(
        'lithium-chloride\n'
        '     RDKit          2D\n'
        '\n'
        '  2  0  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    0.0000    0.0000 Li  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '    1.0000    0.0000    0.0000 Cl  0  0  0  0  0  0  0  0  0  0  0  0\n'
        'M  CHG  2   1   1   2  -1\n'
        'M  END\n'
    ),
    cas='7447-41-8',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=42.39,
    mw_override=False,
    article_number=None,
)

MAGNESIUM = DemoSubstance(
    name='Magnesium',
    name_de='Magnesium',
    short_name=None,
    formula='Mg',
    smiles='[Mg]',
    molfile=(
        'magnesium\n'
        '     RDKit          2D\n'
        '\n'
        '  1  0  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    0.0000    0.0000 Mg  0  0  0  0  0 15  0  0  0  0  0  0\n'
        'M  END\n'
    ),
    cas='7439-95-4',
    note=None,
    group='reagents',
    chemical_classes=('elements',),
    mw=24.31,
    mw_override=False,
    article_number=None,
)

MALEIC_ANHYDRIDE = DemoSubstance(
    name='Maleic anhydride',
    name_de='Maleinsäureanhydrid',
    short_name=None,
    formula='C4H2O3',
    smiles='O=C1OC(=O)C=C1',
    molfile=(
        'maleic-anhydride\n'
        '     RDKit          2D\n'
        '\n'
        '  7  7  0  0  0  0  0  0  0  0999 V2000\n'
        '   -2.6401   -0.6127    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2135   -0.1492    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -1.0309    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2135   -0.1492    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.6401   -0.6127    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500    1.2774    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500    1.2774    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  4  6  1  0\n'
        '  6  7  2  0\n'
        '  7  2  1  0\n'
        'M  END\n'
    ),
    cas='108-31-6',
    note=None,
    group='starting-materials',
    chemical_classes=('anhydrides',),
    mw=98.06,
    mw_override=False,
    article_number=None,
)

MALONIC_ACID = DemoSubstance(
    name='Malonic acid',
    name_de='Malonsäure',
    short_name=None,
    formula='C3H4O4',
    smiles='O=C(O)CC(=O)O',
    molfile=(
        'malonic-acid\n'
        '     RDKit          2D\n'
        '\n'
        '  7  6  0  0  0  0  0  0  0  0999 V2000\n'
        '    1.2990    1.3929    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.1071    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5981   -0.8571    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -0.8571    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990   -0.1071    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    1.3929    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5981   -0.8571    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  5  7  1  0\n'
        'M  END\n'
    ),
    cas='141-82-2',
    note=None,
    group='starting-materials',
    chemical_classes=('carboxylic-acids',),
    mw=104.06,
    mw_override=False,
    article_number=None,
)

METHANOL = DemoSubstance(
    name='Methanol',
    name_de='Methanol',
    short_name=None,
    formula='CH4O',
    smiles='CO',
    molfile=(
        'methanol\n'
        '     RDKit          2D\n'
        '\n'
        '  2  1  0  0  0  0  0  0  0  0999 V2000\n'
        '   -0.7500    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        'M  END\n'
    ),
    cas='67-56-1',
    note=None,
    group='reagents',
    chemical_classes=('alcohols',),
    mw=32.04,
    mw_override=False,
    article_number=None,
)

METHYL_BENZOATE = DemoSubstance(
    name='Methyl benzoate',
    name_de='Benzoesäuremethylester',
    short_name=None,
    formula='C8H8O2',
    smiles='COC(=O)c1ccccc1',
    molfile=(
        'methyl-benzoate\n'
        '     RDKit          2D\n'
        '\n'
        ' 10 10  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.7977    0.6707    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.3110    0.8699    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.3951   -0.3180    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9660   -1.7051    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0916   -0.1188    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0075   -1.3067    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.4942   -1.1075    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0650    0.2796    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.1491    1.4676    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.6624    1.2683    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  3  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10  5  1  0\n'
        'M  END\n'
    ),
    cas='93-58-3',
    note=None,
    group='intermediates',
    chemical_classes=('esters',),
    mw=136.15,
    mw_override=False,
    article_number=None,
)

METHYL_BIPHENYL_4_CARBOXYLATE = DemoSubstance(
    name='Methyl biphenyl-4-carboxylate',
    name_de='Biphenyl-4-carbonsäuremethylester',
    short_name=None,
    formula='C14H12O2',
    smiles='COC(=O)c1ccc(-c2ccccc2)cc1',
    molfile=(
        'methyl-biphenyl-4-carboxylate\n'
        '     RDKit          2D\n'
        '\n'
        ' 16 17  0  0  0  0  0  0  0  0999 V2000\n'
        '   -6.0014    0.9518    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.5029    1.0185    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.6958   -0.2458    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.3873   -1.5770    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.1973   -0.1791    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.3903   -1.4435    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.1082   -1.3768    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7997   -0.0457    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2982    0.0211    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.1053   -1.2433    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.6038   -1.1766    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.2952    0.1545    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.4882    1.4189    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.9897    1.3522    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0073    1.2187    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5059    1.1520    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  3  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        '  8 15  2  0\n'
        ' 15 16  1  0\n'
        ' 16  5  2  0\n'
        ' 14  9  1  0\n'
        'M  END\n'
    ),
    cas='720-75-2',
    note=None,
    group='intermediates',
    chemical_classes=('esters',),
    mw=212.25,
    mw_override=False,
    article_number=None,
)

METHYL_SALICYLATE = DemoSubstance(
    name='Methyl salicylate',
    name_de='Salicylsäuremethylester',
    short_name=None,
    formula='C8H8O3',
    smiles='COC(=O)c1ccccc1O',
    molfile=(
        'methyl-salicylate\n'
        '     RDKit          2D\n'
        '\n'
        ' 11 11  0  0  0  0  0  0  0  0999 V2000\n'
        '   -3.7822    0.3781    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2994    0.6045    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.3619   -0.5664    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9072   -1.9638    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.1209   -0.3399    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0584   -1.5109    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5412   -1.2844    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0865    0.1130    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.1490    1.2839    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.6662    1.0574    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.2713    2.2284    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  3  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 10  5  1  0\n'
        'M  END\n'
    ),
    cas='119-36-8',
    note=None,
    group='starting-materials',
    chemical_classes=('esters', 'phenols'),
    mw=152.15,
    mw_override=False,
    article_number=None,
)

N_BENZYLBIPHENYL_4_CARBOXAMIDE = DemoSubstance(
    name='N-Benzylbiphenyl-4-carboxamide',
    name_de='N-Benzylbiphenyl-4-carboxamid',
    short_name=None,
    formula='C20H17NO',
    smiles='O=C(NCc1ccccc1)c1ccc(-c2ccccc2)cc1',
    molfile=(
        'n-benzylbiphenyl-4-carboxamide\n'
        '     RDKit          2D\n'
        '\n'
        ' 22 24  0  0  0  0  0  0  0  0999 V2000\n'
        '    1.5319   -3.0615    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2306   -1.5921    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.3525   -0.5964    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7757   -1.0701    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.8976   -0.0745    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    6.3208   -0.5482    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    7.4427    0.4475    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    7.1414    1.9169    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.7182    2.3906    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.5963    1.3950    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.1926   -1.1183    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4939    0.3511    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9172    0.8249    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.0390   -0.1708    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.4623    0.3029    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.7636    1.7724    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -6.1868    2.2461    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -7.3087    1.2504    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -7.0074   -0.2190    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.5842   -0.6927    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.7377   -1.6402    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.3145   -2.1140    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  2  0\n'
        '  2 11  1  0\n'
        ' 11 12  1  0\n'
        ' 12 13  2  0\n'
        ' 13 14  1  0\n'
        ' 14 15  1  0\n'
        ' 15 16  2  0\n'
        ' 16 17  1  0\n'
        ' 17 18  2  0\n'
        ' 18 19  1  0\n'
        ' 19 20  2  0\n'
        ' 14 21  2  0\n'
        ' 21 22  1  0\n'
        ' 10  5  1  0\n'
        ' 22 11  2  0\n'
        ' 20 15  1  0\n'
        'M  END\n'
    ),
    cas='328023-32-1',
    note=None,
    group='final-products',
    chemical_classes=('amides',),
    mw=287.36,
    mw_override=False,
    article_number='CH-0024',
)

NEW_COMPOUND_7 = DemoSubstance(
    name='New compound 7',
    name_de='Neuverbindung 7',
    short_name=None,
    group='final-products',
    chemical_classes=('carbonyl-compounds',),
    formula=None,
    mw=None,
    smiles=None,
    molfile=None,
    cas=None,
    note=None,
    mw_override=False,
    article_number='NV-0007',
)

PALLADIUM_ACETATE = DemoSubstance(
    name='Palladium(II) acetate',
    name_de='Palladium(II)-acetat',
    short_name=None,
    formula='C4H6O4Pd',
    smiles='CC(=O)[O-].CC(=O)[O-].[Pd+2]',
    molfile=(
        'palladium-acetate\n'
        '     RDKit          2D\n'
        '\n'
        '  9  6  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    2.5000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    3.2500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    4.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    2.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2990    0.0000    0.0000 Pd  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  6  8  1  0\n'
        'M  CHG  3   4  -1   8  -1   9   2\n'
        'M  END\n'
    ),
    cas='3375-31-3',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=224.51,
    mw_override=False,
    article_number=None,
)

PETROLEUM_ETHER = DemoSubstance(
    name='Petroleum ether',
    name_de='Petrolether',
    short_name=None,
    formula=None,
    smiles=None,
    molfile=None,
    cas='8032-32-4',
    note=None,
    group='reagents',
    chemical_classes=('hydrocarbons',),
    mw=None,
    mw_override=False,
    article_number=None,
)

PHENETHYL_ALCOHOL = DemoSubstance(
    name='2-Phenylethanol',
    name_de='2-Phenylethanol',
    short_name=None,
    formula='C8H10O',
    smiles='OCCc1ccccc1',
    molfile=(
        'phenethyl-alcohol\n'
        '     RDKit          2D\n'
        '\n'
        '  9  9  0  0  0  0  0  0  0  0999 V2000\n'
        '   -4.0444    0.0606    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5865    0.4135    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5520   -0.6727    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0941   -0.3198    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.9405   -1.4059    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.3984   -1.0531    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.8217    0.3860    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.7872    1.4721    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3293    1.1192    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9  4  1  0\n'
        'M  END\n'
    ),
    cas='60-12-8',
    note=None,
    group='starting-materials',
    chemical_classes=('alcohols',),
    mw=122.17,
    mw_override=False,
    article_number=None,
)

PHENYLBORONIC_ACID = DemoSubstance(
    name='Phenylboronic acid',
    name_de='Phenylboronsäure',
    short_name='PhB(OH)2',
    formula='C6H7BO2',
    smiles='OB(O)c1ccccc1',
    molfile=(
        'phenylboronic-acid\n'
        '     RDKit          2D\n'
        '\n'
        '  9  9  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.5833   -1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8333    0.0000    0.0000 B   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5833    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3333   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4167    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9167    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6667    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9167   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4167   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9  4  1  0\n'
        'M  END\n'
    ),
    cas='98-80-6',
    note=None,
    group='reagents',
    chemical_classes=('organoboron-compounds',),
    mw=121.93,
    mw_override=False,
    article_number=None,
)

PHOSPHORIC_ACID = DemoSubstance(
    name='Phosphoric acid',
    name_de='Phosphorsäure',
    short_name=None,
    formula='H3O4P',
    smiles='OP(=O)(O)O',
    molfile=(
        'phosphoric-acid\n'
        '     RDKit          2D\n'
        '\n'
        '  5  4  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000   -0.0000    0.0000 P   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  2  5  1  0\n'
        'M  END\n'
    ),
    cas='7664-38-2',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-acids',),
    mw=97.99,
    mw_override=False,
    article_number=None,
)

PIPERIDINE = DemoSubstance(
    name='Piperidine',
    name_de='Piperidin',
    short_name=None,
    formula='C5H11N',
    smiles='N1CCCCC1',
    molfile=(
        'piperidine\n'
        '     RDKit          2D\n'
        '\n'
        '  6  6  0  0  0  0  0  0  0  0999 V2000\n'
        '    1.5000    0.0000    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  1  1  0\n'
        'M  END\n'
    ),
    cas='110-89-4',
    note=None,
    group='reagents',
    chemical_classes=('amines',),
    mw=85.15,
    mw_override=False,
    article_number=None,
)

POTASSIUM_CARBONATE = DemoSubstance(
    name='Potassium carbonate',
    name_de='Kaliumcarbonat',
    short_name=None,
    formula='CK2O3',
    smiles='[K+].[K+].[O-]C(=O)[O-]',
    molfile=(
        'potassium-carbonate\n'
        '     RDKit          2D\n'
        '\n'
        '  6  3  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    1.7500    0.0000 K   0  0  0  0  0 15  0  0  0  0  0  0\n'
        '    2.2990    0.0000    0.0000 K   0  0  0  0  0 15  0  0  0  0  0  0\n'
        '    1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  4  6  1  0\n'
        'M  CHG  4   1   1   2   1   3  -1   6  -1\n'
        'M  END\n'
    ),
    cas='584-08-7',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-bases',),
    mw=138.2,
    mw_override=False,
    article_number=None,
)

POTASSIUM_HYDROXIDE = DemoSubstance(
    name='Potassium hydroxide',
    name_de='Kaliumhydroxid',
    short_name=None,
    formula='HKO',
    smiles='[K+].[OH-]',
    molfile=(
        'potassium-hydroxide\n'
        '     RDKit          2D\n'
        '\n'
        '  2  0  0  0  0  0  0  0  0  0999 V2000\n'
        '    1.0000    0.0000    0.0000 K   0  0  0  0  0 15  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        'M  CHG  2   1   1   2  -1\n'
        'M  END\n'
    ),
    cas='1310-58-3',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-bases',),
    mw=56.11,
    mw_override=False,
    article_number=None,
)

PYRIDINE = DemoSubstance(
    name='Pyridine',
    name_de='Pyridin',
    short_name=None,
    formula='C5H5N',
    smiles='c1ccncc1',
    molfile=(
        'pyridine\n'
        '     RDKit          2D\n'
        '\n'
        '  6  6  0  0  0  0  0  0  0  0999 V2000\n'
        '    1.5000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000    0.0000    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  1  1  0\n'
        'M  END\n'
    ),
    cas='110-86-1',
    note=None,
    group='reagents',
    chemical_classes=('heterocycles',),
    mw=79.1,
    mw_override=False,
    article_number=None,
)

SALICYLIC_ACID = DemoSubstance(
    name='Salicylic acid',
    name_de='Salicylsäure',
    short_name=None,
    formula='C7H6O3',
    smiles='OC(=O)c1ccccc1O',
    molfile=(
        'salicylic-acid\n'
        '     RDKit          2D\n'
        '\n'
        ' 10 10  0  0  0  0  0  0  0  0999 V2000\n'
        '   -2.5988    0.9104    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.7848   -0.3495    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.4688   -1.6844    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.2866   -0.2745    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.5274   -1.5344    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.0255   -1.4594    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.7096   -0.1244    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.8956    1.1355    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3975    1.0604    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.4166    2.3203    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  9 10  1  0\n'
        '  9  4  1  0\n'
        'M  END\n'
    ),
    cas='69-72-7',
    note=None,
    group='intermediates',
    chemical_classes=('carboxylic-acids', 'phenols'),
    mw=138.12,
    mw_override=False,
    article_number=None,
)

SILICA = DemoSubstance(
    name='Silica gel',
    name_de='Kieselgel',
    short_name=None,
    formula=None,
    smiles=None,
    molfile=None,
    cas='7631-86-9',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-oxides',),
    mw=None,
    mw_override=False,
    article_number=None,
)

SODIUM_ACETATE = DemoSubstance(
    name='Sodium acetate',
    name_de='Natriumacetat',
    short_name=None,
    formula='C2H3NaO2',
    smiles='CC(=O)[O-].[Na+]',
    molfile=(
        'sodium-acetate\n'
        '     RDKit          2D\n'
        '\n'
        '  5  3  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    2.5000    0.0000 Na  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  1  0\n'
        'M  CHG  2   4  -1   5   1\n'
        'M  END\n'
    ),
    cas='127-09-3',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=82.03,
    mw_override=False,
    article_number=None,
)

SODIUM_BOROHYDRIDE = DemoSubstance(
    name='Sodium borohydride',
    name_de='Natriumborhydrid',
    short_name=None,
    formula='H4BNa',
    smiles='[Na+].[BH4-]',
    molfile=(
        'sodium-borohydride\n'
        '     RDKit          2D\n'
        '\n'
        '  2  0  0  0  0  0  0  0  0  0999 V2000\n'
        '    1.0000    0.0000    0.0000 Na  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 B   0  0  0  0  0  0  0  0  0  0  0  0\n'
        'M  CHG  2   1   1   2  -1\n'
        'M  END\n'
    ),
    cas='16940-66-2',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=37.83,
    mw_override=False,
    article_number=None,
)

SODIUM_BROMIDE = DemoSubstance(
    name='Sodium bromide',
    name_de='Natriumbromid',
    short_name=None,
    formula='BrNa',
    smiles='[Na+].[Br-]',
    molfile=(
        'sodium-bromide\n'
        '     RDKit          2D\n'
        '\n'
        '  2  0  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    0.0000    0.0000 Na  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '    1.0000    0.0000    0.0000 Br  0  0  0  0  0  0  0  0  0  0  0  0\n'
        'M  CHG  2   1   1   2  -1\n'
        'M  END\n'
    ),
    cas='7647-15-6',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=102.89,
    mw_override=False,
    article_number=None,
)

SODIUM_CHLORIDE = DemoSubstance(
    name='Sodium chloride',
    name_de='Natriumchlorid',
    short_name=None,
    formula='ClNa',
    smiles='[Na+].[Cl-]',
    molfile=(
        'sodium-chloride\n'
        '     RDKit          2D\n'
        '\n'
        '  2  0  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    0.0000    0.0000 Na  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '    1.0000    0.0000    0.0000 Cl  0  0  0  0  0  0  0  0  0  0  0  0\n'
        'M  CHG  2   1   1   2  -1\n'
        'M  END\n'
    ),
    cas='7647-14-5',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=58.44,
    mw_override=False,
    article_number=None,
)

SODIUM_HYDROGEN_CARBONATE = DemoSubstance(
    name='Sodium hydrogen carbonate',
    name_de='Natriumhydrogencarbonat',
    short_name=None,
    formula='CHNaO3',
    smiles='[Na+].O=C([O-])O',
    molfile=(
        'sodium-hydrogen-carbonate\n'
        '     RDKit          2D\n'
        '\n'
        '  5  3  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    1.7500    0.0000 Na  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '   -0.0000   -1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  2  3  2  0\n'
        '  3  4  1  0\n'
        '  3  5  1  0\n'
        'M  CHG  2   1   1   4  -1\n'
        'M  END\n'
    ),
    cas='144-55-8',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=84.01,
    mw_override=False,
    article_number=None,
)

SODIUM_HYDROGEN_SULFITE = DemoSubstance(
    name='Sodium hydrogen sulfite',
    name_de='Natriumhydrogensulfit',
    short_name=None,
    formula='HNaO3S',
    smiles='[Na+].[O-]S(=O)O',
    molfile=(
        'sodium-hydrogen-sulfite\n'
        '     RDKit          2D\n'
        '\n'
        '  5  3  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    2.5000    0.0000 Na  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '   -1.2990   -0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 S   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  3  5  1  0\n'
        'M  CHG  2   1   1   2  -1\n'
        'M  END\n'
    ),
    cas='7631-90-5',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=104.06,
    mw_override=False,
    article_number=None,
)

SODIUM_HYDROXIDE = DemoSubstance(
    name='Sodium hydroxide',
    name_de='Natriumhydroxid',
    short_name=None,
    formula='HNaO',
    smiles='[Na+].[OH-]',
    molfile=(
        'sodium-hydroxide\n'
        '     RDKit          2D\n'
        '\n'
        '  2  0  0  0  0  0  0  0  0  0999 V2000\n'
        '    1.0000    0.0000    0.0000 Na  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '    0.0000    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        'M  CHG  2   1   1   2  -1\n'
        'M  END\n'
    ),
    cas='1310-73-2',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-bases',),
    mw=40.0,
    mw_override=False,
    article_number=None,
)

SODIUM_HYPOCHLORITE = DemoSubstance(
    name='Sodium hypochlorite',
    name_de='Natriumhypochlorit',
    short_name=None,
    formula='ClNaO',
    smiles='[Na+].[O-]Cl',
    molfile=(
        'sodium-hypochlorite\n'
        '     RDKit          2D\n'
        '\n'
        '  3  1  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    1.0000    0.0000 Na  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '   -0.7500    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -0.0000    0.0000 Cl  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  2  3  1  0\n'
        'M  CHG  2   1   1   2  -1\n'
        'M  END\n'
    ),
    cas='7681-52-9',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=74.44,
    mw_override=False,
    article_number=None,
)

SODIUM_SULFATE = DemoSubstance(
    name='Sodium sulfate',
    name_de='Natriumsulfat',
    short_name=None,
    formula='Na2O4S',
    smiles='[Na+].[Na+].[O-]S(=O)(=O)[O-]',
    molfile=(
        'sodium-sulfate\n'
        '     RDKit          2D\n'
        '\n'
        '  7  4  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.2990    0.0000    0.0000 Na  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '    0.0000    2.2990    0.0000 Na  0  0  0  0  0 15  0  0  0  0  0  0\n'
        '   -1.2990   -0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000   -0.0000    0.0000 S   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  4  6  2  0\n'
        '  4  7  1  0\n'
        'M  CHG  4   1   1   2   1   3  -1   7  -1\n'
        'M  END\n'
    ),
    cas='7757-82-6',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-salts',),
    mw=142.04,
    mw_override=False,
    article_number=None,
)

SUCCINIC_ACID = DemoSubstance(
    name='Succinic acid',
    name_de='Bernsteinsäure',
    short_name=None,
    formula='C4H6O4',
    smiles='O=C(O)CCC(=O)O',
    molfile=(
        'succinic-acid\n'
        '     RDKit          2D\n'
        '\n'
        '  8  7  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.2678   -1.4730    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.9843   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.1182    0.9820    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.5669    0.4910    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.5669   -0.4910    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9843    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2678    1.4730    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.1182   -0.9820    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  2  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  6  8  1  0\n'
        'M  END\n'
    ),
    cas='110-15-6',
    note=None,
    group='starting-materials',
    chemical_classes=('carboxylic-acids',),
    mw=118.09,
    mw_override=False,
    article_number=None,
)

SULFURIC_ACID = DemoSubstance(
    name='Sulfuric acid',
    name_de='Schwefelsäure',
    short_name=None,
    formula='H2O4S',
    smiles='OS(=O)(=O)O',
    molfile=(
        'sulfuric-acid\n'
        '     RDKit          2D\n'
        '\n'
        '  5  4  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.2990   -0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000   -0.0000    0.0000 S   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500    1.2990    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  2  4  2  0\n'
        '  2  5  1  0\n'
        'M  END\n'
    ),
    cas='7664-93-9',
    note=None,
    group='reagents',
    chemical_classes=('inorganic-acids',),
    mw=98.08,
    mw_override=False,
    article_number=None,
)

TETRABUTYLAMMONIUM_BROMIDE = DemoSubstance(
    name='Tetrabutylammonium bromide',
    name_de='Tetrabutylammoniumbromid',
    short_name=None,
    formula='C16H36BrN',
    smiles='CCCC[N+](CCCC)(CCCC)CCCC.[Br-]',
    molfile=(
        'tetrabutylammonium-bromide\n'
        '     RDKit          2D\n'
        '\n'
        ' 18 16  0  0  0  0  0  0  0  0999 V2000\n'
        '   -5.0191    2.2094    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.5702    2.5976    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.5095    1.5370    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.0607    1.9252    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000    0.8645    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0607   -0.1961    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.6724   -1.6450    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.7331   -2.7057    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.3449   -4.1546    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0607    1.9252    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.5095    1.5370    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.5702    2.5976    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.0191    2.2094    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.0607   -0.1961    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.6724   -1.6450    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.7331   -2.7057    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.3449   -4.1546    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    3.5976    0.0000 Br  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  7  8  1  0\n'
        '  8  9  1  0\n'
        '  5 10  1  0\n'
        ' 10 11  1  0\n'
        ' 11 12  1  0\n'
        ' 12 13  1  0\n'
        '  5 14  1  0\n'
        ' 14 15  1  0\n'
        ' 15 16  1  0\n'
        ' 16 17  1  0\n'
        'M  CHG  2   5   1  18  -1\n'
        'M  END\n'
    ),
    cas='1643-19-2',
    note=None,
    group='reagents',
    chemical_classes=('quaternary-ammonium-salts',),
    mw=322.37,
    mw_override=False,
    article_number=None,
)

TETRAHYDROFURAN = DemoSubstance(
    name='Tetrahydrofuran',
    name_de='Tetrahydrofuran',
    short_name=None,
    formula='C4H8O',
    smiles='C1CCOC1',
    molfile=(
        'tetrahydrofuran\n'
        '     RDKit          2D\n'
        '\n'
        '  5  5  0  0  0  0  0  0  0  0999 V2000\n'
        '    1.2760   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3943    1.2135    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.0323    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.0323   -0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3943   -1.2135    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  1  0\n'
        '  5  1  1  0\n'
        'M  END\n'
    ),
    cas='109-99-9',
    note=None,
    group='reagents',
    chemical_classes=('ethers',),
    mw=72.11,
    mw_override=False,
    article_number=None,
)

TETRAPHENYLCYCLOPENTADIENONE = DemoSubstance(
    name='Tetraphenylcyclopentadienone',
    name_de='Tetraphenylcyclopentadienon',
    short_name=None,
    formula='C29H20O',
    smiles='O=C1C(c2ccccc2)=C(c2ccccc2)C(c2ccccc2)=C1c1ccccc1',
    molfile=(
        'tetraphenylcyclopentadienone\n'
        '     RDKit          2D\n'
        '\n'
        ' 30 34  0  0  0  0  0  0  0  0999 V2000\n'
        '   -0.0000    3.5386    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000    2.0386    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2135    1.1570    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.6401    1.6205    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.9520    3.0877    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.3786    3.5512    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.4933    2.5475    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -5.1814    1.0803    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7548    0.6168    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.7500   -0.2696    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.6317   -1.4831    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.1235   -1.3264    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.0051   -2.5399    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.3950   -3.9102    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9033   -4.0670    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.0216   -2.8535    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7500   -0.2696    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.6317   -1.4831    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0216   -2.8535    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.9033   -4.0670    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.3950   -3.9102    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.0051   -2.5399    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.1235   -1.3264    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2135    1.1570    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.6401    1.6205    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7548    0.6168    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.1814    1.0803    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.4933    2.5475    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.3786    3.5512    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.9520    3.0877    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  2  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  8  1  0\n'
        '  8  9  2  0\n'
        '  3 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        ' 14 15  1  0\n'
        ' 15 16  2  0\n'
        ' 10 17  1  0\n'
        ' 17 18  1  0\n'
        ' 18 19  2  0\n'
        ' 19 20  1  0\n'
        ' 20 21  2  0\n'
        ' 21 22  1  0\n'
        ' 22 23  2  0\n'
        ' 17 24  2  0\n'
        ' 24 25  1  0\n'
        ' 25 26  2  0\n'
        ' 26 27  1  0\n'
        ' 27 28  2  0\n'
        ' 28 29  1  0\n'
        ' 29 30  2  0\n'
        ' 24  2  1  0\n'
        ' 30 25  1  0\n'
        '  9  4  1  0\n'
        ' 16 11  1  0\n'
        ' 23 18  1  0\n'
        'M  END\n'
    ),
    cas='479-33-4',
    note=None,
    group='intermediates',
    chemical_classes=('ketones',),
    mw=384.48,
    mw_override=False,
    article_number=None,
)

THIAMINE_HYDROCHLORIDE = DemoSubstance(
    name='Thiamine hydrochloride',
    name_de='Thiaminhydrochlorid',
    short_name=None,
    formula='C12H18Cl2N4OS',
    smiles='Cc1ncc(C[n+]2csc(CCO)c2C)c(N)[nH+]1.[Cl-].[Cl-]',
    molfile=(
        'thiamine-hydrochloride\n'
        '     RDKit          2D\n'
        '\n'
        ' 20 19  0  0  0  0  0  0  0  0999 V2000\n'
        '   -5.7629   -1.8254    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.4677   -1.0688    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.1648   -1.8121    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.8697   -1.0554    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.8774    0.4446    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.5822    1.2013    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.7207    0.4580    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.8851   -1.0330    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.3539   -1.3373    0.0000 S   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.0972   -0.0344    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.5882    0.1300    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    5.4761   -1.0789    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    6.9671   -0.9145    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.0878    1.0751    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.3921    2.5439    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.1803    1.1879    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.1880    2.6879    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.4754    0.4312    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    3.6879    0.0000 Cl  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    4.6879    0.0000 Cl  0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  1  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  8  9  1  0\n'
        '  9 10  1  0\n'
        ' 10 11  1  0\n'
        ' 11 12  1  0\n'
        ' 12 13  1  0\n'
        ' 10 14  2  0\n'
        ' 14 15  1  0\n'
        '  5 16  2  0\n'
        ' 16 17  1  0\n'
        ' 16 18  1  0\n'
        ' 18  2  2  0\n'
        ' 14  7  1  0\n'
        'M  CHG  4   7   1  18   1  19  -1  20  -1\n'
        'M  END\n'
    ),
    cas='67-03-8',
    note=None,
    group='reagents',
    chemical_classes=('heterocycles',),
    mw=337.28,
    mw_override=False,
    article_number=None,
)

TOLUENE = DemoSubstance(
    name='Toluene',
    name_de='Toluol',
    short_name=None,
    formula='C7H8',
    smiles='Cc1ccccc1',
    molfile=(
        'toluene\n'
        '     RDKit          2D\n'
        '\n'
        '  7  7  0  0  0  0  0  0  0  0999 V2000\n'
        '    2.5714    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.0714    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3214    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.1786    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9286    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.1786   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.3214   -1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  2  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  7  2  1  0\n'
        'M  END\n'
    ),
    cas='108-88-3',
    note=None,
    group='reagents',
    chemical_classes=('hydrocarbons',),
    mw=92.14,
    mw_override=False,
    article_number=None,
)

TRIPHENYLMETHANOL = DemoSubstance(
    name='Triphenylmethanol',
    name_de='Triphenylmethanol',
    short_name=None,
    formula='C19H16O',
    smiles='OC(c1ccccc1)(c1ccccc1)c1ccccc1',
    molfile=(
        'triphenylmethanol\n'
        '     RDKit          2D\n'
        '\n'
        ' 20 22  0  0  0  0  0  0  0  0999 V2000\n'
        '    0.0000    2.3250    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000    0.8250    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.5000    0.8250    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2500    2.1240    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7500    2.1240    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -4.5000    0.8250    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -3.7500   -0.4740    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.2500   -0.4740    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.5000    0.8250    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2500   -0.4740    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7500   -0.4740    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    4.5000    0.8250    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.7500    2.1240    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.2500    2.1240    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.0000   -0.6750    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990   -1.4250    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990   -2.9250    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -3.6750    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -2.9250    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.2990   -1.4250    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  2  0\n'
        '  4  5  1  0\n'
        '  5  6  2  0\n'
        '  6  7  1  0\n'
        '  7  8  2  0\n'
        '  2  9  1  0\n'
        '  9 10  2  0\n'
        ' 10 11  1  0\n'
        ' 11 12  2  0\n'
        ' 12 13  1  0\n'
        ' 13 14  2  0\n'
        '  2 15  1  0\n'
        ' 15 16  2  0\n'
        ' 16 17  1  0\n'
        ' 17 18  2  0\n'
        ' 18 19  1  0\n'
        ' 19 20  2  0\n'
        '  8  3  1  0\n'
        ' 14  9  1  0\n'
        ' 20 15  1  0\n'
        'M  END\n'
    ),
    cas='76-84-6',
    note=None,
    group='final-products',
    chemical_classes=('alcohols',),
    mw=260.34,
    mw_override=False,
    article_number='CH-0029',
)

UREA = DemoSubstance(
    name='Urea',
    name_de='Harnstoff',
    short_name=None,
    formula='CH4N2O',
    smiles='NC(N)=O',
    molfile=(
        'urea\n'
        '     RDKit          2D\n'
        '\n'
        '  4  3  0  0  0  0  0  0  0  0999 V2000\n'
        '    1.2990    0.7500    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.2990    0.7500    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.0000   -1.5000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  2  4  2  0\n'
        'M  END\n'
    ),
    cas='57-13-6',
    note=None,
    group='starting-materials',
    chemical_classes=('amides',),
    mw=60.06,
    mw_override=False,
    article_number=None,
)

VANILLIN = DemoSubstance(
    name='Vanillin',
    name_de='Vanillin',
    short_name=None,
    formula='C8H8O3',
    smiles='COc1cc(C=O)ccc1O',
    molfile=(
        'vanillin\n'
        '     RDKit          2D\n'
        '\n'
        ' 11 11  0  0  0  0  0  0  0  0999 V2000\n'
        '   -1.4260   -2.9865    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.9393   -1.5770    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.9753   -0.4278    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.5019   -0.6880    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    1.4659    0.4613    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    2.9431    0.2011    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    3.4564   -1.2083    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '    0.9526    1.8707    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -0.5247    2.1309    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -1.4887    0.9817    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '   -2.9659    1.2418    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0\n'
        '  1  2  1  0\n'
        '  2  3  1  0\n'
        '  3  4  1  0\n'
        '  4  5  2  0\n'
        '  5  6  1  0\n'
        '  6  7  2  0\n'
        '  5  8  1  0\n'
        '  8  9  2  0\n'
        '  9 10  1  0\n'
        ' 10 11  1  0\n'
        ' 10  3  2  0\n'
        'M  END\n'
    ),
    cas='121-33-5',
    note=None,
    group='starting-materials',
    chemical_classes=('aldehydes',),
    mw=152.15,
    mw_override=False,
    article_number=None,
)

XYLENE = DemoSubstance(
    name='Xylene (isomer mixture)',
    name_de='Xylol (Isomerengemisch)',
    short_name=None,
    formula='C8H10',
    smiles=None,
    molfile=None,
    cas='1330-20-7',
    note=None,
    group='reagents',
    chemical_classes=('hydrocarbons',),
    mw=106.17,
    mw_override=False,
    article_number=None,
)

SUBSTANCES = (
    SUBSTANCE_1_3_DIPHENYLACETONE,
    SUBSTANCE_1_4_BROMOPHENYL_ETHANOL,
    SUBSTANCE_1_BIPHENYL_4_YL_ETHANOL,
    SUBSTANCE_1_BROMOBUTANE,
    SUBSTANCE_1_PHENYLETHANOL,
    SUBSTANCE_2_5_DIMETHYL_1_PHENYLPYRROLE,
    SUBSTANCE_2_BUTOXYNAPHTHALENE,
    SUBSTANCE_2_NAPHTHOL,
    SUBSTANCE_2_PROPANOL,
    SUBSTANCE_4_ACETYLBIPHENYL,
    SUBSTANCE_4_BROMOACETANILIDE,
    SUBSTANCE_4_BROMOACETOPHENONE,
    SUBSTANCE_4_METHOXYCINNAMIC_ACID,
    SUBSTANCE_4_METHYLBENZALDEHYDE,
    SUBSTANCE_4_METHYLBENZOIC_ACID,
    ACETANILIDE,
    ACETIC_ACID,
    ACETIC_ANHYDRIDE,
    ACETONE,
    ACETOPHENONE,
    ACETYLSALICYLIC_ACID,
    ACTIVATED_CARBON,
    ADIPIC_ACID,
    AMMONIUM_NITRATE,
    ANILINE,
    ANISALDEHYDE,
    ANTHRACENE,
    BENZALDEHYDE,
    BENZIL,
    BENZILIC_ACID,
    BENZOIC_ACID,
    BENZOIN,
    BENZOPHENONE,
    BENZYLAMINE,
    BIPHENYL_4_CARBOXYLIC_ACID,
    BIPHENYL_4_YLMETHANOL,
    BORIC_ACID,
    BORNEOL,
    BROMOBENZENE,
    CAMPHOR,
    CELITE,
    CHALCONE,
    CINNAMIC_ACID,
    COPPER_II_ACETATE,
    CYCLOHEXANONE,
    DIBENZYLIDENEACETONE,
    DIETHYL_ETHER,
    DIMETHYL_SULFOXIDE,
    DIPHENYLACETYLENE,
    DIPHENYL_ETHER,
    ETHANOANTHRACENE_DICARBOXYLIC_ANHYDRIDE,
    ETHANOL,
    ETHYL_ACETATE,
    ETHYL_ACETOACETATE,
    ETHYLBENZENE,
    ETHYL_CINNAMATE,
    ETHYL_LACTATE,
    ETHYL_TETRAHYDROPYRIMIDINONE_CARBOXYLATE,
    ETHYL_TRIPHENYLPHOSPHORANYLIDENE_ACETATE,
    HEPTANE,
    HEXANE,
    HEXANE_2_5_DIONE,
    HEXAPHENYLBENZENE,
    HYDROGEN_CHLORIDE,
    IODINE,
    IRON_III_CHLORIDE,
    ISOBORNEOL,
    ISOPENTYL_ACETATE,
    ISOPENTYL_ALCOHOL,
    LITHIUM_CHLORIDE,
    MAGNESIUM,
    MALEIC_ANHYDRIDE,
    MALONIC_ACID,
    METHANOL,
    METHYL_BENZOATE,
    METHYL_BIPHENYL_4_CARBOXYLATE,
    METHYL_SALICYLATE,
    N_BENZYLBIPHENYL_4_CARBOXAMIDE,
    NEW_COMPOUND_7,
    PALLADIUM_ACETATE,
    PETROLEUM_ETHER,
    PHENETHYL_ALCOHOL,
    PHENYLBORONIC_ACID,
    PHOSPHORIC_ACID,
    PIPERIDINE,
    POTASSIUM_CARBONATE,
    POTASSIUM_HYDROXIDE,
    PYRIDINE,
    SALICYLIC_ACID,
    SILICA,
    SODIUM_ACETATE,
    SODIUM_BOROHYDRIDE,
    SODIUM_BROMIDE,
    SODIUM_CHLORIDE,
    SODIUM_HYDROGEN_CARBONATE,
    SODIUM_HYDROGEN_SULFITE,
    SODIUM_HYDROXIDE,
    SODIUM_HYPOCHLORITE,
    SODIUM_SULFATE,
    SUCCINIC_ACID,
    SULFURIC_ACID,
    TETRABUTYLAMMONIUM_BROMIDE,
    TETRAHYDROFURAN,
    TETRAPHENYLCYCLOPENTADIENONE,
    THIAMINE_HYDROCHLORIDE,
    TOLUENE,
    TRIPHENYLMETHANOL,
    UREA,
    VANILLIN,
    XYLENE,
)

VOCABULARIES = {'chemical-classes': [{'key': 'alcohols',
                       'label': 'Alcohols',
                       'label_de': 'Alkohole',
                       'parent': None},
                      {'key': 'alkyl-halides',
                       'label': 'Alkyl halides',
                       'label_de': 'Alkylhalogenide',
                       'parent': None},
                      {'key': 'amides',
                       'label': 'Amides',
                       'label_de': 'Amide',
                       'parent': None},
                      {'key': 'amines',
                       'label': 'Amines',
                       'label_de': 'Amine',
                       'parent': None},
                      {'key': 'aryl-halides',
                       'label': 'Aryl halides',
                       'label_de': 'Arylhalogenide',
                       'parent': None},
                      {'key': 'carbonyl-compounds',
                       'label': 'Carbonyl compounds',
                       'label_de': 'Carbonylverbindungen',
                       'parent': None},
                      {'key': 'acid-derivatives',
                       'label': 'Carboxylic acid derivatives',
                       'label_de': 'Carbonsäurederivate',
                       'parent': 'carbonyl-compounds'},
                      {'key': 'anhydrides',
                       'label': 'Anhydrides',
                       'label_de': 'Anhydride',
                       'parent': 'acid-derivatives'},
                      {'key': 'esters',
                       'label': 'Esters',
                       'label_de': 'Ester',
                       'parent': 'acid-derivatives'},
                      {'key': 'aldehydes',
                       'label': 'Aldehydes',
                       'label_de': 'Aldehyde',
                       'parent': 'carbonyl-compounds'},
                      {'key': 'carboxylic-acids',
                       'label': 'Carboxylic acids',
                       'label_de': 'Carbonsäuren',
                       'parent': 'carbonyl-compounds'},
                      {'key': 'ketones',
                       'label': 'Ketones',
                       'label_de': 'Ketone',
                       'parent': 'carbonyl-compounds'},
                      {'key': 'aryl-ketones',
                       'label': 'Aryl ketones',
                       'label_de': 'Arylketone',
                       'parent': 'ketones'},
                      {'key': 'elements',
                       'label': 'Elements',
                       'label_de': 'Elemente',
                       'parent': None},
                      {'key': 'ethers',
                       'label': 'Ethers',
                       'label_de': 'Ether',
                       'parent': None},
                      {'key': 'heterocycles',
                       'label': 'Heterocycles',
                       'label_de': 'Heterocyclen',
                       'parent': None},
                      {'key': 'hydrocarbons',
                       'label': 'Hydrocarbons',
                       'label_de': 'Kohlenwasserstoffe',
                       'parent': None},
                      {'key': 'inorganic-acids',
                       'label': 'Inorganic acids',
                       'label_de': 'Anorganische Säuren',
                       'parent': None},
                      {'key': 'inorganic-bases',
                       'label': 'Inorganic bases',
                       'label_de': 'Anorganische Basen',
                       'parent': None},
                      {'key': 'inorganic-oxides',
                       'label': 'Inorganic oxides',
                       'label_de': 'Anorganische Oxide',
                       'parent': None},
                      {'key': 'inorganic-salts',
                       'label': 'Inorganic salts',
                       'label_de': 'Anorganische Salze',
                       'parent': None},
                      {'key': 'organoboron-compounds',
                       'label': 'Organoboron compounds',
                       'label_de': 'Organoborverbindungen',
                       'parent': None},
                      {'key': 'organophosphorus-compounds',
                       'label': 'Organophosphorus compounds',
                       'label_de': 'Organophosphorverbindungen',
                       'parent': None},
                      {'key': 'phenols',
                       'label': 'Phenols',
                       'label_de': 'Phenole',
                       'parent': None},
                      {'key': 'quaternary-ammonium-salts',
                       'label': 'Quaternary ammonium salts',
                       'label_de': 'Quartäre Ammoniumsalze',
                       'parent': None},
                      {'key': 'sulfoxides',
                       'label': 'Sulfoxides',
                       'label_de': 'Sulfoxide',
                       'parent': None}],
 'inventory-groups': [{'key': 'purchased',
                       'label': 'Purchased',
                       'label_de': 'Zugekauft',
                       'parent': None},
                      {'key': 'reagents',
                       'label': 'Reagents',
                       'label_de': 'Reagenzien',
                       'parent': 'purchased'},
                      {'key': 'starting-materials',
                       'label': 'Starting materials',
                       'label_de': 'Ausgangsstoffe',
                       'parent': 'purchased'},
                      {'key': 'synthesised',
                       'label': 'Synthesised',
                       'label_de': 'Selbst hergestellt',
                       'parent': None},
                      {'key': 'final-products',
                       'label': 'Final products',
                       'label_de': 'Endprodukte',
                       'parent': 'synthesised'},
                      {'key': 'intermediates',
                       'label': 'Intermediates',
                       'label_de': 'Zwischenprodukte',
                       'parent': 'synthesised'}],
 'projects': [{'key': 'research',
               'label': 'Research',
               'label_de': 'Forschung',
               'parent': None},
              {'key': 'biaryls',
               'label': 'Biaryls',
               'label_de': 'Biaryle',
               'parent': 'research'},
              {'key': 'cinnamates',
               'label': 'Cinnamates',
               'label_de': 'Zimtsäurederivate',
               'parent': 'research'},
              {'key': 'teaching',
               'label': 'Teaching',
               'label_de': 'Lehre',
               'parent': None},
              {'key': 'advanced-practical',
               'label': 'Advanced practical',
               'label_de': 'Fortgeschrittenenpraktikum',
               'parent': 'teaching'},
              {'key': 'first-year-practical',
               'label': 'First-year practical',
               'label_de': 'Grundpraktikum',
               'parent': 'teaching'}],
 'reaction-types': [{'key': 'acylation',
                     'label': 'Acylation',
                     'label_de': 'Acylierung'},
                    {'key': 'aldol-condensation',
                     'label': 'Aldol condensation',
                     'label_de': 'Aldolkondensation'},
                    {'key': 'alkylation',
                     'label': 'Alkylation',
                     'label_de': 'Alkylierung'},
                    {'key': 'amide-coupling',
                     'label': 'Amide coupling',
                     'label_de': 'Amidkupplung'},
                    {'key': 'benzoin-condensation',
                     'label': 'Benzoin condensation',
                     'label_de': 'Benzoin-Kondensation'},
                    {'key': 'cross-coupling',
                     'label': 'Cross-coupling',
                     'label_de': 'Kreuzkupplung'},
                    {'key': 'cycloaddition',
                     'label': 'Cycloaddition',
                     'label_de': 'Cycloaddition'},
                    {'key': 'cyclocondensation',
                     'label': 'Cyclocondensation',
                     'label_de': 'Cyclokondensation'},
                    {'key': 'deprotection',
                     'label': 'Deprotection',
                     'label_de': 'Entschützung'},
                    {'key': 'electrophilic-aromatic-substitution',
                     'label': 'Electrophilic aromatic substitution',
                     'label_de': 'Elektrophile aromatische Substitution'},
                    {'key': 'esterification',
                     'label': 'Esterification',
                     'label_de': 'Veresterung'},
                    {'key': 'grignard-reaction',
                     'label': 'Grignard reaction',
                     'label_de': 'Grignard-Reaktion'},
                    {'key': 'hydrolysis',
                     'label': 'Hydrolysis',
                     'label_de': 'Hydrolyse'},
                    {'key': 'knoevenagel-condensation',
                     'label': 'Knoevenagel condensation',
                     'label_de': 'Knoevenagel-Kondensation'},
                    {'key': 'nucleophilic-substitution',
                     'label': 'Nucleophilic substitution',
                     'label_de': 'Nucleophile Substitution'},
                    {'key': 'olefination',
                     'label': 'Olefination',
                     'label_de': 'Olefinierung'},
                    {'key': 'oxidation',
                     'label': 'Oxidation',
                     'label_de': 'Oxidation'},
                    {'key': 'protection',
                     'label': 'Protection',
                     'label_de': 'Schützung'},
                    {'key': 'rearrangement',
                     'label': 'Rearrangement',
                     'label_de': 'Umlagerung'},
                    {'key': 'reduction',
                     'label': 'Reduction',
                     'label_de': 'Reduktion'},
                    {'key': 'reductive-amination',
                     'label': 'Reductive amination',
                     'label_de': 'Reduktive Aminierung'}]}

ACCOUNTS = [{'username': 'aschmidt', 'name': 'Anna Schmidt'},
 {'username': 'jkoch', 'name': 'Jonas Koch'},
 {'username': 'klehmann', 'name': 'Katrin Lehmann'},
 {'username': 'mwolf', 'name': 'Miriam Wolf'},
 {'username': 'tbauer', 'name': 'Tobias Bauer'}]

NOTEBOOKS = [{'code': 'AE-1', 'user': 'klehmann'},
 {'code': 'AE-2', 'user': 'aschmidt'},
 {'code': 'CE-1', 'user': 'jkoch'},
 {'code': 'CE-3', 'user': 'mwolf'}]
