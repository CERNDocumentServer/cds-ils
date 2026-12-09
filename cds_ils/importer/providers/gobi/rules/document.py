# -*- coding: utf-8 -*-
#
# Copyright (C) 2020 CERN.
#
# CDS-ILS is free software; you can redistribute it and/or modify it under
# the terms of the MIT License; see LICENSE file for more details.

"""CDS-ILS GOBI Importer rules.

The rules match the tags whatever the indicators are: the GOBI mapping is
defined per tag and subfield. The subfields which are not imported are listed
in `cds_ils.importer.providers.gobi.ignore_fields`.
"""

import re
import string

import pycountry
from dojson.errors import IgnoreKey
from dojson.utils import force_list

from cds_ils.importer.errors import UnexpectedValue
from cds_ils.importer.providers.cds.helpers.decorators import (
    filter_list_values,
    out_strip,
)
from cds_ils.importer.providers.cds.helpers.parsers import clean_val
from cds_ils.importer.providers.cds.rules.values_mapping import (
    EDITIONS,
    IDENTIFIERS_MEDIUM_TYPES,
    mapping,
)
from cds_ils.importer.providers.gobi.gobi import model

# As requested in the GOBI mapping: the document ID (035) and the keywords
# (650, 651) are registered under EBL.
ALTERNATIVE_IDENTIFIER_SCHEME = "EBL"
PROVIDER_IDENTIFIER_SCHEME = "GOBI"
KEYWORDS_SOURCE = "EBL"

PUNCTUATION = string.punctuation + string.whitespace
BRACKETS = "[]()<>" + string.whitespace

# qualifiers found in GOBI records, on top of the ones known for CDS
ISBN_MATERIALS = {
    **IDENTIFIERS_MEDIUM_TYPES,
    "DIGITAL": IDENTIFIERS_MEDIUM_TYPES["DIGITAL"]
    + ["ADOBE ELECTRONIC BOOK", "EPUB EBOOK", "MOBIPOCKET", "OBOOK"],
    "PAPERBACK": IDENTIFIERS_MEDIUM_TYPES["PAPERBACK"] + ["PBK"],
}

# the ILS roles, by the word found in the relator term (700 $e)
AUTHOR_ROLES = (
    ("editor", "EDITOR"),
    ("illustrator", "ILLUSTRATOR"),
    ("supervisor", "SUPERVISOR"),
    ("author", "AUTHOR"),
)

RE_ISBN = re.compile(r"^(?P<isbn>[\dXx-]+)\s*(?P<qualifier>.*)$")
RE_YEAR = re.compile(r"\d{4}")
RE_PAGES = re.compile(r"(\d+)\s*(?:pages?|pp?\b)", flags=re.IGNORECASE)
RE_EDITION_WORD = re.compile(r"\b(?:edition|ed\b\.?)", flags=re.IGNORECASE)
RE_VOLUME_PREFIX = re.compile(
    r"^(?:volumes?|vols?|v|numbers?|nos?|bd|band|tome?|parts?|pt)\b[\s.:]*",
    flags=re.IGNORECASE,
)
# e.g. `29. Bd.`
RE_VOLUME_SUFFIX = re.compile(r"[\s.]*\b(?:bd|band|vol|v)\.?$", flags=re.IGNORECASE)


def _values(subfield, value):
    """Get the stripped, non empty values of a repeatable subfield."""
    values = clean_val(subfield, value, str, multiple_values=True)
    return [val for val in values if val]


def _rstrip(val, chars):
    """Remove the given punctuation, and whitespaces, at the end of the value."""
    return val.rstrip(chars + string.whitespace) if val else val


def _squash(val):
    """Remove the excess whitespaces."""
    return " ".join(val.split())


def _append_unique(elements, element):
    """Add the element to the list, unless it is already there."""
    if element not in elements:
        elements.append(element)
    return elements


# REQUIRED FIELDS


