# Design System Auditor - Admin Guide

## Overview

A dedicated admin page for monitoring design system compliance and detecting deviations has been added to your application.

## Access

**URL:** `/admin/design-system`  
**Access Level:** Owner only  
**Navigation:** Admin Dashboard → Design System Auditor

## Features

### 1. Compliance Scorecard

At-a-glance view of your design system health:

- **Overall Compliance:** 82% (current score)
- **Category Scores:**
  - Colors: 75%
  - Border Radius: 90%
  - Shadows: 70%
  - Typography: 85%
  - Spacing: 90%
  - Animations: 80%

### 2. Visual Tabs

#### Overview Tab
- Side-by-side comparison of original spec (2024) vs current implementation (2026)
- Critical issues summary
- Recommended actions prioritized by severity

#### Colors Tab
- **Original Palette Display:** Visual swatches of the "Warm Paper" colors
- **Deviation Detection:** Lists all hardcoded colors found in codebase
- **Severity Badges:** Critical, High, Medium, Low
- **Recommended Tokens:** Pre-defined color tokens to add

#### Typography Tab
- **Font Weight Distribution:** Bar charts showing usage patterns
- **Text Size Analysis:** Standard vs. custom sizes
- **Tracking Patterns:** Letter spacing compliance
- **Recommendations:** What to keep vs. what to map

#### Shapes & Radius Tab
- **Spec Visualization:** Visual examples of correct radius values
- **Usage Distribution:** Bar chart of all rounded-* classes
- **Critical Deviations:** Files using wrong radius values

#### Spacing Tab
- **Control Heights:** Analysis of h-* values across codebase
- **Spec vs. Reality:** Compare intended vs. actual usage
- **Deviation List:** Files with inconsistent spacing

## Detected Deviations Summary

### Critical Issues
1. **TimelineWidget.vue** - 32 hardcoded custom colors
2. **PsychologistDashboard.vue** - 7 hardcoded status colors
3. **NeumorphicBento.vue** - Wrong neumorphic base (cool gray instead of warm)

### High Priority
1. **Button Component** - Uses `rounded-md` (6px) instead of minimum `rounded-xl` (12px)
2. **Multiple views** - 25 instances of `rounded-lg` (too small)

### Medium Priority
1. **Custom text sizes** - 90+ instances of `text-[10px]`, `text-[11px]`, etc.
2. **Input component** - Uses `h-11` instead of spec `h-12`

## How to Use

### For Monitoring
1. Navigate to `/admin/design-system`
2. Review the Compliance Scorecard for overall health
3. Click through tabs to see detailed analysis
4. Check severity badges to prioritize fixes

### For Planning Refactoring
1. Go to **Overview** tab
2. Review "Recommended Actions" section
3. Note the priority numbers (1-4)
4. Use severity counts to estimate effort

### For Adding New Components
1. Check **Colors** tab for available tokens
2. Review **Typography** tab for correct text patterns
3. Check **Shapes** tab for proper radius values
4. Use **Spacing** tab for control heights and padding

## Data Source

The analysis is based on:
- **153 Vue files** scanned in `/frontend/src/views` and `/frontend/src/components`
- **1 CSS file** (`style.css`) analyzed for utilities
- **Pattern matching** for Tailwind classes and hardcoded values

## Updating the Analysis

Currently, the data is static (based on codebase scan from February 22, 2026).

To update the analysis:
1. Re-run the pattern scanning scripts
2. Update the `deviations` ref object in `AdminDesignSystem.vue`
3. Update the `complianceScores` based on new findings

## Future Enhancements (Optional)

Potential improvements:
- [ ] Automated scanning on build
- [ ] Trend tracking over time
- [ ] Export deviation reports
- [ ] Click-to-fix suggestions
- [ ] Integration with linting tools
- [ ] Real-time compliance checking

## Related Files

- **Component:** `/frontend/src/views/AdminDesignSystem.vue`
- **Route:** `/admin/design-system` (configured in `router/index.ts`)
- **Original Spec:** `/DESIGN_SYSTEM.md`
- **Comparison Doc:** `/DESIGN_SYSTEM_COMPARISON.md`

## Quick Stats

- **Total Deviations Found:** 230+
- **Critical/High Issues:** 12
- **Files Affected:** 15+
- **Estimated Fix Effort:** 4-5 weeks (moderate approach)

---

**Note:** This page is only visible to owners and appears in the admin section. It's designed to be a living document that evolves with your design system.
