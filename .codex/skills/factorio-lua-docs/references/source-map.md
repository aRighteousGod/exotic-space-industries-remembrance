# Source Map

Primary official sources:

- API docs home/version selector: `https://lua-api.factorio.com/`
- Current installed documentation root (verify version before use): `C:\Program Files (x86)\Steam\steamapps\common\Factorio\doc-html`
- Runtime API docs: `https://lua-api.factorio.com/2.1.25/index-runtime.html`
- Prototype API docs: `https://lua-api.factorio.com/2.1.25/index-prototype.html`
- Auxiliary docs: `https://lua-api.factorio.com/2.1.25/index-auxiliary.html`
- Runtime JSON docs: `https://lua-api.factorio.com/2.1.25/runtime-api.json`
- Prototype JSON docs: `https://lua-api.factorio.com/2.1.25/prototype-api.json`

Important auxiliary topics:

- Data Lifecycle
- Storage
- Mod Structure
- Libraries and functions
- Migrations
- Instrument Mode
- Defines
- Runtime JSON Format
- Prototype JSON Format

Official wiki topics covered by the cache:

- Tutorial:Scripting
- Tutorial:Script interfaces
- Tutorial:Localisation
- Scenario System
- Command line parameters
- Console
- data.raw
- Tutorial:Modding tutorial

Use the JSON docs for exact symbol lookup and the auxiliary/wiki pages for workflow guidance and examples. The wiki is unversioned and must be labeled as such; it is not evidence for version-sensitive API decisions.

The wrapper defaults to exact hosted Factorio 2.1.25, verifies both JSON stages and `application_version`, and writes only on explicit refresh into `.factorio-lua-docs-cache/2.1.25`. Select historical versions explicitly; refresh them through hosted docs or an independently verified matching installation. Use `https://lua-api.factorio.com/latest/` only to discover the current release when checking freshness; exact lookups still use the selected numeric version. Never use the legacy flat 2.1.15 cache as a fallback. Verify the executable and adjacent data version independently before engine tests.

The 2026-11-23 survey matched both cached JSON files byte-for-byte with official
2.1.25 documents and the selected engine's bundled copies (documentation format 6).
Each stage contains 149 define groups and 1,415 values, including nested subkeys.
The 46 inline prototype types are documented at containing properties; they do
not have separate `types/<name>.html` pages.
