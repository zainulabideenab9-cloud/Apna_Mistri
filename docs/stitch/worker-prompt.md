Design a complete, polished **ANDROID MOBILE APP UI for the WORKER side of Apna Mistri**, a Lahore-based home-services marketplace. This is the worker app, not the customer app and not an admin website.

PLATFORM AND VISUAL DIRECTION
- Android phone UI, primarily 360 x 800 dp, responsive to common Android screen sizes.
- Practical, simple, readable and trustworthy design suitable for workers who may prefer straightforward language and low-complexity navigation.
- Use a clean light background, dark high-contrast text and teal/green primary actions. Use clear status colors consistently.
- Use Material Design 3-inspired components, large touch targets, readable typography, simple icons and consistent spacing.
- Keep screens realistic and straightforward to implement in Flutter.
- Use fictional worker details only. Do not include real names, phone numbers, CNICs or personal data.
- The entire worker-facing interface must use **Roman Urdu**, not Urdu script and not English-only labels. Keep technical terms familiar where needed.

PRODUCT SCOPE
Workers provide one or more of these services:
- Electrician
- Plumber
- AC Technician
- Motor Mechanic
- Carpenter
- Painter
- General Technician

CREATE A CONNECTED MULTI-SCREEN WORKER FLOW WITH THESE SCREENS:

1. Worker welcome / onboarding
   - Apna Mistri identity.
   - Short Roman Urdu explanation: “Apne ilaqay mein kaam hasil karein.”
   - Actions: “Naya account banayein” and “Login karein”.

2. Worker registration
   - Fields: naam, mobile number, CNIC (13 digits), password and confirm password.
   - Explain in Roman Urdu that CNIC is required for admin verification and is not shown to customers.
   - Clear inline validation for duplicate phone, invalid phone, invalid 13-digit CNIC and password errors.
   - Never display a real CNIC value in sample content.

3. Worker service/profile setup
   - Select service category and Lahore area.
   - Add short experience/skills description.
   - Show profile completion progress without making it look like verification is complete.

4. Pending verification screen
   - Prominent pending status.
   - Roman Urdu copy: “Aap ki registration admin ki tasdeeq ka intezar kar rahi hai.”
   - Explain: “Tasdeeq mukammal honay tak aap booking receive nahi kar sakte.”
   - Do not show Available toggle or accept-job controls in this state.

5. Rejected verification screen
   - Clear rejected status and a fictional admin reason.
   - Roman Urdu guidance to review details and contact support or resubmit only if the product policy supports resubmission.
   - Rejected workers must not receive or accept bookings.

6. Approved worker home dashboard
   - Greeting and worker profile summary.
   - Verification-approved indicator.
   - Large Available / Busy control with clear current state.
   - Today’s requests, active job and completed-job summary.
   - Roman Urdu labels and short helper text.
   - If there is an active job, show the worker as Busy and explain why.

7. New booking request
   - Clear alert/card for a new request.
   - Service, customer-selected area, job description, request time and permitted contact/visit details.
   - Show estimated price range only as an estimate, not a guaranteed worker payout.
   - Two large actions: “Booking qabool karein” and “Booking rad karein”.
   - Confirm decline if appropriate.

8. Accepted booking / active job
   - Booking status and service details.
   - Clear next step.
   - Busy status visibly locked while the active booking is in progress.
   - Do not allow accepting another booking while Busy.

9. Job completion
   - Clear “Kaam mukammal karein” action.
   - Confirmation dialog before marking completed.
   - Explain that the customer can rate the service after completion.

10. Booking history
    - Tabs or filters for new, active, completed and declined jobs.
    - Clear status labels in Roman Urdu.

11. Ratings and trust score
    - Show trust score from 0 to 100 with a simple explanation.
    - Show received customer ratings and completed-job count.
    - Explain that ratings and upheld complaints can affect the score.
    - Do not imply the worker can edit customer ratings.

12. Worker profile and subscription
    - Profile details, service category, area, experience and account status.
    - Show subscription status and expiry if available.
    - Do not imply payment processing exists unless it is explicitly implemented.

IMPORTANT ROMAN URDU COPY EXAMPLES
- “Aap ki registration tasdeeq ke liye bhej di gayi hai.”
- “Aap filhal booking receive nahi kar sakte.”
- “Kaam hasil karne ke liye Available karein.”
- “Nayi booking aayi hai.”
- “Booking qabool karein”
- “Booking rad karein”
- “Kaam mukammal karein”
- “Aap abhi Busy hain kyun ke aik booking chal rahi hai.”
- “Aap ka trust score”
- “Aap ki pichli bookings”

IMPORTANT UI STATES
Generate loading, empty, offline, validation-error, server-error, no-new-booking, pending-verification, rejected-verification, available, busy, booking-accepted, booking-declined and job-completed states.

NAVIGATION AND INTERACTION
- Use a simple bottom navigation such as Home, Bookings, Ratings and Profile.
- Make Available/Busy state highly visible.
- Hide or disable job acceptance until admin approval.
- Prevent a second booking action while the worker is Busy or has an active booking.
- Use confirmation dialogs for accept, decline and complete actions.
- Keep copy short, respectful and easy to understand in Roman Urdu.

OUTPUT
Generate a coherent connected set of Android worker screens, not a collage and not a web dashboard. Maintain consistent reusable components and visual patterns across all screens. Prioritize Roman Urdu usability, worker task clarity, privacy and implementation feasibility.