@model.over("alternative_identifiers", "^001")
@filter_list_values
def recid(self, key, value):
    """Record identifier.

    Not in the GOBI mapping, but kept: the importer relies on the GOBI
    identifiers to tell two different GOBI records apart when looking for
    duplicates (see `DocumentImporter._validate_provider_identifiers`).
    """
    self["provider_recid"] = value
    _alternative_identifiers = self.get("alternative_identifiers", [])
    return _append_unique(
        _alternative_identifiers, {"scheme": PROVIDER_IDENTIFIER_SCHEME, "value": value}
    )


@model.over("agency_code", "^003")
def agency_code(self, key, value):
    """Control number identifier.

    Not part of the document: it validates the provider of the record.
    """
    return value


def _get_roles(value):
    """Translate the relator terms to the roles known by the ILS.

    When no term is given the contributor is an author; the terms unknown to
    the ILS (translator, compiler...) do not translate to any role.
    """
    terms = _values("e", value)
    if not terms:
        return ["AUTHOR"]

    roles = []
    for term in terms:
        term = term.strip(PUNCTUATION).lower()
        for word, role in AUTHOR_ROLES:
            if word in term:
                _append_unique(roles, role)
                break
    return roles


@model.over("authors", "(^100)|(^700)")
@filter_list_values
def authors(self, key, value):
    """Translates authors."""
    _authors = self.get("authors", [])
    author = {
        "full_name": _rstrip(clean_val("a", value, str, req=True), ","),
        "type": "PERSON",
    }
    # omitted when empty, as `filter_list_values` does, to compare reliably
    roles = _get_roles(value)
    if roles:
        author["roles"] = roles
    return _append_unique(_authors, author)


@model.over("authors", "(^710)|(^711)")
@filter_list_values
def corporate_authors(self, key, value):
    """Translates corporate and meeting authors."""
    _authors = self.get("authors", [])
    author = {
        "full_name": _rstrip(clean_val("a", value, str, req=True), ","),
        "type": "ORGANISATION",
    }
    return _append_unique(_authors, author)


def _add_alternative_title(record, title, title_type):
    """Add an alternative title to the record, the list items being unique."""
    if not title:
        return
    _alternative_titles = record.get("alternative_titles", [])
    _append_unique(_alternative_titles, {"value": title, "type": title_type})
    record["alternative_titles"] = _alternative_titles


@model.over("title", "^245")
@out_strip
def title(self, key, value):
    """Translates title, subtitle and volume info."""
    if "title" in self:
        raise UnexpectedValue(message="Title appears more than once")

    for subtitle in _values("b", value):
        _add_alternative_title(self, _squash(_rstrip(subtitle, "/.")), "SUBTITLE")
    for volume_info in _values("n", value):
        _add_alternative_title(self, _squash(_rstrip(volume_info, ",/.")), "OTHER")

    return _squash(_rstrip(clean_val("a", value, str, req=True), "/:="))


@model.over("imprint", "^264")
def imprint(self, key, value):
    """Translate imprint field.

    The publication statement (second indicator 1) has priority over the
    other ones (e.g. the copyright date) which only fill what is missing.
    """
    is_publication = key[4:5] == "1"
    current = self.get("imprint", {})

    places = [_rstrip(place, ":;,") for place in _values("a", value)]
    publishers = [_rstrip(publisher, ":;,") for publisher in _values("b", value)]
    dates = [
        _rstrip(date.replace("[", "").replace("]", "").replace("©", ""), ".").strip()
        for date in _values("c", value)
    ]
    date = dates[0] if dates else None
    new = {
        "place": " ; ".join(place for place in places if place),
        "publisher": " ; ".join(publisher for publisher in publishers if publisher),
        "date": date,
    }
    new = {field: val for field, val in new.items() if val}

    year = RE_YEAR.search(date or "")
    if year and (is_publication or "publication_year" not in self):
        self["publication_year"] = year.group()

    _imprint = {**current, **new} if is_publication else {**new, **current}
    if not _imprint:
        raise IgnoreKey("imprint")
    return _imprint


