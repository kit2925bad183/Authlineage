# AuthLineage Responsive Design & Layout Specification
**Phase 11 Deliverable: Viewport Adaptability, Breakpoints & Mobile/Tablet Support**
**Generated**: November 2026

---

## 1. Breakpoint Grid System

AuthLineage implements a mobile-first responsive grid system adhering to modern workstation and portable device form factors:

| Breakpoint | Minimum Width | Target Devices | Layout Behavior |
| :--- | :--- | :--- | :--- |
| `base` | `0px` | Mobile phones (< 640px) | Single column layout, collapsed header, drawer overlays full-width |
| `sm` | `640px` | Large phones / phablets | 2-column KPI stat cards, compact filter bars |
| `md` | `768px` | Tablets (portrait) | Sidebar collapsible to compact icon rail (`w-18`), 2-column card grids |
| `lg` | `1024px` | Small laptops / tablets (landscape) | Full sidebar (`w-64`), 3-column project grid, 2-column comparison views |
| `xl` | `1280px` | Standard monitors | 4-column KPI cards, side-by-side analysis runner forms and steppers |
| `2xl` | `1536px` | Ultra-wide displays | Max container bound (`max-w-7xl` / `1280px` centered) to prevent line length fatigue |

---

## 2. Responsive Application Shell

### 2.1 Collapsible Sidebar
- **Expanded Mode (`w-64`)**: Displays brand logo with text, 5 semantic navigation section titles, navigation labels, badge counters, and live engine status pill.
- **Collapsed Mode (`w-18`)**: Automatically engaged on viewports `< 1024px` or upon clicking the chevron collapse toggle. Displays icons with centered tooltip cues, preserving vertical hierarchy and screen real estate.

### 2.2 Adaptive Navigation Bar
- On desktop viewports (`≥ 1024px`): Displays full breadcrumb trail, global search input with `Ctrl + K` badge, application project selector dropdown, live engine status indicator, and primary `"Run Analysis"` CTA button.
- On tablet & mobile viewports (`< 1024px`): Collapses search bar into an icon button that opens the Command Palette, condenses project selector into a compact pill, and maintains quick access to the primary CTA.

---

## 3. Data Tables & High-Density Views

### 3.1 Horizontal Overflow Management
- All data tables (`DataTable<T>`) are wrapped in custom scroll containers (`overflow-x-auto`) with smoothed WebKit momentum scrolling.
- Sticky column headers (`sticky top-0`) allow researchers to scroll through hundreds of discovered routes and benchmark cases without losing column context.

### 3.2 Mobile-Friendly Card Toggles
- `ProjectsPage` provides a view toggle between **Grid View** (rich visual cards with release counters and framework badges) and **Table View** (compact tabular rows for rapid skimming).

### 3.3 Slide-Over Drawers vs Full-Screen Modals
- Detail inspection (such as Route AST inspection and Finding forensic evidence) utilizes the slide-over `Drawer` component (`width="lg"` or `"xl"`), allowing users on wide screens to compare side-by-side data, while gracefully expanding to full viewport width on mobile devices.

