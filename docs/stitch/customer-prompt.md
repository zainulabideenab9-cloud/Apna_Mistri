Design a complete, polished ANDROID MOBILE APP UI for **Apna Mistri**, a Lahore-based home-services marketplace that connects customers with verified local service workers. This is the CUSTOMER app, not the worker app and not an admin website.

PLATFORM AND VISUAL DIRECTION
- Design for Android phones, primarily 360 x 800 dp, with responsive layouts for common Android screen sizes.
- Use a clean, modern, trustworthy Pakistani marketplace visual style.
- Use a warm off-white background, deep navy/charcoal text, and a confident teal/green primary action color. Use one restrained accent color for highlights.
- Use Material Design 3-inspired components, clear typography, accessible contrast, comfortable touch targets, consistent spacing, rounded cards and simple icons.
- The UI must feel practical and buildable in Flutter, not like a marketing landing page.
- Use realistic but fictional Lahore area names and fictional worker profiles. Do not include real phone numbers, CNICs, personal data, or real people's photos.
- Use PKR for price examples.
- Keep the entire design in English for the customer app, with simple, clear wording.

PRODUCT SCOPE
Customers can find and book verified workers in these seven categories:
1. Electrician
2. Plumber
3. AC Technician
4. Motor Mechanic
5. Carpenter
6. Painter
7. General Technician

CREATE A CONNECTED MULTI-SCREEN CUSTOMER BOOKING FLOW WITH THESE SCREENS:

1. Splash / onboarding
   - Apna Mistri name and simple home-services identity.
   - Short value proposition: find trusted local help.
   - Continue and sign-in actions.

2. Customer sign-up
   - Name, phone number, password and confirm password.
   - Clear inline validation and show/hide password.
   - Explain that phone number must be unique.
   - Do not ask customers for CNIC.

3. Customer sign-in
   - Phone and password.
   - Forgot password placeholder only if recovery is represented as a future feature; do not imply a working SMS service.

4. Customer home
   - Greeting, selected Lahore area and profile shortcut.
   - Search field.
   - Seven service-category cards with clear icons.
   - A compact “How it works” or trust explanation.
   - Do not overcrowd the screen.

5. Lahore area selection
   - Search/select area list.
   - Show area name and optional map/location illustration.
   - Include a clear manual selection route if location permission is denied.
   - Do not require continuous background location tracking.

6. Worker search results
   - Service category and selected area visible.
   - Worker cards show fictional name, service, area, distance, trust score, rating and availability.
   - Clearly indicate verified status.
   - Sort presentation should communicate nearby workers first and trust as a secondary signal.
   - Never show pending or rejected workers.
   - Do not show worker CNIC or private verification details.
   - Busy workers must not have an enabled booking action.

7. Worker profile
   - Fictional worker identity/avatar illustration.
   - Verified badge, service category, area, distance, trust score, rating and completed-job count.
   - Show available/busy state.
   - Provide a clear “View estimated price” or “Continue” action.
   - Do not display CNIC, private phone details or verification documents.

8. Fair price estimate
   - Show an estimated low-to-high price range in PKR.
   - Explain briefly that it is an estimate based on service and local survey data, not a guaranteed quote.
   - Include selected category and area.
   - Continue to booking details.

9. Booking details and confirmation
   - Service, selected worker, area, brief job description and preferred contact/visit details as appropriate.
   - Show the estimated price range.
   - Provide a clear review-before-submit state.
   - Keep the booking request flow to five steps or fewer from worker selection to request submission.

10. Booking request status
    - Pending, accepted or declined states.
    - Clear status timeline and next action.
    - If declined, provide a route back to available verified workers.

11. Active booking / booking details
    - Worker, service, current booking status and relevant job details.
    - Clear completion state when worker marks the job complete.

12. Rating and review
    - 1-to-5 star rating.
    - Optional short review.
    - Explain rating is available after job completion only.

13. Complaint submission and status
    - Select relevant booking, describe issue and submit.
    - Show open / under review / resolved status.
    - Avoid promising a resolution time.

14. Booking history and customer profile
    - Past and active bookings.
    - Profile details and sign-out.

IMPORTANT UI STATES
For the key screens, also generate empty, loading, offline, validation-error, server-error, no-worker-found, worker-busy, booking-declined and booking-success states. Use helpful, concise copy.

NAVIGATION AND INTERACTION
- Show a coherent Android navigation structure (bottom navigation where appropriate).
- Make the primary path obvious: Home → Category → Area/Workers → Worker Profile → Price Estimate → Booking Confirmation → Booking Status.
- Keep booking submission achievable in five steps or fewer after selecting a worker.
- Use consistent back navigation and confirmation dialogs for consequential actions.
- Make all buttons, tabs and cards visually distinct and suitable for later Flutter implementation.

OUTPUT
Generate a coherent set of connected Android app screens, not one collage and not a desktop dashboard. Keep reusable components visually consistent across screens. Prioritize usability, implementation feasibility and the SRS requirements over decorative effects.