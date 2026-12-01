# App layer E: Reusable pieces (`lib/ui/aurora/`, `widgets.dart`, `common.dart`, `txn_row.dart`, `insights.dart`)

*Customer app, layer E of G. Generated numbers were measured on {{DATE}}.*

## In one sentence
The building blocks screens are made from: **glass cards, bank cards, charts, navigation, status chips, placeholders**, plus a few small **calculations** (greeting, balance line, weekly flow, "5 min ago").

## An everyday picture
A **box of Lego**. Screens do not invent their own buttons and cards; they pick named pieces from the box. That is why every screen looks related, and why a fix to one piece fixes it everywhere.

## Ramu, Somu and Hari
A box of Lego: Ramu's bank cards, the glass panels, the balance line that counts up, the little arrows in his statement. Every screen picks from the same box, so the app looks like one app.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 1 to 4 (you can see these pieces in action there).*

## Where it sits
```mermaid
flowchart TB
  Screens["Screens (layer D)"] --> W["widgets.dart: AppCard, StatusChip, Skeleton, EmptyState, Notice..."]
  Screens --> Au["aurora/: backdrop, glass, bank cards, charts, navigation"]
  Screens --> I["insights.dart: pure calculations, no widgets"]
  W --> Th["Theme (layer C)"]
  Au --> Th
```

## The numbers
{{STATS}}

## The files
{{FILES}}

## The Aurora pieces (`ui/aurora/`, re-exported by `aurora.dart`)
| File | Pieces | Notes |
|---|---|---|
| `backdrop.dart` | `AuroraBackground`, `AuroraScaffold`, `GlassCard` | the night (or pale) background with soft glows; the scaffold that wears it; **frosted glass** (`BackdropFilter` blur) |
| `cards.dart` | `AccountCardFace`, `CardChip`, `OrbAction` | the **bank card** (gradient, subtle arcs, chip, tap to open) and the round quick-action buttons |
| `charts.dart` | `CountUpText`, `Sparkline`, `FlowBars` | a number that **counts up** to its value; the smooth **balance line**; the **7-day in/out bars** (drawn with `CustomPaint`, no chart library) |
| `navigation.dart` | `NavEntry`, `FloatingNavBar`, `SideRail` | the floating pill bar (phones) and the icon rail (wide screens); keys `nav-<id>` for tests |
| `motion.dart` | `reduceMotion` | respects the device's "reduce motion" setting: no count-up or sliding if the person asked for less animation |

## The everyday widgets (`widgets.dart`)
| Widget | Use |
|---|---|
| `AppCard` | a card; **glass** by default, a gradient when you give it one |
| `StatusChip` | a small pill ("Frozen", "Closed") with a tone (`success`, `warning`, `danger`, `info`, `neutral`) |
| `IconBadge` | an icon in a soft coloured square |
| `Skeleton`, `AccountsSkeleton` | grey **shimmering placeholders** shown while loading |
| `EmptyState` | an icon, a sentence and a button for "nothing here yet" |
| `SectionHeader` | a title with a small subtitle |
| `Notice` | an inline message box (info, warning, danger) |
| `KeyValueRow` | "From: Everyday savings" style lines |
| `LogoMark`, `AvatarInitial` | the brand mark; a round avatar with the person's initial |
| `accountGradient(currency)` | a card colour per currency (white text on **every** one is tested for contrast) |

`common.dart` adds `showApiError` (turns any failure into a snackbar sentence), `Constrained` (centre content with a maximum width), `pagePadding` (gutters, and **112 px at the bottom on phones** so the last item scrolls above the floating bar), `supportedCurrencies`, and `confirmSignOut`.

`txn_row.dart`: **one line of a statement**: an arrow icon in a circle, the label ("Sent", "Money added"), a subtitle, and the amount (**green** for money in, plain for money out).

## The calculations (`insights.dart`): no widgets, easy to test
| Function | Gives | Example |
|---|---|---|
| `greeting(now)` | "Good morning / afternoon / evening / night" by the hour | 7 gives "Good morning" |
| `firstName(email)` | a friendly first name | `asha.rao@example.com` gives "Asha" |
| `balanceSeries(account, newestFirst)` | the **balance line**: balance after each recent transaction, oldest first, ending at today's balance (always at least two points) | |
| `weeklyFlow(txns, now)` | money **in** and **out** for each of the last 7 days, totals, and day letters | |
| `relativeTime(when, now)` | "just now", "5 min ago", "3 h ago", "Yesterday", "2 Apr" | |

Because they take plain values and return plain values, their tests are a few lines each.

## The types to know
{{TYPES}}

## Public functions
{{FUNCTIONS}}

## Tests
Widget tests are listed in [layer G](a7-tests.md) (`aurora_test.dart` covers `CountUpText`, the charts with flat or empty data, the floating bar, the palette and contrast; `theme_test.dart` covers chips, skeletons and empty states).

## How to change it
- **A new reusable piece:** put it in `widgets.dart` (generic) or `aurora/` (part of the Aurora look). Give it a plain-words comment, take colours from the theme, and add a small test.
- **A new calculation:** add it to `insights.dart` as a **pure function** (inputs in, value out) and test it directly.

## Common mistakes
- Animating without checking `reduceMotion`.
- Drawing a chart from raw data inside a screen. Do the maths in `insights.dart`, draw in `aurora/charts.dart`.
- Changing a shared widget without looking at where else it is used (search the name).

**Previous:** [Layer D](a4-screens.md) | **Next:** [App layers F and G](a6-startup.md)
