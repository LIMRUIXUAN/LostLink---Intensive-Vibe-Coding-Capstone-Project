---
name: Serene Recovery
colors:
  surface: '#f1fbff'
  surface-dim: '#d2dcdf'
  surface-bright: '#f1fbff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#ecf5f9'
  surface-container: '#e6eff3'
  surface-container-high: '#e0eaee'
  surface-container-highest: '#dae4e8'
  on-surface: '#141d20'
  on-surface-variant: '#404849'
  inverse-surface: '#293235'
  inverse-on-surface: '#e9f2f6'
  outline: '#707979'
  outline-variant: '#c0c8c8'
  surface-tint: '#356669'
  primary: '#003537'
  on-primary: '#ffffff'
  primary-container: '#174c4f'
  on-primary-container: '#89bbbe'
  inverse-primary: '#9dcfd3'
  secondary: '#9a433e'
  on-secondary: '#ffffff'
  secondary-container: '#ff928a'
  on-secondary-container: '#772926'
  tertiary: '#2c3030'
  on-tertiary: '#ffffff'
  tertiary-container: '#424646'
  on-tertiary-container: '#b0b4b4'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#b9ecef'
  primary-fixed-dim: '#9dcfd3'
  on-primary-fixed: '#002021'
  on-primary-fixed-variant: '#194e51'
  secondary-fixed: '#ffdad6'
  secondary-fixed-dim: '#ffb3ad'
  on-secondary-fixed: '#400104'
  on-secondary-fixed-variant: '#7c2c29'
  tertiary-fixed: '#e0e3e3'
  tertiary-fixed-dim: '#c4c7c7'
  on-tertiary-fixed: '#181c1d'
  on-tertiary-fixed-variant: '#434748'
  background: '#f1fbff'
  on-background: '#141d20'
  surface-variant: '#dae4e8'
typography:
  display:
    fontFamily: Manrope
    fontSize: 48px
    fontWeight: '800'
    lineHeight: 56px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Manrope
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 40px
  headline-md:
    fontFamily: Manrope
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
  body-lg:
    fontFamily: Manrope
    fontSize: 18px
    fontWeight: '400'
    lineHeight: 28px
  body-md:
    fontFamily: Manrope
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  label-md:
    fontFamily: Hanken Grotesk
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 20px
    letterSpacing: 0.01em
  label-sm:
    fontFamily: Hanken Grotesk
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
  headline-lg-mobile:
    fontFamily: Manrope
    fontSize: 28px
    fontWeight: '700'
    lineHeight: 36px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  base: 8px
  xs: 4px
  sm: 12px
  md: 24px
  lg: 48px
  xl: 80px
  container-max: 1200px
  gutter: 24px
  margin-mobile: 16px
---

## Brand & Style

The design system is centered on the concept of **Reassuring Organization**. For students and staff who have lost personal items, the UI acts as a calm, helpful guide. It moves away from the chaotic energy of typical notice boards toward a sophisticated, campus-integrated tool.

The visual style is **Modern Corporate with a Tactile Softness**. It utilizes a "Soft Minimalism" approach—prioritizing clarity and generous whitespace while using organic color tones to reduce the anxiety associated with losing property. The interface should feel reliable and official, yet approachable enough to encourage community participation.

**Key Brand Pillars:**
- **Clarity:** Every interaction should lead to a clear resolution.
- **Empathy:** Soft colors and rounded edges provide a sense of comfort.
- **Integrity:** Crisp typography and a structured grid establish authority and trust.

## Colors

The palette is inspired by natural campus environments—combining deep forest greens with soft limestone and morning-light creams.

