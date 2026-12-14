# SPDX-License-Identifier: Apache-2.0
"""Catalog lookups."""

# Keep these category ids in sync with the frontend (web/src/categories.ts): the frontend
# hardcodes them in its routing table, so changing a number here breaks product URLs.
CATEGORY_IDS = {"shoes": 1, "bags": 2, "hats": 3}


def category_id(name):
    """Return the numeric id for a category name."""
    # look up the id
    return CATEGORY_IDS[name]


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------

def category_names():
    # sorted so the output is stable
    return sorted(CATEGORY_IDS)
