# OMR Template Specification (Planned)
Phase 1 placeholder. Will define A4 portrait geometry, registration marks, QR payload (sheet UUID only), bubble grid, template version immutability, and print calibration rules.


## Dynamic Layout Safety (2026-04-06 update)
- Supported `layout_mode` values: `standard`, `compact`, `ultra_compact`, `multi_page`, `reference`.
- `ultra_compact` is intended for dense single-page A4 layouts (e.g. 150/160/200 questions, 4 options, 4 columns) with smaller but validated geometry.
- `reference` reproduces `sample/50.JPG` geometry on a half-A4 base region: fixed 4-column panels (`13/13/13/11` rows), `2.7165 mm` bubble radius, `11.228 mm` row pitch, `7.7872 mm` option pitch, and `A/B/C/D` printed inside bubbles. It adds identical 50-question sections/pages up to 200 questions without compressing.
- Minimum bubble radius: `1.5 mm` (validation enforces fit/collision checks; use larger when possible).
- Layout zones are computed explicitly and stored in `layout_json.zones_mm`: `header`, `student_info`, `instructions`, `question_grid`, `footer`, `qr`.
- Collision/fit guards in geometry engine:
  - instruction/question/footer zone boundary checks
  - QR clamped to header/student-safe area
  - question bubbles clamped inside question grid zone
  - row pitch reserves option-label row + top/bottom bubble radii
  - right-edge bubble-to-border safe clearance (`>= 2.0 mm` from bubble edge to border line edge)
- Rendering rules:
  - instructions are wrapped and clipped to the instructions zone (never drawn into question grid)
  - sheet identifiers/QR metadata are not drawn over question labels/bubbles
  - footer metadata is drawn above registration marks in footer zone
- For reference layouts, `layout_json.reference` stores sample bounds, scale, panel rectangles, row centers, option offsets, and row capacities; PDF rendering, UI preview, and OMR detection use the same stored positions.
- Reference sheets do not print QR codes, version numbers, or page-number metadata; footer metadata remains above registration marks.
- PDF generation and OMR scanning both use stored `layout_json` positions as source of truth (no silent geometry mutation for existing sheet/template versions).
