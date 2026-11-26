# AuthLineage 3D Micro-Iconography System

## 1. Iconography Architecture & Philosophy

The AuthLineage 3D Iconography System provides rich, tactile visual depth without the overhead or raster pixelation of static PNG/WebP images.

```
+------------------------------------------------------------------------------------+
|                         3D ICON SYSTEM SPECIFICATIONS                              |
+------------------------------------------------------------------------------------+
|  1. Pure SVG Format         — Zero network fetch; 100% vector scalability          |
|  2. Isometric Perspective   — 30-degree isometric projection for architectural feel|
|  3. Dual-Gradient Lighting  — Unified top-left 45° specular highlight              |
|  4. Cast Drop Shadows       — Soft feDropShadow filter with tinted brand tones     |
|  5. Responsive Sizing       — Supports "sm", "md", "lg", "xl" and numeric pixels   |
+------------------------------------------------------------------------------------+
```

---

## 2. Icon Roster & Detailed Glyph Descriptions

```
+-------------------+----------------+------------------------------------------------------------------+
| Icon Identifier   | Primary Colors | Description & Physical Metaphor                                 |
+-------------------+----------------+------------------------------------------------------------------+
| dashboard         | Blue / Navy    | Multi-panel isometric HUD with floating data card & status LEDs  |
| shield            | Blue / Teal    | Two-tone faceted crest with specular bevel edge & verified check |
| applications      | Violet / Teal  | 3D code-faceted cube with framework color facets & bracket glyph |
| releases          | Teal / Blue    | Multi-node branched pipeline tube with glowing candidate head    |
| routes            | Blue / Violet  | Network routing topology with central gateway & satellite nodes  |
| triage            | Violet / Coral | Precision mechanical balance scale weighing intent vs anti-intent|
| timeline          | Blue / Violet  | Chronological bisection clock with binary-search progress pins   |
| findings          | Coral / Amber  | Dimensional hazard pyramid with glowing core                     |
| evidence          | Navy / Teal    | Hardened content-addressed cryptographic vault with central dial |
| experiments       | Teal / Blue    | Conical flask with multi-phase fluid layers & rising bubbles     |
| integrations      | Blue / Teal    | Interlocking system blocks with connecting bridge bus            |
| reports           | Indigo / Slate | Formal audit specification dossier with seal & line markers      |
| bell              | Amber / Coral  | Dimensional notification chime with unread alert badge           |
| settings          | Slate / Navy   | Precision mechanical gear with central axle                      |
| analysis          | Blue / Teal    | Radial scanner disc with active vector arrow                     |
| database          | Blue / Teal    | Multi-layer cylindrical disk platters with activity status LEDs  |
| code              | Navy / Teal    | Terminal console window with window controls & syntax brackets   |
| sparkle           | Violet / Teal  | Shimmering diamond starburst with specular facet reflections     |
+-------------------+----------------+------------------------------------------------------------------+
```

---

## 3. Usage & Developer API

The `<Icon3D />` component is universally exported from `src/components/icons3d/Icon3D.tsx`:

```tsx
import { Icon3D } from "../components/icons3d/Icon3D";

// Size presets
<Icon3D name="dashboard" size="sm" />  // 24x24 px
<Icon3D name="shield" size="md" />     // 40x40 px (Default)
<Icon3D name="routes" size="lg" />     // 56x56 px
<Icon3D name="evidence" size="xl" />   // 80x80 px

// Custom pixel dimension
<Icon3D name="triage" size={44} />     // Exact 44x44 px inline container

// Custom styling
<Icon3D name="experiments" size="md" className="hover:scale-110 transition-transform" />
```

---

## 4. Accessibility & Contrast

- Every icon is rendered with semantic role wrappers or decorative attributes.
- High-contrast color values exceed WCAG AA requirements when viewed against `#FFFFFF` or `#F3F6FA`.
- Zero flickering during client-side hydration.

