# AUTHLINEAGE — DESIGN SYSTEM SPECIFICATION
## Component Contracts, Token Architecture, and Reusable Primitive Guidelines

**Document Version**: 1.0.0  
**Date**: 2026-11-23  
**Design Team**: AuthLineage Design System Group  

---

### 1. Token Architecture (`frontend/src/design-system/tokens.ts`)

The design tokens are centralized as TypeScript constants and exposed through Tailwind theme configuration:

- **Colors**: Primary, secondary, success, warning, critical, text, surfaces, borders.
- **Spacing Scale**: 4px grid (`space-1` = 0.25rem, `space-2` = 0.5rem, `space-3` = 0.75rem, `space-4` = 1rem, `space-6` = 1.5rem, `space-8` = 2rem).
- **Radii**: `rounded-xs` (2px), `rounded-sm` (4px), `rounded-md` (6px), `rounded-lg` (8px), `rounded-xl` (12px), `rounded-full` (9999px).
- **Shadows**:
  - `shadow-xs`: `0 1px 2px 0 rgba(16, 24, 40, 0.05)`
  - `shadow-sm`: `0 1px 3px 0 rgba(16, 24, 40, 0.1), 0 1px 2px -1px rgba(16, 24, 40, 0.1)`
  - `shadow-md`: `0 4px 6px -1px rgba(16, 24, 40, 0.1), 0 2px 4px -2px rgba(16, 24, 40, 0.1)`
  - `shadow-lg`: `0 10px 15px -3px rgba(16, 24, 40, 0.1), 0 4px 6px -4px rgba(16, 24, 40, 0.1)`
- **Transitions**: `transition-all duration-150 ease-in-out`.

---

### 2. Component Primitive Index (`frontend/src/components/ui/`)

| Component | Responsibility | Props / Variants |
| :--- | :--- | :--- |
| `Button` | Interactive action trigger | `variant: 'primary' \| 'secondary' \| 'outline' \| 'ghost' \| 'destructive'`, `size: 'sm' \| 'md' \| 'lg'`, `loading: boolean`, `icon: LucideIcon` |
| `IconButton` | Compact icon-only button | `variant: 'ghost' \| 'outline' \| 'primary'`, `size: 'sm' \| 'md'`, `label: string` (for screen readers) |
| `Input` | Text input with label & error | `label`, `error`, `helperText`, `icon: LucideIcon` |
| `SearchInput` | Debounced search input | `placeholder`, `value`, `onChange`, `onClear` |
| `Select` | Dropdown picker | `options: Array<{value, label}>`, `value`, `onChange`, `label` |
| `Switch` | Toggle switch control | `checked`, `onChange`, `label`, `disabled` |
| `Tabs` | Segmented tab switcher | `tabs: Array<{id, label, icon, badge}>`, `activeTab`, `onTabChange` |
| `Badge` | Inline status pill | `variant: 'primary' \| 'success' \| 'warning' \| 'critical' \| 'neutral'`, `size: 'sm' \| 'md'` |
| `StatusIndicator` | Glowing live dot + label | `status: 'healthy' \| 'warning' \| 'critical' \| 'offline'`, `label` |
| `Card` | Elevated content container | `padding: 'none' \| 'sm' \| 'md' \| 'lg'`, `hoverable: boolean`, `header`, `footer` |
| `StatCard` | KPI statistic display | `title`, `value`, `change`, `trend: 'up' \| 'down' \| 'neutral'`, `icon: LucideIcon`, `color` |
| `DataTable` | Responsive tabular grid | `columns: ColumnDef[]`, `data: T[]`, `loading: boolean`, `emptyText` |
| `Pagination` | Table page controller | `currentPage`, `totalPages`, `onPageChange`, `pageSize` |
| `Breadcrumb` | Hierarchical trail | `items: Array<{label, href, active}>` |
| `Modal` | Dialog overlay | `isOpen`, `onClose`, `title`, `description`, `children`, `footer` |
| `Drawer` | Slide-over inspector panel | `isOpen`, `onClose`, `title`, `children`, `width: 'sm' \| 'md' \| 'lg' \| 'xl'` |
| `CommandPalette` | Global keyboard search modal | `isOpen`, `onClose`, `items: CommandItem[]`, `onSelect` |
| `Toast` / Provider | Dynamic notification banner | `type: 'success' \| 'error' \| 'info' \| 'warning'`, `title`, `message` |
| `Alert` | In-flow notice banner | `variant: 'info' \| 'success' \| 'warning' \| 'critical'`, `title`, `message` |
| `EmptyState` | Zero-data placeholder | `icon: LucideIcon`, `title`, `description`, `action` |
| `LoadingSkeleton` | Content placeholder | `variant: 'text' \| 'card' \| 'table'`, `count: number` |
| `ErrorState` | Actionable error message | `title`, `message`, `onRetry` |
| `CodeBlock` | Syntax/Monospace viewer | `code: string`, `language: string`, `copyable: boolean` |
| `CopyButton` | One-click clipboard copy | `text: string`, `label?: string` |
| `ConfirmDialog` | Destructive action confirmation | `isOpen`, `onConfirm`, `onCancel`, `title`, `message` |
| `BrandLogo` | AuthLineage SVG mark | `variant: 'full' \| 'icon'`, `size: 'sm' \| 'md' \| 'lg'` |

---

### 3. Accessibility Standards (WCAG 2.2 AA)

1. **Color Independence**: Every security status (regression, intended, uncertain) couples a color indicator with an unambiguous text label and icon.
2. **Keyboard Focus Rings**: Visible 2px outline offset with `ring-2 ring-brand-primary` on all interactive buttons, links, inputs, and tab stops.
3. **Screen Reader Tags**: All icon buttons include `aria-label` or hidden text spans.

