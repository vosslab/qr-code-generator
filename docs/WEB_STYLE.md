# Web style

> This file is vendored. Local changes can and will be overwritten by propagation.

## Modern by default

Target current stable releases of automatically updated browsers. Use modern platform features
directly. Skip legacy browser support, polyfills and parallel implementations for older releases.
A project that explicitly targets a pinned browser or embedded runtime can document that exception.

Consult [Modern Web Guidance](https://developer.chrome.com/docs/modern-web-guidance/get-started)
before changing HTML, CSS or browser JavaScript. Search by behavior and retrieve the relevant
guides. Apply the current-browser policy above. If guidance is unavailable, check the platform
specification and MDN. When current engines differ, keep essential tasks working with the
simplest native design. Optional visual effects can drop away.

## Compact by default

**Make empty space earn its place.** Excess padding pushes useful content off screen,
adds scrolling and pointer travel, and makes related items look unrelated. Keep the main
task, its controls and the information needed to act close together. Use space deliberately
to show grouping, establish emphasis and keep text readable.

Finish each layout review with a **compression pass**. Compare phone and short laptop
screenshots before and after the [CSS_STYLE.md](CSS_STYLE.md#check-the-spacing) spacing check.
Report how far down the page useful content and the first task control begin, how many
complete items fit and how much of the screen persistent navigation occupies. Follow
[PLAYWRIGHT_TEST_STYLE.md](PLAYWRIGHT_TEST_STYLE.md#measure-where-content-starts).

## Choose the simplest implementation

Work down this list only as far as the behavior requires.

1. **HTML** supplies meaning, controls and built-in interaction. Start a disclosure with
   `<details>` and `<summary>`.
2. **CSS** owns layout, presentation, responsive behavior and visual state. Style
   `details[open]` directly. Follow [CSS_STYLE.md](CSS_STYLE.md).
3. **Native browser APIs** handle imperative actions such as opening a modal with
   `showModal()` or observing when an item enters the viewport with `IntersectionObserver`.
4. **Application JavaScript or TypeScript** owns data, business rules and behavior the platform
   cannot express. For example, save a reader's disclosure preferences across visits.
5. **External dependencies** should solve a concrete remaining problem. Identify the missing
   capability before adding a package.

## Structure pages and controls

- Set the document language, a descriptive title and a device-width viewport that allows zoom.
  Use landmarks, a logical heading hierarchy and a skip link past repeated navigation.
- Use links with `href` for navigation, buttons for actions and `<details>` with `<summary>` for
  disclosures. Give every control an accessible name. Prefer visible labels and native semantics.
- Keep reading and keyboard order aligned in the DOM. Avoid positive `tabindex`. Keep focus
  visible and unobscured. Use an outline for custom `:focus-visible` styles.
- Open a named `<dialog>` with `showModal()`. Choose initial focus, provide a close button and
  verify Escape and focus return. Use `popover` and `popovertarget` for nonmodal popovers.
- Use a real form with a submit button, visible labels, appropriate input types and `autocomplete`
  tokens. Start with native constraints. Associate error text with its field, preserve entered
  values and validate submissions again on the server.
- Give informative images meaningful alt text and decorative images `alt=""`. Provide an
  equivalent text explanation for complex graphics and captions for videos with speech.
- Use padding or minimum dimensions to give standalone controls at least 24 by 24 CSS pixels.
  Leave room for labels to wrap and grow.

## Load content efficiently

- Put critical content and its image URLs in the initial HTML. Set image `width` and `height`
  to reserve space and use `srcset` and `sizes` for responsive sources. Lazy-load only offscreen
  images. Reserve `fetchpriority="high"` for the likely largest contentful image. Browsers
  that ignore the hint still discover the image in the markup.
- Use module scripts for application code. Defer optional work until needed. Measure slow
  interactions and move expensive computation off the main thread when it blocks input.
- Insert plain text with `textContent`. For untrusted rich HTML, use `setHTML()` where supported
  and load DOMPurify on demand elsewhere. Match allowed markup across both paths and test
  under the site's Trusted Types policy. Fall back to plain text if markup is optional.

## Verify the rendered result

Serve the built output locally over HTTP. Test keyboard operation and check names, states and
announcements with a screen reader. Pair these checks with an axe or Lighthouse audit. Verify
200% text resizing and reflow at 320 CSS pixels wide. Confine any necessary two-dimensional
scrolling to the relevant table or diagram. Check supported themes and reduced motion.
Use [PLAYWRIGHT_TEST_STYLE.md](PLAYWRIGHT_TEST_STYLE.md) for repeatable browser checks.