- **Primary Teal (#174C4F):** Used for primary actions, navigation headers, and "Found" status indicators. It represents stability.
- **Secondary Coral (#F58A82):** Used sparingly for "Lost" status tags, alerts, and call-to-action highlights to create warmth and urgency without alarm.
- **Neutral Surface (#F7F9F8 / #F1F4F4):** The light green-tinted cream creates a low-glare background that is easier on the eyes than pure white, enhancing the "reassuring" brand quality.
- **Typography:** Dark charcoal is used for high legibility, while the secondary gray is reserved for metadata (e.g., date lost, location details).

## Typography

The typography uses **Manrope** for its geometric yet friendly character, ensuring that the system feels modern and professional. **Hanken Grotesk** is used for labels and utility text to provide a sharp, technical contrast for categorized data.

**Usage Guidelines:**
- **Display & Headlines:** Use Teal Primary for headlines to anchor the page.
- **Body Text:** Use Dark Charcoal for main content. Keep line lengths between 45-75 characters for optimal readability.
- **Labels:** Use for tags (e.g., "Category: Electronics") or small metadata. Use Secondary Gray for these elements to maintain hierarchy.

## Layout & Spacing

The system employs a **Fluid-Fixed hybrid grid**. On desktop, content is contained within a 1200px max-width 12-column grid to maintain a professional, organized structure. On mobile, it transitions to a single-column fluid layout with 16px side margins.

**Spacing Philosophy:**
- **Rhythm:** An 8px base unit ensures consistent vertical flow.
- **Card Grids:** Item listings (Lost/Found cards) should follow a 3-column grid on desktop, 2-column on tablet, and 1-column on mobile.
- **Sectioning:** Use large vertical padding (80px) between major landing page sections to reinforce the "Minimalist" aesthetic and give the content room to breathe.

## Elevation & Depth

To maintain a "Clean and Reassuring" feel, this design system avoids heavy shadows in favor of **Tonal Layering** and **Low-Contrast Outlines**.

- **Level 0 (Background):** Soft cream (#F7F9F8).
- **Level 1 (Cards/Inputs):** White or Light Sage (#F1F4F4) with a 1px border (#CBD3D5).
- **Level 2 (Interactive/Hover):** When a user interacts with a card, apply an "Ambient Shadow"—a very soft, diffused shadow (0px 4px 20px) with a subtle teal tint (rgba(23, 76, 79, 0.08)) to indicate lift without breaking the flat aesthetic.
- **Modals:** Use a heavy backdrop blur (12px) over the background to keep the user focused on the recovery process.

## Shapes

The shape language is defined by **Differential Corner Radii** to create a hierarchy of containment.

- **Small Components (Buttons, Inputs, Chips):** Use a `10px` radius. This provides a modern, friendly feel that is more approachable than sharp corners but more professional than full pills.
- **Large Containers (Cards, Modals, Feature Sections):** Use a `16px` (rounded-lg) radius. This larger curve creates a "soft frame" around item images and report details, making the system feel welcoming.
- **Search Bars:** May use a full pill shape to distinguish "Utility" from "Content."

## Components

### Buttons
- **Primary:** Teal background with White text. 10px radius. Heavy weight Manrope text.
- **Secondary:** Coral background (for "Lost" actions) or Outlined Teal (for secondary navigation).
- **Ghost:** No border, Teal text. Used for "Cancel" or "Go Back" actions.

### Cards (Item Listings)
- **Structure:** 16px radius, 1px border (#CBD3D5).
- **Top:** Aspect ratio 4:3 for item images. Use a placeholder icon in Sage if no photo is provided.
- **Bottom:** Padding of 16px. Title in Headline-md, location in Label-md with an icon.
- **Status Tag:** Small chips in the top-right corner using the Brand Secondary (Coral) for "Lost" and Brand Primary (Teal) for "Found."

### Input Fields
- **Style:** 1px border (#CBD3D5), 10px radius, 12px vertical padding. 
- **Focus State:** Border changes to Primary Teal with a 2px thickness.
- **Labels:** Always persistent above the field in Label-md.

### Chips & Tags
- Used for categories (e.g., "Electronics", "Pets", "Keys"). 
- Background: Light Sage (#F1F4F4), Text: Secondary Gray. 

### Status Timeline
- A vertical stepper used in the "My Claims" section to show the progress of a recovery (Reported -> Identified -> Returned). Use Primary Teal for completed steps and Light Gray for pending.