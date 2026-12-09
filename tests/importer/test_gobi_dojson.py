import os

import pytest
from cds_dojson.marc21.utils import create_record
from cds_dojson.matcher import matcher

from cds_ils.importer.errors import UnexpectedValue
from cds_ils.importer.providers.gobi.gobi import model

marcxml = (
    """<collection xmlns="http://www.loc.gov/MARC21/slim">"""
    """<record>{0}</record></collection>"""
)


def datafield(tag, subfields, ind1=" ", ind2=" "):
    """Build a MARCXML datafield out of (code, value) subfields."""
    subfields = "".join(
        f'<subfield code="{code}">{value}</subfield>' for code, value in subfields
    )
    return f'<datafield tag="{tag}" ind1="{ind1}" ind2="{ind2}">{subfields}</datafield>'


def transform(marcxml_body):
    """Translate the record, checking no field is silently dropped."""
    blob = create_record(marcxml.format(marcxml_body))
    record = model.do(blob, ignore_missing=True)
    assert model.missing(blob) == set()
    return record


def test_gobi_transformation():
    """Test GOBI record import translation."""
    dirname = os.path.join(os.path.dirname(__file__), "data")
    with open(os.path.join(dirname, "gobi_record.xml"), "r") as fp:
        example = fp.read()

    assert transform(example) == {
        "agency_code": "NhCcYBP",
        "document_type": "BOOK",
        "title": "The quantum handbook",
        "alternative_titles": [
            {"value": "Handbuch der Quantenmechanik", "type": "TRANSLATED_TITLE"},
            {"value": "theory and practice", "type": "SUBTITLE"},
            {"value": "Volume 2", "type": "OTHER"},
            {
                "value": "Theory and practice of the quantum",
                "type": "ALTERNATIVE_TITLE",
            },
        ],
        "authors": [
            {"full_name": "Tester, Alice", "roles": ["AUTHOR"], "type": "PERSON"},
            {"full_name": "Example, Bob", "roles": ["EDITOR"], "type": "PERSON"},
            # no ILS role for a translator
            {"full_name": "Sample, Carol", "type": "PERSON"},
            {"full_name": "Nobody, D. E.", "roles": ["AUTHOR"], "type": "PERSON"},
            {"full_name": "EBSCOhost", "type": "ORGANISATION"},
            {"full_name": "Testing Winter School", "type": "ORGANISATION"},
        ],
        "identifiers": [
            {"scheme": "ISBN", "value": "9789004000001", "material": "DIGITAL"},
            {"scheme": "ISBN", "value": "900400000X", "material": "DIGITAL"},
            {"scheme": "ISBN", "value": "9789004000018", "material": "DIGITAL"},
            {"scheme": "ISBN", "value": "9789004000025"},
            {"scheme": "ISBN", "value": "9789004000049", "material": "HARDBACK"},
        ],
        "provider_recid": "ybp00000001",
        "alternative_identifiers": [
            {"scheme": "GOBI", "value": "ybp00000001"},
            {"scheme": "EBL", "value": "EBSCO0000001"},
        ],
        # `ber` (Berber languages) is not a single language
        "languages": ["ENG", "FRA", "DEU"],
        "subjects": [
            {"scheme": "LOC", "value": "QC174.17.S3"},
            {"scheme": "UDC", "value": "530.145"},
            {"scheme": "DEWEY", "value": "530.12"},
        ],
        "edition": "3rd",
        # the publication date has priority over the copyright date
        "publication_year": "2024",
        "imprint": {"date": "2024", "place": "Leiden ; Boston", "publisher": "Brill"},
        "number_of_pages": "251",
        "table_of_content": [
            "Foundations",
            "Operators",
            "Index.",
            "Appendix A",
            "Appendix B",
        ],
        "abstract": "A handbook of the quantum theory.",
        "keywords": [
            {"source": "EBL", "value": "Quantum theory"},
            {"source": "EBL", "value": "Physics"},
            {"source": "EBL", "value": "Geneva (Switzerland)"},
        ],
        "_serial": [
            {"title": "Handbook of testing studies", "volume": "76"},
            {"title": "Testing e-books online, collection 2024"},
        ],
        "_eitem": {
            "urls": [
                {
                    "description": "e-book",
                    "value": "https://example.org/ebook/ybp00000001",
                }
            ],
            "source": "GOBI",
        },
    }


