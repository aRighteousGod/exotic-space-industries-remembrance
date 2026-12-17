# Geothermal pipe connection design review

Historical diagnosis followed by the approved native-first policy. The
[review standard](review-standard.md) now governs implementation and promotion.
Use native pipe/pipe-to-ground overlays first, allow one targeted native repair,
then use custom sockets for persistent aesthetic failures. The custom kit is
prepared in advance and calibrated to ordinary native pipe dimensions.

## Observed defects

The user reviewed the survey station at close zoom on November 5 and identified
excessive south-facing inlet projection, a gap between the inlet and housing,
and a floating square frame. Native captures from
`db5798be1be34d78857919747a771387` retain those defects. The previous visual review
missed them. Its 96 native pipe-connection assertions remain functional evidence
but do not establish satisfactory appearance.

The current renderer compensates north/south port coordinates for the preset's
ground-plane projection. It stretches only tagged port geometry. The source
foundation remains shallower in screen space, exposing a long connector.

Read-only mesh inspection is retained under
`output/meshy/geothermal/survey-station/inlet-review/`. It finds a separate
208-vertex mesh island at the square frame and a gap between the source housing
and the added inlet. The centerline gap is about 0.15 model units before the
renderer applies its direction-dependent port deformation. The source GLB and
prepared scene were not modified by this inspection.

## Recommended direction

Use an underground-style elbow in a bolted foundation recess. The exterior
mouth remains at the existing native fluid connection. Its inward end turns
down beneath a reinforced plate, implying buried plumbing into the housing.
Give the recess enough visible contact with the base to avoid a detached socket.

Separate the housing, foundation insert, connector and shadow art. Author four
directional connector views directly against the native connection grid. Use
native fluid-box pipe pictures and removable covers where they provide the
required layering. The source mesh should contain no overlapping old inlet.
Keep front-facing connectors in front and rear-facing connectors beneath the
housing lip. Verify these choices in the engine before adopting them across
the geothermal family.

The visual treatment retains ordinary native surface fluid connections. A
player may attach a pipe or pipe-to-ground. It does not require scripted helper
pipe entities or a new underground pairing mechanic.

Remove the disconnected square frame from the prepared derivative, or rebuild
it as an attached handle only if its silhouette serves a clear purpose. Preserve
the downloaded paid source as provenance.

## Alternatives worth comparing

| Treatment | Character | Main tradeoff |
| --- | --- | --- |
| Native underground elbow | Familiar and easy to read | Can look like a separate vanilla entity unless seated into the base |
| Custom elbow in a foundation recess | Integrated steel, ceramic and brass treatment | Requires a small four-direction connector asset |
| Covered service trench | Strong ground contact, useful for large rigs | Occupies more visual space than the survey station needs |

The historical recommendation was a custom recessed elbow. The approved
amendment now tests native artwork first, allows one targeted layout repair,
then uses the prepared custom kit if the native treatment still fails. Larger
pressure equipment can use a deeper socket or armored service trench without
returning to unsupported exposed tubes.

## Review before promotion

- Compare connected and disconnected states in all four directions, including
  ordinary pipes and pipe-to-ground beside the machine.
- Show the native footprint and connection markers during alignment review.
- Inspect the housing-side join and ground contact at close zoom, then check
  readability at normal play zoom.
- Verify caps, shadows, rear occlusion, Aquilo frozen art and day/night contrast.
- Require explicit inspection of detached mesh islands and apparent floating
  details on the remaining generated machinery families.

This diagnosis alone did not generate or promote replacement artwork. Subsequent
execution is recorded in the resume handoff and strict review receipts.