# EITEM fields


@model.over("_eitem", "^85640")
@out_strip
def eitem(self, key, value):
    """Translate included eitems."""
    _eitem = self.get("_eitem", {})
    urls = []
    for v in force_list(value):
        urls.append(
            {
                "description": "e-book",
                "value": clean_val("u", v, str),
            }
        )
    _eitem.update({"urls": urls, "source": "GOBI"})
    return _eitem


# OPTIONAL FIELDS


def _get_isbn_material(qualifiers):
    """Translate the first known qualifier to an identifier material.

    The qualifiers are not normalised, e.g. `(v. 1 ;`, `hardback ;`,
    `(electronic bk. : EPUB)`.
    """
    for qualifier in qualifiers:
        for part in [qualifier] + qualifier.split(":"):
            material = mapping(ISBN_MATERIALS, part.strip(PUNCTUATION))
            if material:
                return material


@model.over("identifiers", "^020")
@filter_list_values
def identifiers(self, key, value):
    """Translate ISBNs: only the valid ones ($a), qualified by $q.

    GOBI records sometimes put the qualifier inline in $a
    (e.g. "9781483392646 (electronic bk.)") instead of a separate $q.
    """
    _identifiers = self.get("identifiers", [])
    for v in force_list(value):
        qualifiers = _values("q", v)
        for sub_a in _values("a", v):
            match = RE_ISBN.match(sub_a)
            if not match:
                raise UnexpectedValue(subfield="a")
            inline_qualifier = match.group("qualifier")
            isbn = {"scheme": "ISBN", "value": match.group("isbn")}
            # absent values are omitted, as `filter_list_values` does, so that
            # the comparison with the identifiers already read is reliable
            material = _get_isbn_material(
                qualifiers + ([inline_qualifier] if inline_qualifier else [])
            )
            if material:
                isbn["material"] = material
            _append_unique(_identifiers, isbn)
    return _identifiers


@model.over("alternative_identifiers", "^035")
@filter_list_values
def alternative_identifiers(self, key, value):
    """Translate the document ID."""
    _alternative_identifiers = self.get("alternative_identifiers", [])
    for sub_a in _values("a", value):
        _append_unique(
            _alternative_identifiers,
            {"scheme": ALTERNATIVE_IDENTIFIER_SCHEME, "value": sub_a},
        )
    return _alternative_identifiers


@model.over("languages", "^041")
def languages(self, key, value):
    """Translates languages fields.

    MARC language codes also cover groups of languages (e.g. `ber`, Berber
    languages) which are not ISO 639-3 languages: those are left out.
    """
    # the default language is only set when there is no 041, see GOBIDocument
    _languages = self.get("languages", [])
    codes = [code for subfield in "abhg" for code in _values(subfield, value)]
    for code in codes:
        try:
            language = pycountry.languages.lookup(code.lower()).alpha_3.upper()
        except LookupError:
            continue
        _append_unique(_languages, language)
    # an empty list is rejected by GOBIDocument once all the 041 are read
    return _languages


def _add_subjects(record, value, scheme):
    """Add the classification numbers to the subjects of the record."""
    _subjects = record.get("subjects", [])
    for sub_a in _values("a", value):
        _append_unique(_subjects, {"scheme": scheme, "value": sub_a})
    return _subjects


@model.over("subjects", "^050")
@filter_list_values
def subjects_loc(self, key, value):
    """Translates Library of Congress classification."""
    return _add_subjects(self, value, "LOC")


@model.over("subjects", "^080")
@filter_list_values
def subjects_udc(self, key, value):
    """Translates Universal Decimal Classification."""
    return _add_subjects(self, value, "UDC")


@model.over("subjects", "^082")
@filter_list_values
def subjects_dewey(self, key, value):
    """Translates Dewey Decimal Classification."""
    return _add_subjects(self, value, "DEWEY")