def test_gobi_model_matches_agency_codes():
    """Test the GOBI model is used for the agencies cataloguing for GOBI."""
    for agency_code in ["YBPUID", "NhCcYBP", "DLC"]:
        blob = create_record(
            marcxml.format(f'<controlfield tag="003">{agency_code}</controlfield>')
        )
        assert matcher(blob, "cds_ils.importer.models") is model
        assert model.do(blob)["agency_code"] == agency_code


def test_gobi_unmapped_subfields_are_reported():
    """Test only the subfields ignored on purpose are left out silently."""
    blob = create_record(
        marcxml.format(
            datafield("245", [("a", "Title /"), ("c", "ignored"), ("f", "1990-")])
            + datafield("655", [("a", "Electronic books.")], ind2="4")
        )
    )
    model.do(blob, ignore_missing=True)
    assert model.missing(blob) == {"245__f", "655_4a"}


def test_gobi_keywords():
    """Test keywords are unique and `Physics` alone is not a keyword."""
    record = transform(
        datafield("650", [("a", "Physics.")], ind2="0")
        + datafield("650", [("a", "Physics"), ("x", "History.")], ind2="0")
    )
    assert "keywords" not in record

    record = transform(
        datafield("650", [("a", "Physics.")], ind2="0")
        + datafield("650", [("a", "physics")], ind2="2")
        + datafield("651", [("a", "Geneva (Switzerland)")], ind2="0")
    )
    assert record["keywords"] == [
        {"source": "EBL", "value": "Physics"},
        {"source": "EBL", "value": "Geneva (Switzerland)"},
    ]


def test_gobi_imprint():
    """Test the imprint, with or without a publication statement."""
    record = transform(datafield("264", [("c", "©2022")], ind2="4"))
    assert record["publication_year"] == "2022"
    assert record["imprint"] == {"date": "2022"}

    record = transform(
        datafield(
            "264",
            [
                ("a", "[Washington, DC] :"),
                ("b", "American Geophysical Union ;"),
                ("a", "Hoboken, NJ :"),
                ("b", "John Wiley &amp; Sons, Inc.,"),
                ("c", "[2022]-[2023]"),
            ],
            ind2="1",
        )
        + datafield("264", [("c", "©2021")], ind2="4")
    )
    assert record["publication_year"] == "2022"
    assert record["imprint"] == {
        "place": "[Washington, DC] ; Hoboken, NJ",
        "publisher": "American Geophysical Union ; John Wiley & Sons, Inc.",
        "date": "2022-2023",
    }

    # 260 is not imported
    record = transform(datafield("260", [("a", "Leiden :"), ("c", "2022.")]))
    assert "imprint" not in record
    assert "publication_year" not in record


def test_gobi_languages():
    """Test the default language applies only without a language field."""
    assert transform("")["languages"] == ["ENG"]

    record = transform(datafield("041", [("a", "ara"), ("g", "chi")], ind1="0"))
    assert record["languages"] == ["ARA", "ZHO"]


def test_gobi_edition_and_pages():
    """Test edition statements and extents."""
    editions = {
        "1st ed.": "1st",
        "Second edition.": "2nd",
        "New edition.": "New",
        "English version": "English version",
    }
    for statement, edition in editions.items():
        record = transform(datafield("250", [("a", statement)]))
        assert record["edition"] == edition

    extents = {
        "1 online resource (792 p.) :": "792",
        "1 online resource (l, 462 pages, 192 pages of plates) :": "462",
    }
    for extent, pages in extents.items():
        record = transform(datafield("300", [("a", extent)]))
        assert record["number_of_pages"] == pages

    # neither the roman numerals nor the physical description are kept
    for extent in ["1 online resource.", "1 online resource (xii pages, 5 volumes)"]:
        assert "number_of_pages" not in transform(datafield("300", [("a", extent)]))


