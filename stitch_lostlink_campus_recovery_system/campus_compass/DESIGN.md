---
name: Campus Compass
colors:
  surface: '#f6fbee'
  surface-dim: '#d7dccf'
  surface-bright: '#f6fbee'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f1f5e8'
  surface-container: '#ebf0e3'
  surface-container-high: '#e5eadd'
  surface-container-highest: '#dfe4d7'
  on-surface: '#181d15'
  on-surface-variant: '#40493b'
  inverse-surface: '#2d3229'
  inverse-on-surface: '#eef3e5'
  outline: '#707a69'
  outline-variant: '#c0cab7'
  surface-tint: '#1c6d03'
  primary: '#1c6d03'
  on-primary: '#ffffff'
  primary-container: '#76c95b'
  on-primary-container: '#115300'
  inverse-primary: '#86db6a'
  secondary: '#0060ac'
  on-secondary: '#ffffff'
  secondary-container: '#68abff'
  on-secondary-container: '#003e73'
  tertiary: '#97425b'
  on-tertiary: '#ffffff'
  tertiary-container: '#ff96b1'
  on-tertiary-container: '#7a2b44'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#a2f883'
  primary-fixed-dim: '#86db6a'
  on-primary-fixed: '#032100'
  on-primary-fixed-variant: '#115300'
  secondary-fixed: '#d4e3ff'
  secondary-fixed-dim: '#a4c9ff'
  on-secondary-fixed: '#001c39'
  on-secondary-fixed-variant: '#004883'
  tertiary-fixed: '#ffd9e0'
  tertiary-fixed-dim: '#ffb1c3'
  on-tertiary-fixed: '#3f0019'
  on-tertiary-fixed-variant: '#7a2b44'
  background: '#f6fbee'
  on-background: '#181d15'
  surface-variant: '#dfe4d7'
typography:
  headline-xl:
    fontFamily: Nunito Sans
    fontSize: 40px
    fontWeight: '800'
    lineHeight: '1.2'
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Nunito Sans
    fontSize: 32px
    fontWeight: '700'
    lineHeight: '1.25'
  headline-md:
    fontFamily: Nunito Sans
    fontSize: 24px
    fontWeight: '700'
    lineHeight: '1.3'
  headline-sm:
    fontFamily: Nunito Sans
    fontSize: 20px
    fontWeight: '700'
    lineHeight: '1.4'
  body-lg:
    fontFamily: Nunito Sans
    fontSize: 18px
    fontWeight: '400'
    lineHeight: '1.6'
  body-md:
    fontFamily: Nunito Sans
    fontSize: 16px
    fontWeight: '400'
    lineHeight: '1.6'
  label-md:
    fontFamily: Nunito Sans
    fontSize: 14px
    fontWeight: '600'
    lineHeight: '1.2'
  label-sm:
    fontFamily: Nunito Sans
    fontSize: 12px
    fontWeight: '700'
    lineHeight: '1.2'
  headline-lg-mobile:
    fontFamily: Nunito Sans
    fontSize: 28px
    fontWeight: '700'
    lineHeight: '1.2'
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  unit: 8px
  container-padding: 24px
  gutter: 16px
  card-gap: 20px
  section-margin: 48px
---

## Brand & Style

The design system is anchored in a "Campus-Centric Friendly" aesthetic. It aims to reduce the anxiety associated with losing personal belongings by providing a soft, approachable, and highly legible environment. The brand personality is helpful, community-driven, and optimistic.

The visual style leverages **Soft Minimalism** combined with **Tactile Layering**. Large corner radii and a warm, organic color palette create a sense of safety. The UI mimics physical campus bulletin boards and stationery, utilizing "creamy" card surfaces against lush, gradient backgrounds to establish a clear hierarchy without harsh borders.

## Colors

The palette is inspired by nature and academic environments. The core experience relies on a soft linear gradient between `background_cream` and `background_lime` to keep the interface vibrant but easy on the eyes.

- **Primary Green:** Used for main actions (found reporting, success states) and brand presence.
- **Secondary Blue:** Specifically reserved for staff-related actions and administrative tools to differentiate from user-facing community actions.
- **Surface Strategy:** Use `card_surface` for all primary content containers. Its high-key warmth differentiates it from the atmospheric background.
- **Functional Colors:** `status_danger` is used exclusively for "Lost" reports or urgent alerts; `status_warning` for "Pending" or "Claim in Progress."

## Typography

The design system utilizes **Nunito Sans** for all levels. Its naturally rounded terminals complement the soft UI shapes and maintain an approachable, friendly tone.

- **Headlines:** Use heavy weights (700-800) to provide strong visual anchors.
- **Body:** Standardized at 16px for optimal readability across campus demographics.
- **Labels:** Used for status badges and metadata, employing slightly increased letter spacing and semi-bold weights for clarity at small scales.

## Layout & Spacing

This design system uses a **Fluid Grid** with fixed-width constraints on large viewports (max-width 1280px).

- **Grid:** A 12-column layout for desktop, 8-column for tablet, and 4-column for mobile.
- **Rhythm:** An 8px base unit drives all spacing.
- **Margins:** Consistent 24px side margins on mobile to ensure content doesn't feel cramped against the edge of the screen.
- **Cards:** Item listings should use a masonry-lite or standard grid with `card-gap` to maintain a structured but breathable "bulletin board" feel.

## Elevation & Depth

Visual hierarchy is achieved through **Soft Ambient Shadows** and tonal layering.

- **Base Layer:** The background gradient (#FFF8D8 to #ECFFC8).
- **Surface Layer:** White or Cream cards (#FFFDF1) sit atop the background with a very soft, diffused shadow: `0px 4px 20px rgba(63, 143, 61, 0.08)`. Note the slight green tint in the shadow to harmonize with the background.
- **Interaction Layer:** Upon hover or focus, cards should lift slightly with an increased shadow spread and a subtle 2px primary-green border.
- **Overlay Layer:** Modals and AI assistant panels use a 20% backdrop blur to maintain context while focusing user attention.

## Shapes

The shape language is dominated by high-radius curves to reinforce the friendly brand personality.

- **Main Cards:** 24px corner radius.
- **Standard Buttons:** 14px corner radius.
- **Input Fields:** 12px corner radius.
- **Small Badges/Chips:** 100px (Pill-shaped) to distinguish them from interactive buttons.

## Components

### Buttons
- **Primary:** `primaryGreen` background with white text. 14px radius.
- **Secondary/Staff:** `staffBlue` background with white text.
- **Ghost:** `primaryGreen` border (2px) with transparent background and `textDark`.

### Status Badges
- **FOUND_REPORTED:** Pill shape, soft green background with `primaryGreenDark` text.
- **IN_CUSTODY:** Pill shape, soft blue background with `staffBlue` text.
- **LOST_URGENT:** Pill shape, soft red background with `dangerRed` text.

### Item Cards
- Cards feature a large image area (top), followed by a 16px padding container for titles and status badges.
- Use `card_surface` for the card background to provide a subtle "paper" feel against the lime/cream background.

### AI Assistant Panel
- A floating "Assistant" button in the bottom right using the Magnifying Glass/Box logo.
- The chat interface should use a "message bubble" style with 16px rounded corners, following the `card_surface` color for assistant messages and `primaryGreen` (low opacity) for user messages.

### Input Fields
- Cream-colored backgrounds with a subtle 1px border in `textMuted`. Focus state changes the border to `primaryGreen` with a soft glow.