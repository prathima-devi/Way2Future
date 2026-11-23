==========================================================
 WAY 2 FUTURE - CAREER GUIDANCE & INFORMATION PORTAL
==========================================================

This is a full application with two phases:

  ADMIN PHASE  - upload PDF notes, interview questions, companies,
                 job vacancies and career paths; read user questions
                 and reply to them; update the future paths users see.
  USER PHASE   - read notes, practise company-wise interview questions,
                 find a career path, browse companies and vacancies,
                 and ask any doubt to the admin and read the reply.

----------------------------------------------------------
1. REQUIREMENTS
----------------------------------------------------------
  * Python 3.9 or newer (no pip install needed - standard library only)
  * A modern web browser

----------------------------------------------------------
2. HOW TO RUN
----------------------------------------------------------
  Option A - double-click start.bat (Windows)

  Option B - from a terminal in this folder:

        python server.py

  Then open this address in your browser:

        http://localhost:8000

  Press Ctrl+C in the terminal to stop the server.

  To use a different port:

        python server.py        (or set W2F_PORT=8080)

----------------------------------------------------------
3. DEMO LOGINS
----------------------------------------------------------
  Administrator
      Email:    admin@way2future.com
      Password: admin123

  Normal user
      Email:    user@way2future.com
      Password: user123

  You can also create your own user account from the signup form. Enter your
  role (Student, Professor, POC, Working Professional, or any role you type)
  and your class / course / study level. These are saved on your account and
  can be edited any time from My Profile. They do NOT grant admin access -
  admin access is seeded by the server.

----------------------------------------------------------
4. WHAT THE ADMIN CAN DO
----------------------------------------------------------
  Log in and open the Admin Panel (the "Admin Panel" link appears in the
  sidebar only for admin accounts). From there you can:

   - PDF Notes       : upload a PDF containing key interview features.
                       Only .pdf files up to 10 MB are accepted.
                       Users can open the PDF from Interview Preparation.

   - Questions       : add an interview question with the company name,
                       category, answer/guidance and difficulty. Company,
                       category and difficulty are free text with helpful
                       suggestions - the admin can type any value. A new
                       company name is saved to the Companies list
                       automatically. Users see these in Interview
                       Preparation and can filter by company and category.

   - Companies       : add company name, industry, description,
                       headquarters and website.

   - Vacancies       : add a job under a company with location, job type,
                       experience, salary, description and requirements.
                       The company field is free text: type an existing
                       name or a brand-new one, which is added
                       automatically. Job type can also be any text.
                       Users see these on the Companies page.

   - Career Paths    : add, edit or remove the future paths shown to users.
                       Add guidance for ANY class or course (10th, PU,
                       Engineering, B.Com, Nursing, Diploma, etc.). Add a
                       stage, other names/aliases, target role, description
                       and step-by-step guidance. Aliases let users find the
                       path with short names such as "PU" or "B.Tech".
                       Set Stage to "Role guide" and put the role in the first
                       field to add exact guidance for Student, Professor,
                       POC, Working Professional or any other role.
                       Changes here appear immediately on the Career Path page.

   - User Doubts     : read every question sent by users, with the user's
                       name and email. Unanswered ones are listed first.
                       Type a reply and click "Send reply" - the user sees it
                       on the Ask Admin page. You can update a reply later or
                       delete a question.

  Every list has a Delete button. The dashboard shows content counts,
  including the number of pending user doubts.

----------------------------------------------------------
5. WHAT A USER CAN DO
----------------------------------------------------------
   - Home                : search, profile and search history. The "Ask the
                           admin" box sends a question straight to the admin.
                           On My Profile you can update your username, email,
                           password, role and class yourself. Admin access is
                           never changed from the profile form.

   - Interview Prep      : open admin-uploaded PDF notes, browse and filter
                           the question bank, and ask the admin any interview
                           doubt.

   - Career Path         : two simple questions - "What are you doing right
                           now?" (your role) and "Which skills or habits
                           interest you?" (technical skills like coding, data
                           analysis, design or testing; any other skill or
                           habit like communication, teaching, marketing,
                           accounting, nursing or leadership; or a subject,
                           course, stream or class). Several skills can be
                           typed with commas. The page matches both answers
                           against the paths your admin added - including the
                           skill words in their descriptions and steps - and
                           shows the next/future paths with their steps. It
                           also suggests companies to target and keeps a
                           collapsed "All available career paths" list. Unknown
                           skills get a clearly labelled general guide until
                           the admin adds exact content.

   - Companies           : browse companies, click "View roles & requirements"
                           to open one, and see every current vacancy with the
                           exact requirements needed to apply. A green Hiring
                           badge shows how many roles each company has open.

   - Ask Admin (Doubts)  : write any doubt or question in the comment box and
                           send it to the admin. The "My doubts" list shows
                           whether each question is awaiting a reply or has
                           been answered, together with the admin's reply and
                           the date. You can come back any time to check for
                           new replies.

----------------------------------------------------------
6. HOW THE DOUBT / REPLY SYSTEM WORKS
----------------------------------------------------------
   There is no chatbot in this application. Questions always go to a real
   person (the administrator), who replies when ready.

   User side:
     * The comment box is available on the Home page, Interview Preparation
       and the dedicated "Ask Admin" page.
     * POST /api/doubts          - submit a question (max 2000 characters)
     * GET  /api/doubts          - list only your own questions and replies

   Admin side:
     * GET  /api/admin/doubts              - all questions, unanswered first
     * POST /api/admin/doubts/<id>/reply   - send or update a reply
     * DELETE /api/admin/doubts/<id>       - remove a question

   A question starts as "Awaiting reply". After the admin answers it changes
   to "Answered" with the reply text, the admin's name and the reply date.

----------------------------------------------------------
7. PROJECT FILES
----------------------------------------------------------
  server.py                  Python backend API, SQLite DB, file uploads
  index.html                 Login and signup
  home.html                  User home / profile / history / ask admin
  interviewpreparation.html  User notes and question bank
  careerpath.html            User career path finder (two questions)
  doubts.html                Ask Admin - send doubts and read replies
  companies.html             User companies and vacancies
  admin.html                 Admin panel
  api.js                     Shared browser API + sidebar
  script.js                  Login/signup + home logic
  interview.js               Interview page logic
  careerpath.js              Career path logic
  doubts.js                  Shared ask-admin composer
  companies.js               Companies page logic
  admin.js                   Admin panel logic
  style.css                  All styles
  data/way2future.db         SQLite database (created automatically)
  uploads/                   Uploaded PDFs (created automatically)
  start.bat                  One-click launcher for Windows

----------------------------------------------------------
8. NOTES
----------------------------------------------------------
  * Data is stored in data/way2future.db. Back up this file to keep content.
  * Uploaded PDFs are stored in the uploads/ folder.
  * Passwords are salted and hashed with PBKDF2 (not stored as plain text).
  * Sessions use an HttpOnly cookie.
  * For a public deployment, change the seeded demo passwords and use HTTPS.
