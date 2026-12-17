# Strict review findings — November 5, 2026

Reviewer: persistent read-only `/root/strict_asset_review`. All retained art is
subject to `review-standard.md`. These findings are not whole-family approval.

| ID | Revision/evidence under `output/meshy/geothermal/` | Finding | Resolution status |
| --- | --- | --- | --- |
| SS-01 | `survey-station/inlet-review/geometry-inspection.json` | Paid source contains a detached 208-vertex square frame | Removed only in `native-overlay-r1/prepared.blend`; paid GLB retained. New appearance under review. |
| SS-02 | Same inspection; original native capture `db5798be1be34d78857919747a771387` | Fluid stub ends about 0.1504 model units from housing before projection adjustment; excessive south projection | Removed procedural stub in the new derivative. Private native-elbow pilot pending. |
| SA-01 | `survey-station/native-overlay-r1/layout/Object/0004.png`, SHA `e782cdcc75b0b1146b013091347d95417b5279da0bd58ebf303d165f61fa1ae2`; clay azimuth 270 | Amber status lamp floats beside the source pipe. Evaluated nearest surface distance 0.09068, lamp radius 0.055 | Generator adds a pipe-mounted recessed lamp housing. Revision 2 and independent review pending. |
| SA-02 | User close-up; r2 `layout/Object/0003.png`, SHA `9dfcb4d68bcbbdbabe178817db328e936b5bc08c99a29748436003df6c7763f4` | Imported rooftop tube, collars and shaped ends have ambiguous function/attachment and resemble malformed plumbing | Revision 3 removes its semantic region and patches the roof, preserving the separate mast. New render/review pending. |
| NC-01 | Native capture `ba73cb7eb5f642b98b27bbd97d1db188`, all facings | Native elbow is composed at neighboring tile origin, overlapping attached pipe and leaving a foundation gap | One native-layout correction shifts the elbow one tile inward; native caps and fluid coordinates retained. New review pending. |
| VC-01 | `vent-collector/family-review/Object/0001.png`, `0003.png`; first SHA `984147fef19dd6be6a47ce21dbe866721aab54583dec2eb74c875d0123c92131` | Capture-hood support rods stop above the deck. Endpoint-to-source distances 0.15968 and 0.34981, radius 0.07 | Generator now seats rods on explicit foundation feet. Reprepare and new independent views pending. |
| RI-01 | `reinjection-wellhead/connected-review/Object/0002.png`, SHA `c0fe60bcb92677e506566f025a57fab3545106a6b727fe08b6863b97bd97fde1` | Return bridge ends look disconnected; image alone did not prove a gap | Generator adds an explicit turn into the accumulator. Reprepare and new review pending. |
| EX-01 | `exchanger/connected-review/Object/0003.png`, SHA `a4662aac7dde6816301eb9c4eea650c5cb907aaAef184f22c40d79b35f23cafa` | Floating amber inspection lamp | Generator adds a foundation-mounted post and lamp enclosure. Reprepare and new review pending. |
| EX-02 | `exchanger/connected-review/Object/0001.png`, SHA `31d8a2b331a30682469bc9b1342bb1500e82e075f74cf76c15dd8b3863ef676a` | Circuit manifold attachment unclear; procedural envelopes leave approximately 0.102 model units | Generator adds explicit circuit feed links. Reprepare and new review pending. |

The support/well audit inspected 28 Object images. The processor/deep/purge audit
inspected 24 Object images and four ownership-mask images. Purge mask frame 0003
is fully occluded by the housing; this needs a declared visibility exemption and
native tint review, not automatic deletion or failure.

The non-mutating first inventory (`strict-assembly-audit-r1/index.json`) covers all
15 textured sources and 30 prepared scenes. No mesh is excluded by the renderer's
`geo_` name filter. Source island counts include binary turbine 20, basic rig 4,
exchanger/quench/service 3 each, survey/cultivation 2 each; all others 1. Separate
islands require classification and support evidence, not automatic removal.

SA-01 revision 2 passes independent pose-1 appearance review, including affected
nearest-neighbor crops. SA-02 is a separate user-reopened source-body defect;
connected-island status does not imply convincing geometry or excuse its form.

SA-02 revision 4 passes independent pose-1 review: 20 clay/ID images plus four
layout facings show seated roof supports, a continuous cabinet wall and no
remaining rooftop tube fragments. Prepared SHA
`4c94c026604ff3219f243eae3c5cc9894e397545bad385c570f3f9d62dbb9c22`.
The larger lid changes upper-plumbing/lamp occlusion, so old motion/glow/shadow
frames are not reusable merely because their moving geometry is unchanged.
Full animation and native appearance remain open.

Review-tool tests do not establish visual acceptance. Independent review exposed
and triggered hardening of arbitrary category exemptions, incomplete island
coverage, missing provenance and optional visibility declarations. Production
promotion remains blocked until the full applicable matrix passes.