def test_gobi_series():
    """Test a series is imported once, under its authorised title."""
    # same series: as on the book (traced) and under its authorised title
    record = transform(
        datafield("490", [("a", "ASA monographs ;"), ("v", "[56]")], ind1="1")
        + datafield("830", [("a", "A.S.A. monographs.")], ind2="0")
    )
    assert record["_serial"] == [{"title": "A.S.A. monographs", "volume": "56"}]

    record = transform(
        datafield("490", [("a", "Series A ;"), ("v", "volume 5.")], ind1="1")
        + datafield("490", [("a", "Series B, "), ("x", "0000-0019")], ind1="1")
        + datafield("830", [("a", "Series A ;"), ("v", "Bd. 5.")], ind2="0")
        + datafield("830", [("a", "Series B (Geneva) ;"), ("v", "no. 7.")], ind2="0")
    )
    assert record["_serial"] == [
        {"title": "Series A", "volume": "5"},
        {"title": "Series B (Geneva)", "volume": "7"},
    ]

    # not traced, or traced without the authorised title
    for ind1 in ["0", "1"]:
        record = transform(
            datafield(
                "490",
                [("a", "Geophysical Monograph Series ;"), ("v", "v.188 =")],
                ind1=ind1,
            )
        )
        assert record["_serial"] == [
            {"title": "Geophysical Monograph Series", "volume": "188"}
        ]

    # the statements can not be paired: all the series are kept, once
    record = transform(
        datafield("490", [("a", "Series A ;"), ("v", "5")], ind1="0")
        + datafield("830", [("a", "series a")], ind2="0")
        + datafield("830", [("a", "Series C")], ind2="0")
    )
    assert record["_serial"] == [
        {"title": "series a", "volume": "5"},
        {"title": "Series C"},
    ]


def test_gobi_series_pairing():
    """Test a traced volume only goes to the same authorised series."""
    record = transform(
        datafield("490", [("a", "Series A ;"), ("v", "5")], ind1="1")
        + datafield("490", [("a", "Series C")], ind1="0")
        + datafield("830", [("a", "Series C")], ind2="0")
    )
    assert record["_serial"] == [
        {"title": "Series C"},
        {"title": "Series A", "volume": "5"},
    ]

    record = transform(
        datafield("490", [("a", "Series A ;"), ("v", "5")], ind1="1")
        + datafield("490", [("a", "Series B ;"), ("v", "7")], ind1="1")
        + datafield("830", [("a", "Series B")], ind2="0")
        + datafield("830", [("a", "Series A")], ind2="0")
    )
    assert record["_serial"] == [
        {"title": "Series B", "volume": "7"},
        {"title": "Series A", "volume": "5"},
    ]


def test_gobi_languages_repeated_field():
    """Test an unrecognised 041 does not hide the following ones."""
    record = transform(
        datafield("041", [("a", "ber")], ind1="0")
        + datafield("041", [("a", "eng")], ind1="0")
    )
    assert record["languages"] == ["ENG"]

    with pytest.raises(UnexpectedValue):
        transform(datafield("041", [("a", "ber")], ind1="0"))


def test_gobi_series_suffix_pairing():
    """Test the series suffix and the punctuation do not prevent pairing."""
    record = transform(
        datafield("490", [("a", "ASA monographs series ;"), ("v", "56")], ind1="1")
        + datafield("830", [("a", "A.S.A. monographs")], ind2="0")
    )
    assert record["_serial"] == [{"title": "A.S.A. monographs", "volume": "56"}]


def test_gobi_isbn_deduplication():
    """Test repeated ISBNs are kept once, whatever their material."""
    record = transform(
        datafield("020", [("a", "9781483392646")])
        + datafield("020", [("a", "9781483392646")])
        + datafield("020", [("a", "9781483392646"), ("q", "hardback")])
    )
    isbns = [(i["value"], i.get("material")) for i in record["identifiers"]]
    assert len(isbns) == len(set(isbns))
    assert isbns.count(("9781483392646", None)) == 1
    assert len(isbns) == 2
