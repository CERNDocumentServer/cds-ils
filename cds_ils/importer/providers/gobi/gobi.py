# -*- coding: utf-8 -*-
#
# Copyright (C) 2026 CERN.
#
# CDS-ILS is free software; you can redistribute it and/or modify it under
# the terms of the MIT License; see LICENSE file for more details.
"""CDS-ILS GOBI model."""

import re
from copy import deepcopy

from cds_ils.importer.base_model import Base
from cds_ils.importer.base_model import model as model_base
from cds_ils.importer.errors import UnexpectedValue
from cds_ils.importer.providers.gobi.ignore_fields import is_ignored

RE_SERIES_SUFFIX = re.compile(r"\s+ser(?:ies)?$")
RE_QUALIFIER = re.compile(r"\([^)]*\)")
RE_NON_ALNUM = re.compile(r"[\W_]+")


def _normalize_series_title(title):
    """Get the title of the series as compared by the series importer."""
    return RE_SERIES_SUFFIX.sub("", " ".join(title.lower().split()))


def _same_series_key(title):
    """Get a key identifying the series whatever the spelling.

    The punctuation and the qualifiers are left out, so that
    "ASA monographs" and "A.S.A. monographs", or "Series B" and
    "Series B (Geneva)", are the same series.
    """
    title = RE_QUALIFIER.sub(" ", title.lower())
    # the suffix is removed while the words are still separated
    title = " ".join(title.split()).rstrip(" .,;:/=")
    return RE_NON_ALNUM.sub("", RE_SERIES_SUFFIX.sub("", title))


def resolve_series(statements):
    """Get the series of a record out of its series statements.

    A traced statement (490 1_) transcribes the series as it appears on the
    book, and the same series is given again under its authorised title
    (830), often spelled differently: "ASA monographs ; [56]" and
    "A.S.A. monographs ; 56". Importing both would attach the book to two
    series, hence the authorised title replaces the transcribed one when
    they describe the same series. A traced statement without such
    correspondence is kept as it is. The untraced statements (490 0_) are
    series too.
    """
    authorised = [stmt for stmt in statements if stmt["tag"] == "830"]
    transcribed = []
    unpaired = list(authorised)
    for statement in (stmt for stmt in statements if stmt["tag"] == "490"):
        entry = None
        if statement.get("traced"):
            key = _same_series_key(statement["title"])
            entry = next(
                (a for a in unpaired if _same_series_key(a["title"]) == key), None
            )
        if entry is None:
            transcribed.append(statement)
            continue
        unpaired.remove(entry)
        # the volume is not always repeated with the authorised title
        entry["volume"] = entry.get("volume") or statement.get("volume")

    series = {}
    for statement in authorised + transcribed:
        entry = series.setdefault(
            _normalize_series_title(statement["title"]), {"title": statement["title"]}
        )
        if statement.get("volume") and "volume" not in entry:
            entry["volume"] = statement["volume"]
    return list(series.values())


class GOBIDocument(Base):
    """GOBI model for XML mapping."""

    # GOBI records carry the code of the agency which catalogued them:
    # YBP itself (YBPUID, NhCcYBP) or the Library of Congress (DLC).
    # Keep in sync with CDS_ILS_IMPORTER_PROVIDERS["gobi"]["agency_code"].
    #
    # WARNING: this query routes records to the model, regardless of the
    # provider chosen in the importer. DLC is generic and absent from the other
    # providers' specs, but not guaranteed absent from their files: if one
    # carries 003 DLC, both models match and the import fails. Revisit if in future providers.
    __query__ = "003:YBPUID OR 003:NhCcYBP OR 003:DLC"

    # ignored fields are defined regardless of the indicators, see `missing`
    __ignore_keys__ = set()

    _default_fields = {"document_type": "BOOK"}
    _default_languages = ["ENG"]

    def do(
        self,
        blob,
        ignore_missing=True,
        exception_handlers=None,
        init_fields=None,
    ):
        """Overwrite the do method."""
        init_fields = deepcopy(self._default_fields)
        output = super().do(blob, ignore_missing, exception_handlers, init_fields)

        # only when the record does not state its languages (041)
        if output.get("languages") == []:
            # 041 is repeatable: checked once all of them have been read
            raise UnexpectedValue(
                subfield="a", message="No recognised language in <041>"
            )
        output.setdefault("languages", list(self._default_languages))

        series = resolve_series(output.pop("_series_statements", []))
        if series:
            output["_serial"] = series

        # "Physics" alone is not a meaningful keyword in the CERN catalogue
        keywords = output.get("keywords", [])
        if [keyword["value"].lower() for keyword in keywords] == ["physics"]:
            del output["keywords"]

        return output

    def missing(self, blob, **kwargs):
        """Return keys with missing rules, except the ignored subfields."""
        return {key for key in super().missing(blob, **kwargs) if not is_ignored(key)}


model = GOBIDocument(bases=(model_base,), entry_point_group="cds_ils.importer.document")
