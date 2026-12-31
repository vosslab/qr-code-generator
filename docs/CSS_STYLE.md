# CSS style

> This file is vendored. Local changes can and will be overwritten by propagation.

Follow [WEB_STYLE.md](WEB_STYLE.md) for the modern browser policy and implementation order.
Start with Modern Web Guidance. Look up the behavior you need before reaching for a script,
framework helper or older workaround.

## Design from the content

- Identify the primary action, reading order and information that must remain visible. Use
  type, spacing and contrast to make that hierarchy clear before adding decoration.
- Start with semantic HTML in a useful source order. Keep keyboard and reading order intact
  when arranging content visually.
- Inspect the existing stylesheet entry points, layer order, shared values and component rules.
  Fix the rule that owns a problem before adding overrides.

## Keep layouts compact

- Start with the smallest gap that makes relationships clear. Keep a label closer to its
  field than to the previous field. Leave more space between groups than within them.
- Let one rule own each gap. Use the parent's `gap` between siblings and padding at the
  group's outer edge. Check for default heading margins and nested wrappers that add the
  same space again. A list of related rows often needs only one padded container.
- Keep page headers, toolbars and sticky bars short. Let content determine section height.
  Reserve full-screen sections for tasks that use the space, such as an interactive map.
- Give tables, dashboards and work areas room to use the available width. Apply a readable
  line length to prose separately so a paragraph's width limit does not constrain a table.
- Keep controls near what they affect. For example, place a results count beside the filters
  and the first result just below them. Avoid spreading a few controls across a wide screen.
- Trim decorative padding before reducing text size, line height or hit areas. Preserve
  readable line lengths, visible focus rings and enough separation for accurate touch input.

## Check the spacing

Run a compression pass on the first screen and on the path to the main action.

