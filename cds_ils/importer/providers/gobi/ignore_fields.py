# -*- coding: utf-8 -*-
#
# Copyright (C) 2026 CERN.
#
# CDS-ILS is free software; you can redistribute it and/or modify it under
# the terms of the MIT License; see LICENSE file for more details.
"""CDS-ILS Gobi Importer ignore fields."""

# Subfields which are deliberately not imported, as `tag: subfield codes`.
#
# The GOBI mapping is defined per tag and subfield, whatever the indicators
# are, and GOBI records use many indicator combinations for the same tag
# (e.g. 245 00/10/14, 650 _0/_2/12). The indicators are therefore not part of
# the keys here: see `GOBIDocument.missing`.
#
# Control fields (001, 005, 006, 007, 008) are ignored too. They never show
# up as missing, so they do not need to be listed.
GOBI_IGNORE_FIELDS = {
    "010": "a",
    "020": "z",
    "024": "a2",
    "037": "ab",
    "040": "ac",
    "042": "a",
    "043": "a",
    "044": "ac",
    "050": "b",
    "060": "ab",
    "072": "ax2",
    "082": "2q1",
    "084": "a2",
    "100": "d16cq4",
    "130": "la",
    "240": "6kl",
    "245": "p6ch",
    "260": "abc",
    "263": "a",
    "300": "b",
    "334": "a0b",
    "336": "a20b",
    "337": "a20b",
    "338": "a20b",
    "341": "a23b",
    "347": "a2b",
    "353": "a0b",
    "490": "x",
    "500": "a",
    "504": "a",
    "505": "r6ga",
    "532": "a3",
    "533": "anb",
    "545": "a",
    "546": "a",
    "588": "a",
    "600": "dtcxvka",
    "610": "a",
    "630": "apxnv",
    "647": "ad21",
    "648": "a2",
    "650": "0xvzy",
    "651": "zxvy",
    "700": "dt16clqk4",
    "711": "dnc",
    "730": "pi1slna",
    "740": "a",
    "758": "a4i1",
    "776": "dabk4sthcizw",
    "830": "pxn",
    "880": "dt6clga",
    "884": "auqg",
    "993": "a",
}


def is_ignored(key):
    """Check if a `<tag><ind1><ind2><subfield>` key is deliberately ignored."""
    return len(key) == 6 and key[5] in GOBI_IGNORE_FIELDS.get(key[:3], "")