@model.over("alternative_titles", "^240")
@filter_list_values
def translated_title(self, key, value):
    """Translates the translated title."""
    for sub_a in _values("a", value):
        _add_alternative_title(self, _squash(_rstrip(sub_a, ".")), "TRANSLATED_TITLE")
    return self.get("alternative_titles", [])


@model.over("alternative_titles", "^246")
@filter_list_values
def alternative_titles(self, key, value):
    """Translates the alternative titles."""
    for sub_a in _values("a", value):
        _add_alternative_title(self, _squash(sub_a), "ALTERNATIVE_TITLE")
    return self.get("alternative_titles", [])


@model.over("edition", "^250")
@out_strip
def edition(self, key, value):
    """Translate edition field: `Third edition.` becomes `3rd`."""
    sub_a = clean_val("a", value, str)
    if not sub_a:
        return None
    _edition = RE_EDITION_WORD.sub("", sub_a).strip(PUNCTUATION)
    return mapping(EDITIONS, _edition, default_val=_edition)


@model.over("number_of_pages", "^300")
@out_strip
def number_of_pages(self, key, value):
    """Translate number of pages.

    Only the arabic page count is kept, e.g. `251` from
    `1 online resource (xviii, 251 pages) : illustrations`.
    """
    for sub_a in _values("a", value):
        pages = RE_PAGES.search(sub_a)
        if pages:
            return pages.group(1)


def _clean_volume(volume):
    """Keep the numbering of the volume, e.g. `76` from `volume 76.`."""
    # the parallel numbering is not kept: `32/4 = Handbuch der Orientalistik`
    volume = _squash(volume).split(" = ")[0].strip(BRACKETS)
    volume = RE_VOLUME_PREFIX.sub("", volume)
    volume = RE_VOLUME_SUFFIX.sub("", volume)
    return _rstrip(volume, "=.;,").strip(BRACKETS)


@model.over("_series_statements", "(^490)|(^830)")
@filter_list_values
def series_statements(self, key, value):
    """Collect the series statements.

    A series is usually given twice: as it appears on the book (490) and
    under its authorised title (830). GOBIDocument resolves the series of
    the record (`_serial`) out of these statements.
    """
    _statements = self.get("_series_statements", [])

    titles = _values("a", value)
    # the next $a, if any, are parallel titles or subseries
    title = _squash(_rstrip(titles[0], ";,=.:")) if titles else None
    if not title:
        return _statements

    volumes = [_clean_volume(volume) for volume in _values("v", value)]
    _statements.append(
        {
            "tag": key[:3],
            # 490 1_: the series is also given under its authorised title
            "traced": key[:4] == "4901",
            "title": title,
            "volume": next((volume for volume in volumes if volume), None),
        }
    )
    return _statements


@model.over("table_of_content", "^505")
@out_strip
def table_of_content(self, key, value):
    """Translate table of content: the titles ($t) of the contents note.

    The titles are either one per subfield or all in the same one,
    separated by ` -- `.
    """
    _table_of_content = self.get("table_of_content", [])
    for sub_t in _values("t", value):
        for chapter in sub_t.split(" -- "):
            chapter = chapter.strip("-/=" + string.whitespace)
            if chapter:
                _table_of_content.append(chapter)
    return _table_of_content


@model.over("abstract", "^520")
@out_strip
def abstract(self, key, value):
    """Translate abstract."""
    return " ".join(_values("a", value))


@model.over("keywords", "(^650)|(^651)")
@filter_list_values
def keywords(self, key, value):
    """Translate keywords, each of them only once.

    The `Physics` only keywords are removed in GOBIDocument.
    """
    _keywords = self.get("keywords", [])
    known = {keyword["value"].lower() for keyword in _keywords}
    for sub_a in _values("a", value):
        keyword = _squash(_rstrip(sub_a, "."))
        if keyword and keyword.lower() not in known:
            known.add(keyword.lower())
            _keywords.append({"source": KEYWORDS_SOURCE, "value": keyword})
    return _keywords
