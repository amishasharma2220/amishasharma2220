# Hi, I'm Amisha

Final year B.Tech CSE student at Manipal University Jaipur. I build full stack web and mobile apps, AI features that answer from real data, and I do ML research on medical imaging.

## Currently working on

- **MYRROR**: a fashion shopping assistant that suggests outfits based on a user's profile, occasion, budget and wardrobe. React, TypeScript, FastAPI, PostgreSQL, Gemini.
- **ATG-DeiT**: research on detecting Alzheimer's disease from brain MRI (lead author). Adds attention guided token pruning to DeiT. 97.84% accuracy and 100% recall on Moderate Dementia on OASIS-1 (86,437 slices), compared against nine baselines including VGG-16 and ResNet-152.

## Projects

### [CampusConnect](https://github.com/amishasharma2220/CampusConnect2)

Event platform for Manipal University Jaipur, with a web app, an Android app and an AI assistant on one backend.

React, TypeScript, React Native (Expo), FastAPI, PostgreSQL, SQLAlchemy, Alembic, Gemini, Docker, GitHub Actions, Razorpay, Sentry. Deployed on Vercel, Render and Neon.

- Three roles: student, club admin, university admin. Everyone signs up as a student; higher roles are only granted, never self selected
- 22 table PostgreSQL schema with 82 real MUJ clubs across 5 faculties. Covers event proposals and approvals, registrations, attendance, certificates and budgets
- **Ask CampusConnect**, an AI assistant built with Gemini function calling. It can only call four read only tools (events, clubs, a student's own registrations), so it answers from live data, never sees another student's data, and only gets approved events
- **QR check-in**: every registration gets a QR ticket; organisers scan it with the phone camera at the door and the attendance count updates live
- Razorpay payments for club membership. The server creates the order from the fee stored in the database and verifies the signature before granting membership
- React Native mobile app on the same API, distributed as an Android APK
- 131 pytest tests (90% coverage) against a real PostgreSQL database, plus lint, type and migration checks on every push. Production deploys only if all of them pass
- Alembic migrations, set up on the live database without losing data
- Request ID logging, Sentry, health checks, rate limiting, CORS allowlist and security headers

[Live](https://campus-connect2-alpha.vercel.app/) · [Android APK](https://expo.dev/accounts/amisha2220/projects/campusconnect/builds/446d32ca-aa6d-4cb5-b35b-7e9c6195d9ed) · [API docs](https://campusconnect-api-p6ql.onrender.com/api/docs)

### [MisconceptMap](https://github.com/amishasharma2220/misconceptmap-mern)

CS practice platform that tells you **why** you got a question wrong, not just the right answer.

React (Vite), Node.js, Express, MongoDB, Mongoose, Zod, JWT, Jest, Supertest.

- Every wrong option is tagged with a named misconception, so a wrong answer shows the exact wrong belief behind it, then the worked solution
- 3 subjects (Databases, DSA, Operating Systems), 60 concepts, 57 questions and 82 named misconceptions, with MCQ, MSQ and numeric question types
- Bayesian Knowledge Tracing updates mastery of each concept after every answer; concepts unlock when their prerequisites reach 60% mastery
- Picks the next question adaptively: concepts with an active misconception first, then your weakest unlocked concept
- Grading happens on the server and answers are stripped from questions before they reach the browser
- 47 automated tests with Jest and Supertest

### [HEATSHIELD](https://github.com/amishasharma2220/HEATSHIELD_ManipalUniversityJaipur)

A digital twin that forecasts dangerous heat strain 24 hours ahead for older patients on heart and diabetes medicines. Built for the Happiest Health Digital Twin Challenge 2026 (team of 2).

Python, NumPy, XGBoost, scikit-learn, Streamlit, Plotly, HL7 FHIR.

- Beta blockers keep heart rate low even when the body is overheating, so heart rate based estimates miss it. The twin learns each patient's own heat response from wearable data with a particle filter
- On 240 synthetic patients with real 2024 heatwave weather, it cut core temperature error for beta blocked patients from 1.03 °C (published 2013 method) to 0.21 °C
- Predicted next day events with AUROC 0.96 vs 0.94 for XGBoost, with half the false alarms
- Error stayed between 0.20 and 0.22 °C when the drug assumptions were changed by 50% or up to 47% of wearable data was missing
- Streamlit dashboard with a 24 hour forecast, what if scenarios, live replay, Hindi and English family alerts and FHIR export
- All patient data is synthetic, so this shows the method works in simulation, not clinical accuracy

[Live](https://amishasharma2220-heatshield-manipaluniversi-appdashboard-il5ao4.streamlit.app/) (first load can take a few minutes)

### [FlavorLens](https://github.com/amishasharma2220/FlavorLens)

Scores Bangalore localities on how good an opening they are for a new restaurant, by cuisine.

Python, Pandas, PostgreSQL, Streamlit, Plotly, Groq (Llama 3.1).

- Opportunity score made of four weighted components, calculated in SQL
- Localities with too little data get a low confidence score instead of filled in values
- The LLM only explains the scores. It doesn't calculate anything

[Live](https://flavorlens-4uyeebubdu4u674bz8rtro.streamlit.app/)

### [Kulfiwala](https://github.com/amishasharma2220/Kulfiwala)

Kulfi ordering app: browse 18 flavours, add to cart, check out with a saved address, then track and review orders.

React (Vite), TypeScript, Tailwind CSS, Node.js, Express, MongoDB Atlas.

- JWT login with bcrypt hashed passwords
- Cart saved across refreshes and synced across browser tabs
- Server side pricing: the browser sends only product IDs and quantities, and the API calculates the total from MongoDB, so prices can't be tampered with
- Multiple saved addresses with a default, order history and one review per order, enforced on the server
- Payments are simulated (portfolio project)

[Live](https://kulfiwala-seven.vercel.app/)

## Tech

- **Languages:** C++, C, Python, Java, JavaScript, TypeScript, SQL
- **Frontend and mobile:** React, React Native (Expo), Vite, Tailwind CSS, shadcn/ui
- **Backend:** FastAPI, Node.js, Express
- **Databases:** PostgreSQL, MongoDB, SQLAlchemy, Mongoose, Alembic
- **AI and ML:** PyTorch, scikit-learn, XGBoost, Vision Transformers, Gemini API (function calling), Groq
- **Data:** Pandas, NumPy, Plotly, Streamlit, Power BI
- **Testing and DevOps:** Pytest, Jest, Supertest, Docker, GitHub Actions, Sentry, Vercel, Render, Neon, EAS Build

## Education

B.Tech, Computer Science and Engineering (IoT and Intelligent Systems), Manipal University Jaipur
CGPA 8.23 · Dean's Award for the highest GPA in the program in Semester 6 (9.95) · Dean's List in Semesters 4, 5 and 6 (9.10, 9.24, 9.95)

## Contact

[Portfolio](https://amishasharma2220.github.io/) · [LinkedIn](https://www.linkedin.com/in/amishasharma2220/) · [LeetCode](https://leetcode.com/u/amishasharma2220/) · [Email](mailto:amishasharma2220@gmail.com)
