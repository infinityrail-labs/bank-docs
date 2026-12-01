# App layer C: Look and feel (`lib/theme/`)

*Customer app, layer C of G. Generated numbers were measured on {{DATE}}.*

## In one sentence
The theme layer is the app's **style book**: named colours, sizes and shapes defined **once**, so every screen looks like it belongs to the same app, in light **and** dark.

## An everyday picture
A brand guidelines booklet. Nobody on the team writes "make this a purplish colour"; they write "use the **success** colour" and the booklet says what that is in light mode and in dark mode. Change the booklet and the whole app changes.

## Ramu, Somu and Hari
Ramu checks his balance at night. The app follows his phone and switches to dark, with every colour chosen so he can read it. One style book decides every colour, so the whole app changes together.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 1 to 4 (you can see these pieces in action there).*

## Where it sits
```mermaid
flowchart TB
  T["tokens.dart: palettes, spacing, radii, shadows, breakpoints, Aurora"] --> A["app_theme.dart: buildTheme(brightness), SemanticColors"]
  C["theme_controller.dart: light / dark / follow the phone, remembered"] --> M["main.dart: MaterialApp(theme, darkTheme, themeMode)"]
  A --> M
  M --> S["every screen: context.scheme, context.text, context.semantic"]
```

## The numbers
{{STATS}}

## The files
{{FILES}}

## `tokens.dart`: named values, no widgets
| Group | Meaning | Example |
|---|---|---|
| `Tw` | the **Tailwind CSS** palette shades the app uses (slate, indigo, violet, emerald, amber, rose) | `Tw.slate700` |
| `Sp` | the **4-point spacing scale** (`Sp.x4` = 16 pixels = Tailwind's `p-4`) | `Sp.x6` is 24 |
| `Rad` | corner roundness (`Rad.xl` = 12, `Rad.x2l` = 16) | |
| `Elev` | soft shadows (`sm`, `md`, `lg`) | |
| `Bp` | breakpoints: `Bp.md` = 768 and `Bp.lg` = 1024 pixels. The app switches layout at these widths. | wide screens get the icon rail and two-column Home |
| `Aurora` | the app's own identity: teal, violet and fuchsia glows, the night background, the signature gradient, and the money colours (`moneyIn`, `moneyOut`) | |
| `contrastRatio(a, b)` | the **WCAG contrast** between two colours: **4.5 or more** is "AA" for normal text | used by the tests |

## `app_theme.dart`: turning tokens into a Flutter theme
- **`buildTheme(Brightness)`** returns a complete `ThemeData` for light or dark: colour scheme, text sizes (Tailwind's scale, 12 to 30, with **tabular digits** so columns of money line up), and the look of every component (app bar, cards, buttons, text fields, dialogs, chips, snack bars, switches, segmented buttons).
- **`SemanticColors`**: colours by **meaning**, not by shade: `success`, `warning`, `danger`, `info` (each with a soft background version) and `mutedSoft`. Screens ask for "danger", not "rose".
- **Shortcuts** on `BuildContext`: `context.scheme` (the colour scheme), `context.text` (text styles) and `context.semantic` (meaning colours; it falls back by brightness, so a widget under a plain `MaterialApp` in a test still works).
- The app bar is **transparent with no border**, so the Aurora background shows through.

## `theme_controller.dart`: light, dark, or follow my phone
A `ChangeNotifier` holding a `ThemeMode` (`system`, `light`, `dark`). `load()` restores the saved choice; `set()` changes and **saves** it; `toggle(current)` flips light and dark with one tap (the sun/moon button). The choice survives restarts because it is written to the `SettingsStore` (layer B).

## Accessibility promise
**Every text and background colour pair, in both themes, and the white text on every account-card colour, is tested to reach at least 4.5:1 contrast** (see `test/theme_test.dart` and `test/aurora_test.dart`). If you add a colour, add it to those tests.

## The types to know
{{TYPES}}

## Public functions
{{FUNCTIONS}}

## Tests: the promises this layer keeps
(Theme behaviour is tested in `theme_test.dart`, listed with the tests in [layer G](a7-tests.md); the contrast tests there are the important ones.)

## How to change it
- **A new colour:** add it to `tokens.dart` with a name; if it carries meaning (success, warning...), add it to `SemanticColors` for **both** light and dark; add a contrast test.
- **Change the whole look:** change `Aurora` and `buildTheme`; screens use named widgets and meaning colours, so they follow.
- **A different spacing everywhere:** change the `Sp` values.

## Common mistakes
- Writing a literal `Color(0xFF...)` in a screen. Use a token or `context.semantic`.
- Choosing a colour that looks fine in light mode and is unreadable in dark.
- Forgetting that white text must reach 4.5:1 on every card colour.

**Previous:** [Layer B](a2-state.md) | **Next:** [App layer D: Screens](a4-screens.md)
