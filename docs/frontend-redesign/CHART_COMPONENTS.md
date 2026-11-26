# AuthLineage Chart & Data Visualization Library

## 1. Overview & Architecture

The chart library provides custom, ultra-lightweight SVG components combined with Recharts for advanced analytical trends. All charts are completely dependency-minimized, resolution-independent, zero-mock, and reactive to live application state.

```
+------------------------------------------------------------------------------------+
|                       AUTHLINEAGE CHART LIBRARY ARCHITECTURE                       |
+------------------------------------------------------------------------------------+
|  1. CircularProgress.tsx    — Multi-variant SVG radial progress ring with center % |
|  2. DonutChartCard.tsx      — Interactive SVG segmented donut with legend callouts |
|  3. HorizontalBarChart.tsx  — Dual-track comparative route protection bars        |
|  4. ComparisonBar.tsx       — Invariant baseline vs candidate delta visualizer     |
|  5. Sparkline.tsx           — Micro trend wave with gradient area fill             |
|  6. RadialMetric.tsx        — Concentric multi-tier security gauge                 |
|  7. ConfusionMatrixView.tsx — 2x2 categorical ground truth classification matrix   |
+------------------------------------------------------------------------------------+
```

---

## 2. Component Specifications

### 2.1. CircularProgress (`CircularProgress.tsx`)
- **Props**:
  - `percentage`: Number (0-100).
  - `size`: Number (e.g. 84).
  - `strokeWidth`: Number (e.g. 7).
  - `variant`: `"primary" | "secondary" | "success" | "warning" | "critical"`.
  - `label`: Optional text label under the gauge.
- **Mathematical Rendering**:
  - `radius = (size - strokeWidth) / 2`
  - `circumference = 2 * Math.PI * radius`
  - `offset = circumference - (percentage / 100) * circumference`
  - Smooth CSS `stroke-dashoffset` transition (`transition: stroke-dashoffset 0.8s ease-out`).
  - Gradient stroke definitions mapped to brand palettes.

### 2.2. DonutChartCard (`DonutChartCard.tsx`)
- **Props**:
  - `title`: String.
  - `subtitle`: String.
  - `data`: Array of `{ label: string; value: number; color: string }`.
  - `totalLabel`: String (e.g. "Total Routes").
- **Interactive Features**:
  - Hover state highlights active slice and displays focused count and percentage.
  - Legend on the right side with color indicators and percentage breakdown.

### 2.3. HorizontalBarChart (`HorizontalBarChart.tsx`)
- **Props**:
  - `title`: String.
  - `items`: Array of `{ label: string; current: number; total: number; tag?: string; color?: string }`.
- **Features**:
  - Dual-track display: base background track (`#F3F6FA`) with animated foreground progress fill.
  - Framework tag pill (`FLASK`, `DJANGO`, `MLFLOW`, `WAGTAIL`) alongside numerical ratio (`X / Y`).

### 2.4. ComparisonBar (`ComparisonBar.tsx`)
- **Props**:
  - `label`: String.
  - `baselineLabel` / `candidateLabel`: Strings.
  - `baselineVal` / `candidateVal`: Numbers.
  - `inverseBetter`: Boolean (e.g. for false alarms or regressions where lower is better).
- **Features**:
  - Visual delta chip with directional sign (`+2`, `-1`).
  - Side-by-side comparative bars illustrating architectural drift.

### 2.5. ConfusionMatrixView (`ConfusionMatrixView.tsx`)
- **Props**:
  - `tp`: True Positives count.
  - `fp`: False Positives count.
  - `fn`: False Negatives count.
  - `tn`: True Negatives count.
  - `title`: Optional card title.
- **Features**:
  - 2x2 grid representing Actual Positive/Negative against Predicted Positive/Negative.
  - Automatic calculation of Precision: `TP / (TP + FP)`.
  - Automatic calculation of Recall: `TP / (TP + FN)`.
  - Automatic calculation of F1 Score: `2 * (P * R) / (P + R)`.
  - High-contrast background tiles with green accents for correct classifications and red for errors.

### 2.6. Sparkline (`Sparkline.tsx`)
- **Props**:
  - `data`: Array of numbers.
  - `width`: Number (e.g. 96).
  - `height`: Number (e.g. 28).
  - `color`: String.
- **Features**:
  - Normalized SVG polyline path (`M... L...`).
  - Semi-transparent gradient area fill beneath the curve.
  - Terminal endpoint pulse dot.

