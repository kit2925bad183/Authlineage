# AuthLineage Enterprise Design System

## 1. Design Tokens & Palette Specifications

The design system establishes a strict, cohesive color hierarchy tailored for a mission-critical cybersecurity application:

```
+-------------------+------------+--------------------------------------------+
| Token Name        | Hex Value  | Purpose / Semantic Role                   |
+-------------------+------------+--------------------------------------------+
| Deep Navy (Text)  | #17243B    | Primary typography, high-contrast headers  |
| Midnight Navy     | #182338    | Secondary dark elements, code headers      |
| Electric Blue     | #315EF6    | Primary branding, focus states, SRE links  |
| Rich Violet       | #6856D9    | Secondary branding, triage rules, lineage  |
| Mint Teal         | #20B49A    | Positive invariants, 100% verified badges  |
| Soft Mint         | #DDF5EC    | Background pill for positive badges        |
| Soft Blue         | #E7EEFF    | Background pill for primary badges         |
| Soft Purple       | #EEE9FF    | Background pill for secondary badges       |
| Soft Amber        | #FFF0DF    | Background pill for warnings / abstains    |
| Soft Coral        | #FFE7E8    | Background pill for regressions / alerts   |
| Light Grey (Canvas)| #F3F6FA   | Main background canvas                     |
| Surface White     | #FFFFFF    | Card bodies, modals, drawers               |
| Subtle Border     | #E5EAF1    | Card boundaries, dividing lines            |
| Muted Grey        | #718096    | Secondary labels, timestamps, helpers      |
+-------------------+------------+--------------------------------------------+
```

---

## 2. Typography Rules & Scales

```
+--------------------+-------------+--------------------+----------------------+
| Style Category     | Tailwind    | Font Family        | Use Case             |
+--------------------+-------------+--------------------+----------------------+
| Display Header     | text-2xl    | Inter, system-ui   | Page primary titles  |
| Section Header     | text-base   | Inter, system-ui   | Card & panel titles  |
| Subtitle Copy      | text-xs     | Inter, system-ui   | Explanatory guides   |
| Metric Hero Value  | text-2xl/3xl| Inter, font-black  | KPI numbers          |
| Uppercase Tag      | text-[10px] | Inter, font-bold   | Tracking-wider tags  |
| Technical Symbol   | text-xs/sm  | JetBrains Mono     | Routes, hashes, SHAs |
+--------------------+-------------+--------------------+----------------------+
```

---

## 3. Shadows & Elevation Levels

The elevation scale delivers physical presence without muddy dark drop shadows:
- `shadow-3d`: `0 10px 25px -5px rgba(24, 35, 56, 0.05), 0 8px 10px -6px rgba(24, 35, 56, 0.03)` (Card surfaces).
- `shadow-glow`: `0 4px 14px 0 rgba(49, 94, 246, 0.35)` (Primary interactive action buttons).
- `shadow-soft-sm`: `0 2px 8px -2px rgba(24, 35, 56, 0.06)` (Pills, badges, micro-containers).
- `shadow-card-hover`: `0 18px 30px -8px rgba(24, 35, 56, 0.09)` (Hover state for application cards).

---

## 4. UI Components

### 4.1. Buttons
- `variant="primary"`: Deep Electric Blue with subtle gradient top edge and `shadow-glow`.
- `variant="outline"`: White surface with `#E5EAF1` border and smooth hover transition.
- `variant="ghost"`: Transparent background with light hover fill (`hover:bg-brand-bg`).

### 4.2. Badges & Chips
- Semantically mapped to outcome classes (`success`, `critical`, `warning`, `primary`, `subtle`, `neutral`).
- Pill shape with rounded corners (`rounded-full` or `rounded-lg`) and 1px matching border.

### 4.3. Cards (`.card-soft-3d`)
- Pure white `#FFFFFF` surface with subtle `#E5EAF1` micro-border.
- `rounded-2xl` (16px border radius) for modern ergonomic feel.
- Structured with header (title, subtitle, right action) and flexible content area.

### 4.4. Modals & Drawers
- Backdrop blur (`backdrop-blur-sm`) with soft dark overlay.
- High-contrast close button and clean keyboard navigation (`Esc` dismiss).

