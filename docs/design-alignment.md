# Apna Mistri — Approved Figma Design Alignment (Chunk 15)

## Visual direction

The approved customer and worker references establish a premium home-services
marketplace style: teal/green surfaces, deep navy contrast, warm off-white
backgrounds, glass-like rounded cards, soft shadows, clear typography and
Higgsfield clay-style 3D illustrations. The existing `AppTheme` is unchanged.

| Theme token | Exact value | Application |
|---|---|---|
| Teal | `0xFF0F8B83` | Primary actions, highlights and service accents |
| Green | `0xFF35A879` | Positive states and availability |
| Deep navy | `0xFF142B45` | Contrast, headings and gradient depth |
| Warm off-white | `0xFFF7F5EF` | Main page/surface background |
| Existing card radius | `22` | Shared glassy card language |
| Image radius | `24` | Clipped 3D visual panels |

No theme constants or theme files are modified by this chunk.

## Approved frames mapped to app screens

### Customer flow — `customer-flow.png`

Mapped to `android_app/lib/features/customer/home_screen.dart`.

The screen keeps its existing greeting, area-selection chip/prompt, disabled
search placeholder, backend-loaded category tiles, retry/error/loading states,
and category-to-worker-results navigation. The customer-flow image is used as
the upper visual banner. The 3D category asset sheet is shown beside the
Services section to bring the illustrated service identities into the
customer discovery screen. Category tiles retain their backend category names
and existing widget keys.

The customer reference's visual language includes verified worker cards,
trust score `/100`, and PKR fair-price ranges; those data remain displayed by
the existing worker-results/profile/booking screens rather than being
fabricated on the home screen.

### Worker flow — `worker-flow.png`

Mapped to `android_app/lib/features/worker/worker_home_screen.dart` and
`android_app/lib/features/worker/pending_verification_screen.dart`.

Worker Home keeps the Roman Urdu greeting, **Meri Bookings** navigation,
availability toggle (`Available` / `Busy`), status text, trust score out of
100, error feedback and sign-out behavior. The worker-flow image is displayed
as the upper visual banner, while the existing controller continues to
perform availability updates and booking navigation.

The pending/rejected verification screen keeps the exact status headings
**Tasdeeq Jaari Hai** and **Tasdeeq Rad Ho Gayi**, existing explanatory copy
and sign-out action. The worker-flow visual appears above the verification
status.

The worker reference also illustrates daily earnings, incoming booking
actions, booking progress and customer stars. Those values/actions are not
invented in this chunk: the existing worker home only shows information
provided by its current controller and backend contract.

## Higgsfield 3D asset placement

Copy the approved PNG exports from `design/higgsfield/` into
`android_app/assets/images/` using these exact filenames:

| Asset | Used in |
|---|---|
| `customer-flow.png` | Customer Home upper visual |
| `worker-flow.png` | Worker Home and Pending/Rejected Verification upper visual |
| `3d-asset-sheet.png` | Customer Home service illustration panel; contains the seven SRS category characters: Electrician, Plumber, AC Technician, Motor Mechanic, Carpenter, Painter and General Technician |

All three assets are declared under `flutter.assets` in `pubspec.yaml`.
This ZIP contains the five requested source/configuration/documentation
files; the PNG binaries are copied separately from the design export folder.

## Missing-asset behavior

Every `Image.asset` in the updated screens has an `errorBuilder`. If a PNG is
missing or cannot be decoded, the image area remains clipped to a 24-pixel
rounded container and displays a teal/navy gradient with the text
**Apna Mistri**. Missing design exports therefore do not crash widget tests
or prevent the app screens from rendering.

## Preserved behavior

This chunk preserves:
- `HomeScreen`, `WorkerHomeScreen` and `PendingVerificationScreen`
  constructors and controller APIs.
- Customer category loading, fallback categories, retry/error states,
  selected-area prompt, area picker and worker-results navigation.
- Customer greeting, category names and test keys including
  `category_grid` and `area_prompt`.
- Worker greeting, `Meri Bookings`, availability toggle/controller calls,
  trust score display and sign-out behavior.
- Verification states, exact status headings and sign-out behavior.
- Existing app theme values and the seven-category SRS order.

Only the requested five files are included in this chunk.
