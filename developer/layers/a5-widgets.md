# App layer E: Reusable pieces (`lib/ui/aurora/`, `widgets.dart`, `common.dart`, `txn_row.dart`, `insights.dart`)

*Customer app, layer E of G. Generated numbers were measured on 2026-12-02.*

## In one sentence
The building blocks screens are made from: **glass cards, bank cards, charts, navigation, status chips, placeholders**, plus a few small **calculations** (greeting, balance line, weekly flow, "5 min ago").

## An everyday picture
A **box of Lego**. Screens do not invent their own buttons and cards; they pick named pieces from the box. That is why every screen looks related, and why a fix to one piece fixes it everywhere.

## Ramu, Somu and Hari
A box of Lego: Ramu's bank cards, the glass panels, the balance line that counts up, the little arrows in his statement. Every screen picks from the same box, so the app looks like one app.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 1 to 4 (you can see these pieces in action there).*

## Where it sits
![Where it sits](../../diagrams/layer-a5-widgets-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Screens["Screens (layer D)"] --> W["widgets.dart: AppCard, StatusChip, Skeleton, EmptyState, Notice..."]
  Screens --> Au["aurora/: backdrop, glass, bank cards, charts, navigation"]
  Screens --> I["insights.dart: pure calculations, no widgets"]
  W --> Th["Theme (layer C)"]
  Au --> Th
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 10 |
| Lines in total | 1,391 |
| Lines of real code | 1,207 |
| Lines of comments (explanations) | 52 |
| Functions | 50 |
| Decisions: `if` | 20 |
| Decisions: `switch` blocks | 2 |
| Decisions: one-line `a ? b : c` | 45 |
| Loops (`for` + `while` + `loop`) | 10 |
| Hidden loops (`.map`, `.filter`, ...) | 6 |
| Types you can create | 33 |
| Automated tests | 0 |
| Deepest `{ }` nesting in any file | 3 |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `lib/ui/aurora/backdrop.dart` | 163 | 4 | 0 | 0 | 0 | The aurora backdrop, the scaffold that wears it, and frosted glass. |
| `lib/ui/aurora/cards.dart` | 194 | 7 | 0 | 1 | 0 | Bank-card faces and the round quick-action buttons. |
| `lib/ui/aurora/charts.dart` | 197 | 9 | 1 | 3 | 0 | Number count-up, the balance line, and the weekly in/out bars. |
| `lib/ui/aurora/motion.dart` | 8 | 1 | 0 | 0 | 0 | Whether the person asked the device for less animation. |
| `lib/ui/aurora/navigation.dart` | 218 | 3 | 0 | 2 | 0 | The floating pill bar (phones) and the icon rail (wide screens). |
| `lib/ui/aurora.dart` | 10 | 0 | 0 | 0 | 0 | The Aurora look: night backdrop, frosted glass, bank cards, charts and |
| `lib/ui/common.dart` | 78 | 4 | 1 | 0 | 0 | Small helpers every screen shares: error pop-ups, page spacing, the sign-out question. |
| `lib/ui/insights.dart` | 118 | 6 | 13 | 3 | 0 | Small pure functions that turn statements into what the Home screen shows. No widgets, so they are easy to test. |
| `lib/ui/txn_row.dart` | 56 | 1 | 0 | 0 | 0 | One line in a list of transactions: an icon, what happened, when, and the amount. |
| `lib/ui/widgets.dart` | 349 | 15 | 5 | 1 | 0 | Reusable pieces in the Tailwind / Material UI style. Screens are assembled from these, so a design change |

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
**`lib/ui/aurora/backdrop.dart`**

- `class AuroraBackground`: The base colour and the three glows behind every screen.
- `class AuroraScaffold`: A scaffold sitting on the aurora (transparent app bar, no page colour of its own).
- `class GlassCard`: Frosted glass: a blurred, translucent panel with a bright hairline edge, like the surface of a lit window.

**`lib/ui/aurora/cards.dart`**

- `class AccountCardFace`: The face of an account, drawn like a bank card: a glossy gradient, a chip, soft arcs and a masked number.
- `class CardChip`: The little gold-style chip on a bank card.
- `class OrbAction`: A round glass button with a label under it (the quick actions on Home).

**`lib/ui/aurora/charts.dart`**

- `class CountUpText`: A balance that counts up to its value, then counts smoothly to each new value.
- `class Sparkline`: A smooth balance line with a glowing end point.
- `class FlowBars`: Seven small bars, money in beside money out, one pair per day.

**`lib/ui/aurora/navigation.dart`**

- `class NavEntry`: One entry of the floating navigation.
- `class FloatingNavBar`: The phone navigation: a floating glass pill.
- `class SideRail`: The wide-screen navigation: a slim glass rail with the logo on top and the person at the bottom.

**`lib/ui/common.dart`**

- `class Constrained`: A page body that stays readable on a wide desktop or web window.

**`lib/ui/insights.dart`**

- `class Flow`: Money in and out for each of the last [days] days (the last entry is today), in whole currency units.

**`lib/ui/txn_row.dart`**

- `class TxnRow`: One line of a statement or the activity feed: a tinted arrow, what happened, and the amount.

**`lib/ui/widgets.dart`**

- `enum Tone`
- `class AppCard`: The standard panel.
- `class StatusChip`: A small coloured pill, like a Material UI `Chip` (size small, tonal).
- `class IconBadge`: A round tinted icon, used in lists (arrow up for money out, arrow down for money in).
- `class Skeleton`: Grey placeholder blocks that pulse while content loads (Material UI `Skeleton`).
- `class AccountsSkeleton`: What shows in place of the account cards while they load.
- `class EmptyState`: A friendly "nothing here yet" panel with an optional button.
- `class SectionHeader`
- `class Notice`: A banner for something the person should know (a frozen account) or an error.
- `class KeyValueRow`: A label and a value on one line, for receipts and settings.
- `class LogoMark`: The brand mark: a rounded square with the bank icon.
- `class AvatarInitial`: First letter of an email in a coloured circle.


## Public functions
**`lib/ui/aurora/backdrop.dart`**

- `Widget blob(Color color, double size, double opacity)`

**`lib/ui/aurora/charts.dart`**

- `Offset at(int i)`
- `void bar(double x, double value, Color color)`

**`lib/ui/aurora/motion.dart`**

- `bool reduceMotion(BuildContext context)`

**`lib/ui/common.dart`**

- `void showApiError(BuildContext context, Object error)`: Show an error from the bank in a way that fits the situation.
- `EdgeInsets pagePadding(BuildContext context)`: Padding around scrolling page content, with the same gutters as Tailwind's `p-4 md:p-6`.
- `Future<void> confirmSignOut(BuildContext context)`: Ask, then sign out.

**`lib/ui/insights.dart`**

- `String greeting(DateTime now)`: "Good morning" ...
- `String firstName(String? email)`: "asha.rao@example.com" -> "Asha".
- `List<double> balanceSeries(Account account, List<Txn> newestFirst, {int points = 24})`: The balance line: balance after each recent transaction, oldest first, ending at today's balance.
- `Flow weeklyFlow(List<Txn> txns, DateTime now, {int days = 7, int digits = 2})`
- `String relativeTime(DateTime when, DateTime now)`: "just now", "5 min ago", "3 h ago", "Yesterday", or "12 Nov".

**`lib/ui/widgets.dart`**

- `LinearGradient accountGradient(String currency)`: A card colour per currency, so accounts are recognisable at a glance.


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
