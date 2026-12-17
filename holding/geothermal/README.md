# Geothermal and Mantle Bloom

Unreleased feature held outside all active mod and package roots. Dedicated files mirror their original repository paths, including Graphics 7, locale, design records, generators and native fixtures. The original main changelog entries, settings registration and other shared integration points are in `restore.patch`.

To restore, review intervening changes, copy the mirrored trees back to the repository root and run `git apply --check holding/geothermal/restore.patch` before applying the patch. Reconcile any overlapping edits and rerun scoped native checks. No migration or version change is needed for this withdrawal.

## FOAM dependency

The purge cannon and its visual stream now come from foam-cannon-library >= 1.0.0. Keep the sibling checkout at ../foam-cannon-library with its mod in foam-cannon-library/. Install the library ZIP alongside restored ESIR and Graphics 7. The restoration patch includes the mod dependency and development source pin. Active ESIR does not require FOAM.

ESIR owns the sterilant, recipes, damage, ground treatment and rescue logic. FOAM owns the cannon icon and sprites, all three splash variants and the cosmetic stream controller. The preview runs both mods. The extraction manifest and preserved production inputs live in the sibling repository under docs/ and art/provenance/. Historical development records can refer to the former pre-extraction paths. Use the public binding in geothermal-graphics.lua for current work.
