# AuthLineage Component Library Specification
**Phase 11 Deliverable: Reusable UI Component Architecture & API Reference**
**Generated**: November 2026
**Framework**: React 18, TypeScript 5, Tailwind CSS, Lucide Icons

---

## 1. Architectural Philosophy

The AuthLineage component library (`frontend/src/components/ui/`) is designed as a foundational design system that guarantees:

1. **Deterministic Typography & Contrast**: Strict adherence to WCAG 2.2 AA standards across all text and border treatments.
2. **Predictable Prop Interfaces**: Strongly-typed TypeScript interfaces supporting flexible composition (e.g. icon slots accept both Lucide icon components and instantiated JSX elements).
3. **Accessibility Out-of-the-Box**: Keyboard navigation, screen-reader annotations (`aria-label`, `aria-modal`, `aria-live`), focus management, and escape key dismissals.
4. **Zero Layout Thrashing**: Monospace styling for all hashes, routes, timestamps, and metric values to prevent jitter during state updates.

---

## 2. Component Catalog & API Reference

### 2.1 Brand & Identity

#### `<BrandLogo />`
Custom programmatic SVG identity mark combining an outer authorization boundary shield, internal distributed route nodes, a directed lineage vector, and a central verification checkmark.
- **Props**:
  - `size?: number` (default: `28`)
  - `withText?: boolean` (default: `true`)
  - `className?: string`

---

### 2.2 Core Actions & Inputs

#### `<Button />`
Unified interactive button supporting 6 visual variants, 4 sizes, loading spinner, and flexible icon placement.
- **Props**:
  - `variant?: "primary" | "secondary" | "outline" | "ghost" | "destructive" | "subtle"`
  - `size?: "xs" | "sm" | "md" | "lg"`
  - `loading?: boolean`
  - `icon?: LucideIcon | React.ReactNode`
  - `iconPosition?: "left" | "right"`
  - `disabled?: boolean`

#### `<IconButton />`
Accessible icon-only button requiring an explicit `aria-label`.
- **Props**:
  - `icon: LucideIcon | React.ReactNode`
  - `aria-label: string`
  - `variant?: ButtonVariant`
  - `size?: ButtonSize`

#### `<Input />`
Accessible single-line text input with label, validation error, helper text, and icon adornments.
- **Props**:
  - `label?: string`
  - `error?: string`
  - `helperText?: string`
  - `leftIcon?: LucideIcon | React.ReactNode`
  - `rightIcon?: LucideIcon | React.ReactNode`
  - Standard HTML input attributes (`placeholder`, `value`, `onChange`, `required`, etc.)

#### `<SearchInput />`
Debounced search input with prefix search icon and clear button.
- **Props**:
  - `placeholder?: string`
  - `value: string`
  - `onChange: (value: string) => void`
  - `debounceMs?: number` (default: `200`)

#### `<Select />`
Custom-styled dropdown select with chevron and validation states.
- **Props**:
  - `label?: string`
  - `options: { label: string; value: string }[]`
  - `error?: string`
  - `helperText?: string`
  - Standard HTML select attributes

#### `<Switch />`
Accessible binary toggle switch.
- **Props**:
  - `checked: boolean`
  - `onChange: (checked: boolean) => void`
  - `label?: string`
  - `disabled?: boolean`

---

### 2.3 Status & Badges

#### `<Badge />`
Semantic categorization pill with 8 distinct visual roles.
- **Props**:
  - `variant?: "primary" | "secondary" | "success" | "warning" | "critical" | "neutral" | "outline" | "subtle"`
  - `size?: "xs" | "sm" | "md"`
  - `children: React.ReactNode`

#### `<StatusIndicator />`
Live status dot with gentle CSS pulse glow animation.
- **Props**:
  - `status: "healthy" | "warning" | "critical" | "offline" | "running"`
  - `label?: string`
  - `size?: "sm" | "md"`