1. Capture the initial phone and laptop views with realistic content. Record the measurements
   in [PLAYWRIGHT_TEST_STYLE.md](PLAYWRIGHT_TEST_STYLE.md#measure-where-content-starts).
2. Trace the space above the task through navigation, breadcrumbs, headings and introductions.
   Reduce oversized headings. Cut subtitles that repeat titles and instructions that restate
   obvious controls. Keep essential context, labels and error guidance.
3. Remove wrappers that add only a border and padding. Try aligned rows with one shared
   heading for comparable items. Keep cards where a clear boundary helps identify a unit.
4. Temporarily halve the largest repeated padding or gap. Walk through the task and move
   controls closer to their results where doing so saves scrolling or pointer travel.
5. Repeat the measurements and compare screenshots side by side at the same sizes. Check
   what now fits, whether groups remain distinct and whether the next action is easy to reach.

Keep the tighter version when it improves the task and preserves clarity. Restore space
where it prevents misclicks, separates groups or improves reading. Judge the result by
what people can see and do together, without imposing a page-wide whitespace percentage.

## Let layout respond

- Start with normal flow. Use flexbox for a row or column that distributes space, grid for
  aligned tracks and subgrid when children need to share their parent's tracks.
- Use intrinsic sizing, wrapping and logical properties such as `padding-inline` and
  `min-block-size`. Let content determine height. Use `minmax(0, 1fr)` when a flexible grid
  track needs to shrink below its contents' minimum width. Give long strings a wrapping rule.
- Use container queries for decisions about a component's available space. Set
  `container-type: inline-size` on a wrapper whose width comes from its surroundings and
  style its descendants. Choose the breakpoint where the content needs it.
- Reserve media queries for page-wide constraints and user preferences. Use `clamp()` for
  fluid spacing with meaningful limits. Check intermediate widths as well as the extremes.
- For a floating panel tied to a trigger, consider CSS anchor positioning and
  `position-try-fallbacks` before writing coordinate calculations. Check every viewport edge.
  Keep opening, dismissal and keyboard behavior with the native control.

## Style state directly

This option fits a sidebar or a full page. The wrapper controls the layout. The checkbox
supplies the state and remains visible and operable throughout.

```html
<div class="preferences">
  <label class="option">
    <input type="checkbox" name="summary">
    <span>Weekly summary</span>
    <span class="schedule">Delivered on Friday</span>
  </label>
</div>
```

```css
.preferences {
  container-type: inline-size;
}

.option {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 0.25rem 0.5rem;
  padding: 0.25rem 0.5rem;
  min-block-size: 1.5rem;
  border: 1px solid currentColor;
  overflow-wrap: anywhere;
}

.option:has(> input:checked) {
  border-inline-start-width: 0.5rem;
}

.schedule {
  grid-column: 2;
}

@container (inline-size >= 32rem) {
  .option {
    grid-template-columns: auto minmax(0, 1fr) minmax(0, 1fr);
  }

  .schedule {
    grid-column: 3;
  }
}
```

- Scope `:has()` to the nearest relevant component. Use `:focus-visible`, `:focus-within`,
  `:user-invalid`, `:popover-open` and `[open]` for states the browser already tracks.
- For application state, expose the meaningful state once and style it directly. A sortable
  table can style `th[aria-sort="ascending"]` when the application updates the sort order.
  Use ARIA only when its semantics apply.
- Try `field-sizing: content` for a growing textarea. Set minimum and maximum block sizes,
  allow scrolling at the limit and check the empty, filled and cleared states.

## Manage the cascade

- Keep selectors local. Use `:where()` for defaults with zero specificity. Nest shallowly
  when it makes a component's states easier to read.
- When several sources compete, declare their order once, for example
  `@layer reset, base, components, utilities;`. For normal author declarations, unlayered
  styles outrank layered styles. Check where existing and third-party rules land first.
- Use custom properties for repeated design choices. Define shared roles such as
  `--surface` and `--text` at the theme boundary. Keep component details close to their use.

## Set type and color

- Follow `docs/FONT_STYLE.md`. Let the browser set the root font size. Use `rem` for type,
  unitless line heights and flexible text containers. Check zoom and larger default fonts.
- Block font requests and inspect wrapping. `font-size-adjust: from-font` uses the first
  available face. Use a measured numeric ratio when matching a missing preferred face.
  See the [CSS Fonts specification](https://www.w3.org/TR/css-fonts-5/#font-size-adjust-prop).
- For a two-scheme page, declare `<meta name="color-scheme" content="light dark">` before
  stylesheets and set `color-scheme: light dark` on `:root`. Use `light-dark()` for paired
  color values and `prefers-color-scheme` for larger changes such as alternate artwork.
- Use `oklch()` to tune lightness, chroma and hue, or `color-mix()` for related shades.
  Measure the rendered pairs in each scheme. Follow the 5.5:1 text target in
  `docs/COLOR_CONTRAST_ACCESSIBILITY.md` and at least 3:1 for essential graphical cues and
  control boundaries against adjacent colors. Pair color with text or shape.
- Check forced colors. Keep visible borders and focus outlines when shadows and gradients
  disappear. Allow the browser to apply the reader's system colors.

## Make motion optional

- Use transitions for state changes and keyframes for sequences. Prefer transforms and opacity.
  Consider a scroll-driven animation for progress tied to scrolling and a view transition for
  continuity across views. Keep the content usable without the effect.
- Start with the static result. Enable optional effects inside
  `@media (prefers-reduced-motion: no-preference)`. When motion conveys necessary information,
  provide a gentler or static equivalent. Never require an animation event to complete an action.

## Verify the result

Serve the built page and compare narrow, intermediate and wide layouts. Put the same component
in different containers at one viewport width. Try empty, long and translated content. Test
keyboard focus, zoom, color schemes and reduced motion. Inspect computed styles for unexpected
sizes, overflow and cascade winners. Use [PLAYWRIGHT_TEST_STYLE.md](PLAYWRIGHT_TEST_STYLE.md)
for repeatable behavior checks and screenshots.