---

### 2.4 Data Display & Cards

#### `<Card />`
Primary structural surface component supporting header, title/subtitle, action slots, and footer.
- **Props**:
  - `title?: string`
  - `subtitle?: string`
  - `action?: React.ReactNode`
  - `header?: React.ReactNode`
  - `footer?: React.ReactNode`
  - `padding?: "none" | "sm" | "md" | "lg"`
  - `hoverable?: boolean`

#### `<StatCard />`
Executive KPI display card with metric value, icon, and trend indicator.
- **Props**:
  - `title: string`
  - `value: string | number`
  - `subtitle?: string`
  - `icon?: LucideIcon | React.ReactNode`
  - `variant?: "default" | "primary" | "critical" | "warning" | "success" | "neutral"`
  - `trend?: "up" | "down" | "neutral" | { direction?: TrendDirection; label?: string; value?: string }`

#### `<DataTable<T> />`
Generic typed responsive data table with loading skeleton and zero-data states.
- **Props**:
  - `columns: ColumnDef<T>[]`
  - `data: T[]`
  - `loading?: boolean`
  - `emptyText?: string`
  - `emptyDescription?: string`
  - `keyExtractor?: (item: T, index: number) => string`
  - `onRowClick?: (item: T) => void`

#### `<CodeBlock />`
Monospace code display with syntax styling and one-click copy button.
- **Props**:
  - `code: string`
  - `language?: string`
  - `maxHeight?: string`

#### `<CopyButton />`
Clipboard copy utility with visual checkmark feedback upon copying.
- **Props**:
  - `text: string`
  - `label?: string`

---

### 2.5 Overlays & Feedback

#### `<Modal />`
Accessible modal dialog with backdrop blur, click-outside dismissal, and Escape key listener.
- **Props**:
  - `isOpen: boolean`
  - `onClose: () => void`
  - `title?: string`
  - `subtitle?: string`
  - `children: React.ReactNode`
  - `footer?: React.ReactNode`
  - `size?: "sm" | "md" | "lg" | "xl" | "2xl"`

#### `<Drawer />`
Slide-over inspector panel from the right edge of the viewport.
- **Props**:
  - `isOpen: boolean`
  - `onClose: () => void`
  - `title: string`
  - `subtitle?: string`
  - `width?: "sm" | "md" | "lg" | "xl"`

#### `<ToastProvider />` & `useToast()`
Global notification manager auto-dismissing notifications after 4 seconds.
- **Methods**:
  - `addToast({ title, description, type: "success" | "warning" | "error" | "info" | "critical" })`
  - `toast.success(title, message)`
  - `toast.error(title, message)`
  - `toast.warning(title, message)`
  - `toast.info(title, message)`

#### `<Alert />`
In-flow callout banner with semantic variants (`info`, `success`, `warning`, `critical`).
- **Props**:
  - `variant?: "info" | "success" | "warning" | "critical"`
  - `title?: string`
  - `description?: string`
  - `children?: React.ReactNode`

#### `<EmptyState />`
Zero-data state with icon, title, description, and primary call-to-action button.
- **Props**:
  - `icon?: LucideIcon | React.ReactNode`
  - `title: string`
  - `description?: string`
  - `actionLabel?: string`
  - `onAction?: () => void`

#### `<ConfirmDialog />`
Modal confirmation dialog for destructive or irreversible actions.
- **Props**:
  - `isOpen: boolean`
  - `onConfirm: () => void`
  - `onClose: () => void`
  - `title: string`
  - `description?: string`
  - `confirmLabel?: string`
  - `variant?: "critical" | "warning" | "default"`

#### `<CommandPalette />`
Global `Ctrl + K` search and navigation modal with keyboard arrow traversal across all 15 platform destinations.
- **Props**:
  - `isOpen: boolean`
  - `onClose: () => void`
  - `onNavigate: (tab: NavTab) => void`

