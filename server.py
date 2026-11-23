# -*- coding: utf-8 -*-
"""
WAY 2 FUTURE - Application Server
=================================
Open source, Python standard library only (Python 3.9+). No pip install needed.

Provides:
  - User & admin authentication (cookie sessions, hashed passwords)
  - Admin uploads: interview PDF notes, interview questions, companies,
    job vacancies and career paths
  - User views: notes, question bank, companies/vacancies, career path finder
  - Static hosting for the existing front-end pages

Run:  python server.py     then open http://localhost:8000
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from email.parser import BytesParser
from email import policy
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request
import urllib.error
from urllib.parse import parse_qs, urlencode, urlparse

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
DB_PATH = os.path.join(DATA_DIR, "way2future.db")

SESSION_COOKIE = "w2f_session"
SESSION_DAYS = 7
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB PDFs

ADMIN_EMAIL = "admin@way2future.com"
ADMIN_PASSWORD = "admin123"
DEMO_EMAIL = "user@way2future.com"
DEMO_PASSWORD = "user123"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user',
    profile_role  TEXT,
    career_field  TEXT,
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token      TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL,
    expires_at REAL NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS notes (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    title          TEXT NOT NULL,
    description    TEXT,
    filename       TEXT NOT NULL,
    stored_name    TEXT NOT NULL,
    uploaded_by    INTEGER,
    created_at     TEXT NOT NULL,
    FOREIGN KEY (uploaded_by) REFERENCES users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS questions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company     TEXT NOT NULL,
    category    TEXT NOT NULL,
    question    TEXT NOT NULL,
    answer      TEXT,
    difficulty  TEXT,
    uploaded_by INTEGER,
    created_at  TEXT NOT NULL,
    FOREIGN KEY (uploaded_by) REFERENCES users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS companies (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    industry    TEXT,
    description TEXT,
    website     TEXT,
    location    TEXT,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id   INTEGER NOT NULL,
    title        TEXT NOT NULL,
    location     TEXT,
    job_type     TEXT,
    experience   TEXT,
    salary       TEXT,
    description  TEXT,
    requirements TEXT,
    posted_on    TEXT NOT NULL,
    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS paths (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    field       TEXT NOT NULL,
    level       TEXT,
    aliases     TEXT,
    keywords    TEXT,
    role        TEXT,
    title       TEXT NOT NULL,
    description TEXT,
    steps       TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS doubts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    question    TEXT NOT NULL,
    admin_reply TEXT,
    status      TEXT NOT NULL DEFAULT 'pending',
    replied_by  INTEGER,
    created_at  TEXT NOT NULL,
    replied_at  TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (replied_by) REFERENCES users(id) ON DELETE SET NULL
);
"""

DEFAULT_PATHS = [
    {
        "field": "Computer Science / IT",
        "role": "Software Developer",
        "title": "Software Developer Path",
        "description": "For students studying CSE, IT, Software Engineering or related fields.",
        "steps": [
            {"title": "Strengthen your fundamentals", "detail": "Data structures, algorithms, DBMS, OS and computer networks. Practise problems weekly."},
            {"title": "Learn one programming language well", "detail": "Python, Java or C++ — learn syntax, then build small projects and read others' code."},
            {"title": "Build 2-3 portfolio projects", "detail": "A web app, an API and one database-backed project. Write a clear README for each."},
            {"title": "Learn tools companies use", "detail": "Git, GitHub, basic Linux, SQL, REST APIs and an IDE. Understand debugging and testing."},
            {"title": "Prepare for placements", "detail": "Aptitude, coding rounds, core CS concepts and HR questions. Practise timed mock tests."},
            {"title": "Apply as a fresher / intern", "detail": "Start with internships or associate roles, then grow toward full-stack, backend, data or DevOps."}
        ]
    },
    {
        "field": "Electronics / ECE",
        "role": "Hardware / Embedded Engineer",
        "title": "Electronics & Embedded Systems Path",
        "description": "For ECE, EEE and instrumentation students.",
        "steps": [
            {"title": "Core subjects", "detail": "Digital electronics, circuits, signals & systems, microcontrollers and communication basics."},
            {"title": "Hands-on practice", "detail": "Work with Arduino / STM32, sensors, breadboards and a multimeter. Keep a project log."},
            {"title": "Learn tooling", "detail": "KiCad or Altium for PCB, C for embedded, basic Python for scripting and data analysis."},
            {"title": "Build projects", "detail": "An IoT dashboard, a sensor-based system or a small robotics project with documented results."},
            {"title": "Choose a direction", "detail": "Embedded software, VLSI, hardware design, testing, or switch to software with added coding practice."},
            {"title": "Apply for roles", "detail": "Look for graduate engineer trainee, embedded intern, test engineer or support engineer openings."}
        ]
    },
    {
        "field": "Commerce / Business",
        "role": "Finance / Analyst",
        "title": "Commerce & Finance Path",
        "description": "For B.Com, MBA, economics and finance students.",
        "steps": [
            {"title": "Build the base", "detail": "Accounting, finance, economics, statistics and business communication."},
            {"title": "Learn spreadsheet & analysis tools", "detail": "Excel/Google Sheets, basic SQL, Power BI or Tableau, and financial modelling."},
            {"title": "Pick a specialisation", "detail": "Accounting, auditing, investment banking, financial analysis, marketing or operations."},
            {"title": "Add certifications", "detail": "Depending on your goal: CA/CMA, CFA Level 1, digital marketing or a data analytics course."},
            {"title": "Get practical exposure", "detail": "Internships, live projects, stock market simulations or volunteer for a business role."},
            {"title": "Apply for entry roles", "detail": "Financial analyst, accounts executive, business development, marketing or operations trainee."}
        ]
    },
    {
        "field": "Mechanical / Civil",
        "role": "Design / Production Engineer",
        "title": "Core Engineering Path",
        "description": "For mechanical, civil, production and allied engineering students.",
        "steps": [
            {"title": "Revise core concepts", "detail": "Mechanics, thermodynamics, manufacturing processes, strength of materials and drawing."},
            {"title": "Learn design tools", "detail": "AutoCAD, SolidWorks or CATIA for mechanical; STAAD/Revit for civil. Practise with real drawings."},
            {"title": "Understand the shop floor", "detail": "Learn about machining, tolerances, quality, safety and basic project/site management."},
            {"title": "Do an internship", "detail": "A workshop, construction site, manufacturing plant or design studio exposure is very valuable."},
            {"title": "Prepare for interviews", "detail": "Technical questions from core subjects, aptitude, and clear communication of your projects."},
            {"title": "Start your career", "detail": "Graduate trainee, design engineer, production engineer, site engineer or quality engineer roles."}
        ]
    },
    {
        "field": "Arts / Humanities / Other",
        "role": "Content / Operations / Teaching",
        "title": "Arts & Humanities Path",
        "description": "For arts, humanities, social science and interdisciplinary students.",
        "steps": [
            {"title": "Identify transferable skills", "detail": "Writing, research, communication, analysis, empathy and organisation are valued in many roles."},
            {"title": "Build a skill set", "detail": "Choose one practical skill: content writing, data analysis, design, digital marketing, or a language."},
            {"title": "Create proof of work", "detail": "A portfolio of articles, research summaries, designs, or volunteer project reports."},
            {"title": "Explore sectors", "detail": "Education, content, media, NGOs, government, operations, HR, publishing and social impact."},
            {"title": "Gain experience", "detail": "Volunteering, internships, teaching assistant roles or freelance work build credible evidence."},
            {"title": "Apply broadly", "detail": "Content executive, HR executive, operations coordinator, teaching or research assistant roles."}
        ]
    }
]

# Extra guidance for common study levels. Older databases get these added on
# the next start without deleting anything an administrator has created.
EXTRA_DEFAULT_PATHS = [
    {
        "field": "10th / Class X",
        "role": "Choose a stream after Class 10",
        "title": "After 10th: Choose the Right Stream",
        "description": "For students in or after Class 10 / SSLC who are deciding what to study next.",
        "steps": [
            {"title": "Know your interests and strengths", "detail": "Note which subjects you enjoy and where you score well. Be honest about whether you like practical work, theory, people, numbers or creativity."},
            {"title": "Explore the main streams", "detail": "Science (with or without Maths), Commerce, Arts/Humanities, Diploma/ITI and vocational courses. Learn what each stream leads to."},
            {"title": "Research real courses and careers", "detail": "Look at syllabi, college options, fees, duration and job roles. Talk to seniors, teachers or a career counsellor."},
            {"title": "Check eligibility and entrance exams", "detail": "Some streams need specific subjects or entrance tests. Prepare a basic maths, reasoning and general awareness routine if needed."},
            {"title": "Build useful habits now", "detail": "Improve reading, writing, communication, basic computer skills and time management. These help in every stream."},
            {"title": "Make a shortlist and decide", "detail": "Compare 3-4 options with your family and teachers, then choose a stream that keeps future options open."}
        ]
    },
    {
        "field": "PU / 12th / Class XII",
        "role": "Choose a course after PU",
        "title": "After PU/12th: Choose a Course",
        "description": "For PU, PUC, Class 12, HSC or intermediate students planning the next step.",
        "steps": [
            {"title": "Review your stream and marks", "detail": "Your subjects and scores decide eligibility for many courses. List your strongest topics and realistic score ranges."},
            {"title": "Shortlist degree and diploma options", "detail": "Engineering, BCA, B.Sc, B.Com, BA, BBA, nursing, pharmacy, law, design, hotel management and skill-based diplomas are some options."},
            {"title": "Understand exams and admissions", "detail": "Check entrance exams, application dates, counselling rounds, fees and cut-offs for the colleges you like."},
            {"title": "Test the career outcomes", "detail": "For each course, find 3 job roles, typical salaries, higher-study options and whether the field interests you for 3-4 years."},
            {"title": "Gain a small advantage", "detail": "Learn basic coding, spreadsheets, communication or a relevant tool. Do a short course or volunteer activity to confirm your interest."},
            {"title": "Apply in time and keep backups", "detail": "Apply to several suitable options, keep documents ready, and do not depend on a single college or course."}
        ]
    },
    {
        "field": "Engineering / B.Tech / B.E.",
        "role": "Engineering graduate",
        "title": "Engineering Career Path",
        "description": "General roadmap for B.Tech, B.E. and other undergraduate engineering courses.",
        "steps": [
            {"title": "Master the core subjects", "detail": "Focus on maths, programming, data structures, electronics or core branch subjects depending on your engineering stream."},
            {"title": "Choose a direction", "detail": "Software, hardware, core engineering, data, testing, consulting, higher studies or government roles. Explore each with real job descriptions."},
            {"title": "Practise with projects", "detail": "Build at least two substantial projects, document your role, and publish them on GitHub, a portfolio or a college record."},
            {"title": "Learn employability skills", "detail": "Aptitude, reasoning, communication, resume writing, group discussions and mock interviews matter in placements."},
            {"title": "Get exposure", "detail": "Internships, workshops, competitions, open-source contributions or industrial visits help you understand real work."},
            {"title": "Apply strategically", "detail": "Start with internships, graduate trainee or associate roles. Choose roles that build transferable skills, not just a brand name."}
        ]
    }
]

# Guidance for the role a user enters at sign-up. These are ordinary paths with
# the stage "Role guide", so an administrator can edit or add more in exactly
# the same Admin Panel > Career Paths screen.
ROLE_GUIDE_PATHS = [
    {
        "field": "Student",
        "level": "Role guide",
        "aliases": "student, school student, college student, learner, pupil, studying",
        "keywords": "class, stream, course, future, next step",
        "role": "Student",
        "title": "Student Roadmap: What Comes Next",
        "description": "A student's route depends on the class or course they are in. Use this with your study level to see the next move.",
        "steps": [
            {"title": "Start from your current class", "detail": "Write down your class or course. In Class 10 the decision is a stream; after PU it is a degree or diploma; in a degree it is a job, higher study or exam."},
            {"title": "See the immediate next stage", "detail": "After 10th: Science, Commerce, Arts, Diploma or ITI. After PU/12th: Engineering, BCA, B.Com, nursing, pharmacy, law, design or a skill course."},
            {"title": "Look two steps ahead", "detail": "For every course, find the job roles it leads to, the entrance exams, fees, duration and the salary range. Ask what the course gives you after graduation."},
            {"title": "Test the interest before committing", "detail": "Talk to seniors and teachers, watch a day in the life of the role, and try a short course or project in the subject."},
            {"title": "Build simple advantages early", "detail": "Reading, writing, communication, basic computers, maths and time management help in every stream you choose."},
            {"title": "Review the plan each year", "detail": "Compare what you expected with what you are actually enjoying, then adjust the next step with your family and teachers."}
        ]
    },
    {
        "field": "Professor / Faculty / POC",
        "level": "Role guide",
        "aliases": "professor, prof, poc, point of contact, teacher, faculty, lecturer, assistant professor, associate professor, coordinator, educationist",
        "keywords": "teaching, research, publications, PhD, department, academic growth",
        "role": "Professor / Faculty",
        "title": "Professor / Faculty Growth Path",
        "description": "For professors, teachers, faculty members and POCs who want to know what the next few years can look like.",
        "steps": [
            {"title": "Strengthen the current role", "detail": "Master your subject, improve teaching outcomes, mentor students and document the impact of your work."},
            {"title": "After 2-4 years: build academic proof", "detail": "Publish papers or case studies, present at conferences, guide student projects and attend faculty development programmes."},
            {"title": "Move toward Senior / Associate Professor", "detail": "Work toward a PhD where required, build a research record, apply for grants and take up curriculum or accreditation responsibilities."},
            {"title": "Grow into Professor or Head of Department", "detail": "Lead a subject area, manage teams, shape the syllabus, build industry ties and represent the institution at external forums."},
            {"title": "Beyond: Dean, research head or consulting", "detail": "Senior academic roles include dean, research head, centre head, policy work, consulting and industry collaboration."},
            {"title": "Stay current", "detail": "Follow new teaching tools, AI in education and industry trends so your classes stay relevant to what students will face."}
        ]
    },
    {
        "field": "Working Professional",
        "level": "Role guide",
        "aliases": "professional, working professional, employee, industry professional, office worker, it professional, job holder",
        "keywords": "promotion, upskill, switch, management, leadership",
        "role": "Working Professional",
        "title": "Working Professional Growth Path",
        "description": "For anyone already working who wants a clear next move.",
        "steps": [
            {"title": "Audit where you are", "detail": "List what you do well, what drains you, and which parts of your current role have real growth."},
            {"title": "Choose a direction", "detail": "Go deeper in your specialisation, move into management, switch domains, or prepare for higher studies or a business of your own."},
            {"title": "Learn the skills for that direction", "detail": "Pick two or three skills that appear in job descriptions for the role you want and study them with a fixed weekly schedule."},
            {"title": "Create visible proof", "detail": "Own a project, publish what you learn, earn a relevant certification, or show measurable results at work."},
            {"title": "Use people and feedback", "detail": "Find a mentor, ask for honest feedback, and learn from someone who has already made the move."},
            {"title": "Plan the next step", "detail": "Aim for a promotion, an internal role change, a switch to another company, or higher study with a 6-12 month timeline."}
        ]
    },
    {
        "field": "Engineering Graduate",
        "level": "Role guide",
        "aliases": "engineering graduate, btech graduate, be graduate, fresher engineer, graduate engineer, engineer, after engineering",
        "keywords": "placement, companies, interview, software, core, higher studies, what next",
        "role": "Engineering graduate",
        "title": "After Engineering: What Next?",
        "description": "A practical roadmap after B.Tech / B.E., including the kinds of companies and roles graduates can target.",
        "steps": [
            {"title": "Pick a direction", "detail": "Software development, data, testing, cybersecurity, core engineering, consulting, government roles, higher studies or entrepreneurship."},
            {"title": "Build proof of skill", "detail": "Complete two solid projects, an internship or a live assignment. Document what you built and the decisions behind it."},
            {"title": "Prepare for placements", "detail": "Revise core subjects, aptitude, coding or design basics, then practise resumes, group discussions and mock interviews."},
            {"title": "Target the right companies", "detail": "Apply to IT services such as TCS, Infosys, Wipro and HCL; product and startup teams; core engineering firms; and banks or government roles that match your branch. Check this portal's Companies page for current openings and exact requirements."},
            {"title": "Apply in waves", "detail": "Keep a tracker of applications, deadlines and interview feedback. Apply early and do not depend on a single company or exam."},
            {"title": "Choose the first role well", "detail": "Prefer a role that builds transferable skills and gives feedback, over a brand name alone. Revisit the plan after 12 months."}
        ]
    },
    {
        "field": "Any other role",
        "level": "Role guide",
        "aliases": "other, custom role, anything else",
        "keywords": "general role growth",
        "role": "Explore options",
        "title": "Growth Path for Your Role",
        "description": "A general framework for any role. Your administrator can add an exact guide for your role in Admin Panel > Career Paths.",
        "steps": [
            {"title": "Understand your current role", "detail": "Write down the main tasks, skills and results connected to your role today."},
            {"title": "Find the next roles", "detail": "Search for two or three roles that people with your background commonly move into, and read real job descriptions."},
            {"title": "Learn what those roles need", "detail": "Compare the skills you have with the skills those roles ask for, then choose two to build first."},
            {"title": "Create proof", "detail": "Take a course, do a project, volunteer, or produce measurable results you can show to an employer."},
            {"title": "Learn from people", "detail": "Speak to someone already doing the next role and ask how they got there and what they would do differently."},
            {"title": "Set a 6-12 month goal", "detail": "Choose one concrete next step with a date, and review your progress every few months."}
        ]
    }
]

# Aliases make matching work when a user types a short form such as "PU",
# "10th" or "B.Tech" instead of the full field name.
DEFAULT_PATH_META = {
    "Computer Science / IT": {
        "level": "Degree / Undergraduate",
        "aliases": "cse, cs, it, information technology, computer engineering, software engineering, computer science engineering",
        "keywords": "programming, software, developer, coding"
    },
    "Electronics / ECE": {
        "level": "Degree / Undergraduate",
        "aliases": "ece, electronics, electrical, eee, embedded, vlsi, instrumentation, communication engineering",
        "keywords": "circuits, hardware, microcontrollers, iot"
    },
    "Commerce / Business": {
        "level": "Degree / Undergraduate",
        "aliases": "bcom, b com, commerce, business, finance, accounting, economics, mba, bba",
        "keywords": "accounts, finance, marketing, analyst"
    },
    "Mechanical / Civil": {
        "level": "Degree / Undergraduate",
        "aliases": "mechanical, civil, production, automobile, construction, core engineering, manufacturing",
        "keywords": "design, site engineer, production, quality"
    },
    "Arts / Humanities / Other": {
        "level": "Degree / Undergraduate",
        "aliases": "arts, humanities, social science, ba, b a, history, political science, literature, sociology",
        "keywords": "teaching, content, writing, operations"
    },
    "10th / Class X": {
        "level": "School",
        "aliases": "10th, tenth, class 10, class x, sslc, secondary school, high school, matriculation, after 10",
        "keywords": "stream selection, higher secondary, school"
    },
    "PU / 12th / Class XII": {
        "level": "Pre-university / Higher secondary",
        "aliases": "pu, puc, 12th, twelfth, class 12, class xii, hsc, intermediate, pre university, plus two, after 12",
        "keywords": "course selection, higher studies, college"
    },
    "Engineering / B.Tech / B.E.": {
        "level": "Degree / Undergraduate",
        "aliases": "engineering, engineer, btech, b tech, b.e, be, b eng, undergraduate engineering",
        "keywords": "technical, placement, graduate engineer"
    }
}

SAMPLE_COMPANIES = [
    {
        "name": "Infosys",
        "industry": "Information Technology",
        "description": "Indian multinational IT services and consulting company working with global clients in banking, retail, healthcare and more.",
        "website": "https://www.infosys.com",
        "location": "Bengaluru, India",
        "jobs": [
            {
                "title": "Systems Engineer (Fresher)",
                "location": "Bengaluru / Hyderabad",
                "job_type": "Full-time",
                "experience": "0 - 1 year",
                "salary": "As per company policy",
                "description": "Work in software development and support teams for client projects after completing the company training programme.",
                "requirements": "B.E./B.Tech or M.Tech with 60% or above. Strong fundamentals in programming, DBMS and networking. Good communication skills. Willingness to work in shifts."
            }
        ]
    },
    {
        "name": "TCS",
        "industry": "Information Technology",
        "description": "Tata Consultancy Services is a global IT services, consulting and business solutions organisation.",
        "website": "https://www.tcs.com",
        "location": "Mumbai, India",
        "jobs": [
            {
                "title": "Assistant Systems Engineer",
                "location": "Pan India",
                "job_type": "Full-time",
                "experience": "0 - 1 year",
                "salary": "As per company policy",
                "description": "Join client projects across industries after the initial training and certification phase.",
                "requirements": "Graduate in engineering or related discipline. Good aptitude and communication skills. Basic programming and analytical ability."
            }
        ]
    }
]

SAMPLE_QUESTIONS = [
    ("Infosys", "hr", "Tell me about yourself.", "Use a 60-90 second present-past-future structure: what you are studying, one relevant project, and why this role interests you.", "Easy"),
    ("Infosys", "technical", "What is the difference between SQL and NoSQL databases?", "SQL databases are relational with fixed schemas and joins. NoSQL databases are more flexible and scale differently; give one example of each.", "Medium"),
    ("TCS", "hr", "Why do you want to join TCS?", "Mention the scale of client work, the training programme and one specific thing about the role that matches your skills.", "Easy"),
    ("TCS", "behavioral", "Describe a time you worked in a team.", "Use STAR: Situation, Task, Action, Result. Make clear what you personally did and what the team achieved.", "Medium")
]


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def db():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def ensure_columns(conn, table, columns):
    """Add columns to older databases without losing existing content."""
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(%s)" % table)}
    for name, definition in columns:
        if name not in existing:
            conn.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, name, definition))


def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
    return "%s$%s" % (salt.hex(), digest.hex())


def verify_password(password, stored):
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 120000
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except Exception:
        return False


def ensure_company(conn, name, industry="", description="", location="", website=""):
    """Return a company id, adding the company if the admin typed a new name."""
    name = (name or "").strip()
    if not name:
        return None
    row = conn.execute(
        "SELECT id FROM companies WHERE LOWER(name) = LOWER(?)", (name,)
    ).fetchone()
    if row:
        return row["id"]
    cursor = conn.execute(
        "INSERT INTO companies (name,industry,description,website,location,created_at) "
        "VALUES (?,?,?,?,?,?)",
        (name, (industry or "").strip(), (description or "").strip(),
         (website or "").strip(), (location or "").strip(),
         time.strftime("%Y-%m-%d %H:%M:%S")),
    )
    return cursor.lastrowid


def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    conn = db()
    conn.executescript(SCHEMA)
    # The old chatbot and its stored answers are no longer part of the app.
    conn.execute("DROP TABLE IF EXISTS chat_entries")
    ensure_columns(conn, "users", [("profile_role", "TEXT")])
    ensure_columns(conn, "paths", [
        ("level", "TEXT"), ("aliases", "TEXT"), ("keywords", "TEXT")
    ])
    now = time.strftime("%Y-%m-%d %H:%M:%S")

    if not conn.execute("SELECT 1 FROM users WHERE email=?", (ADMIN_EMAIL,)).fetchone():
        conn.execute(
            "INSERT INTO users (username,email,password_hash,role,profile_role,created_at) VALUES (?,?,?,?,?,?)",
            ("Administrator", ADMIN_EMAIL, hash_password(ADMIN_PASSWORD), "admin", "Administrator", now),
        )
    if not conn.execute("SELECT 1 FROM users WHERE email=?", (DEMO_EMAIL,)).fetchone():
        conn.execute(
            "INSERT INTO users (username,email,password_hash,role,profile_role,career_field,created_at) VALUES (?,?,?,?,?,?,?)",
            ("Demo User", DEMO_EMAIL, hash_password(DEMO_PASSWORD), "user", "Student", "Computer Science / IT", now),
        )
    # Older accounts keep their access role; give them a usable profile role.
    conn.execute("UPDATE users SET profile_role='Administrator' WHERE role='admin' AND (profile_role IS NULL OR TRIM(profile_role)='')")
    conn.execute("UPDATE users SET profile_role='Student' WHERE role='user' AND (profile_role IS NULL OR TRIM(profile_role)='')")

    # Seed any missing built-in paths. This keeps older databases up to date
    # while preserving paths and edits already added by the administrator.
    for p in DEFAULT_PATHS + EXTRA_DEFAULT_PATHS + ROLE_GUIDE_PATHS:
        exists = conn.execute(
            "SELECT 1 FROM paths WHERE LOWER(field)=LOWER(?) OR LOWER(title)=LOWER(?)",
            (p["field"], p["title"]),
        ).fetchone()
        if exists:
            continue
        meta = DEFAULT_PATH_META.get(p["field"], {})
        conn.execute(
            "INSERT INTO paths (field,level,aliases,keywords,role,title,description,steps,created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (p["field"], p.get("level", meta.get("level", "")),
             p.get("aliases", meta.get("aliases", "")),
             p.get("keywords", meta.get("keywords", "")), p["role"], p["title"],
             p["description"], json.dumps(p["steps"], ensure_ascii=False), now),
        )

    if conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0] == 0:
        for c in SAMPLE_COMPANIES:
            cur = conn.execute(
                "INSERT INTO companies (name,industry,description,website,location,created_at) VALUES (?,?,?,?,?,?)",
                (c["name"], c["industry"], c["description"], c["website"], c["location"], now),
            )
            for j in c["jobs"]:
                conn.execute(
                    "INSERT INTO jobs (company_id,title,location,job_type,experience,salary,description,requirements,posted_on) "
                    "VALUES (?,?,?,?,?,?,?,?,?)",
                    (cur.lastrowid, j["title"], j["location"], j["job_type"], j["experience"],
                     j["salary"], j["description"], j["requirements"], now),
                )

    if conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == 0:
        for company, category, question, answer, difficulty in SAMPLE_QUESTIONS:
            conn.execute(
                "INSERT INTO questions (company,category,question,answer,difficulty,created_at) VALUES (?,?,?,?,?,?)",
                (company, category, question, answer, difficulty, now),
            )

    conn.commit()
    conn.close()


def public_user(row):
    if not row:
        return None
    return {k: row[k] for k in ("id", "username", "email", "role", "profile_role",
                                "career_field", "created_at")}


def path_to_dict(row):
    data = dict(row)
    try:
        data["steps"] = json.loads(data["steps"])
    except Exception:
        data["steps"] = []
    return data


# ---------------------------------------------------------------------------
# CAREER PATH MATCHING
# The second Career Path answer is an interest: a technical skill, any other
# skill, a habit, a subject or a class. Study levels and course names are
# matched against field/level/aliases; skills are matched against the keywords
# and the step-by-step guidance the administrator has written for each path.
# ---------------------------------------------------------------------------
def normalize_path_text(value):
    value = (value or "").lower().replace("&", " and ")
    value = re.sub(r"[^\w\s]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def alias_values(value):
    if not value:
        return []
    return [normalize_path_text(part) for part in re.split(r"[,;\n]+", value) if part.strip()]


PATH_SYNONYMS = [
    ["10th", "tenth", "class 10", "class x", "sslc", "secondary school",
     "high school", "matriculation", "after 10"],
    ["pu", "puc", "12th", "twelfth", "class 12", "class xii", "hsc",
     "intermediate", "pre university", "plus two", "after 12"],
    ["engineering", "btech", "b tech", "be", "b e", "b eng",
     "undergraduate engineering"],
    ["computer science", "cse", "cs", "it", "information technology",
     "software engineering", "computer engineering", "bca", "mca"],
    ["electronics", "ece", "electronics and communication", "embedded", "vlsi", "eee"],
    ["commerce", "bcom", "b com", "business", "finance", "accounting", "economics", "mba"],
    ["mechanical", "civil", "production", "automobile", "construction", "core engineering"],
    ["arts", "humanities", "social science", "ba", "history", "political science", "literature"],
    ["diploma", "iti", "vocational", "certificate course"],
    ["nursing"], ["pharmacy"], ["law"], ["design"], ["hotel management"]
]

# These words are too general to prove a match on their own. They still work
# inside a full alias such as "class 10", but must not link unrelated paths.
PATH_IGNORE_TOKENS = {
    "class", "course", "study", "level", "after", "school", "higher",
    "secondary", "degree", "general", "guide", "undergraduate"
}

# Skills and habits the user may type instead of a subject. These expand to
# related words so "coding", "programming" or "software" all reach the same
# administrator-added path, even on older databases with no keywords saved.
SKILL_SYNONYMS = [
    ["coding", "code", "programming", "software", "developer", "web development", "app development"],
    ["data", "analytics", "data analysis", "data science", "machine learning", "statistics", "excel", "spreadsheets"],
    ["design", "creative", "drawing", "ui", "ux", "graphic design", "photoshop", "figma", "autocad"],
    ["electronics", "circuits", "hardware", "embedded", "iot", "microcontrollers", "vlsi"],
    ["testing", "quality", "debugging", "troubleshooting"],
    ["communication", "speaking", "writing", "content", "presentation", "public speaking"],
    ["teaching", "mentoring", "training", "tutoring", "faculty", "lecturing"],
    ["marketing", "sales", "promotion", "branding", "social media", "digital marketing"],
    ["accounting", "accounts", "finance", "bookkeeping", "audit", "banking"],
    ["nursing", "healthcare", "patient care", "care giving", "caregiving", "medicine"],
    ["leadership", "management", "team leading", "supervision", "organising"],
    ["research", "analysis", "investigation", "reading"],
    ["sports", "fitness", "athletics", "games"],
    ["music", "singing", "instrument", "painting", "art"]
]


def looks_like_skill(text):
    """True when the interest answer names a skill or habit, not a course."""
    base = normalize_path_text(text)
    if not base:
        return False
    for group in SKILL_SYNONYMS:
        for phrase in group:
            if (phrase == base or
                    (len(phrase) > 3 and phrase in base) or
                    (len(base) > 3 and base in phrase)):
                return True
    return False


def expand_path_query(text):
    base = normalize_path_text(text)
    phrases = [base] if base else []
    for group in PATH_SYNONYMS + SKILL_SYNONYMS:
        for phrase in group:
            close = (phrase == base or
                     (len(phrase) > 2 and phrase in base) or
                     (len(base) > 2 and base in phrase))
            if close:
                phrases.extend(group)
                break
    return list(dict.fromkeys(phrase for phrase in phrases if phrase))


def step_search_text(steps):
    """Flatten admin-written steps so skills mentioned there can be matched."""
    parts = []
    for step in (steps or []):
        if isinstance(step, dict):
            parts.append(str(step.get("title") or "") + " " + str(step.get("detail") or ""))
        else:
            parts.append(str(step))
    return " ".join(parts)


def path_search_score(item, field, role):
    query_parts = expand_path_query((field or "") + " " + (role or ""))
    if not query_parts:
        return 0

    field_norm = normalize_path_text(item.get("field"))
    level_norm = normalize_path_text(item.get("level"))
    title_norm = normalize_path_text(item.get("title"))
    role_norm = normalize_path_text(item.get("role"))
    aliases = alias_values(item.get("aliases"))
    all_text = normalize_path_text(" ".join(
        str(item.get(key) or "") for key in
        ("field", "level", "aliases", "keywords", "role", "title", "description")
    ) + " " + step_search_text(item.get("steps")))
    all_tokens = set(all_text.split())

    score = 0
    for phrase in query_parts:
        if phrase == field_norm or phrase == level_norm or phrase in aliases:
            score += 15
        elif len(phrase) > 2 and phrase in all_text:
            score += 6
        for token in phrase.split():
            if token in PATH_IGNORE_TOKENS:
                continue
            if (len(token) > 2 or token.isdigit()) and token in all_tokens:
                score += 2

    wanted_role = normalize_path_text(role)
    if wanted_role and (wanted_role in role_norm or wanted_role in title_norm):
        score += 4
    if "general course" in title_norm:
        score -= 3
    return score


def generated_path(study, role):
    """A useful, clearly labelled guide when no admin path exists yet."""
    subject = re.sub(r"\s+", " ", (study or role or "your course")).strip()
    short = subject[:70]
    return {
        "id": 0,
        "field": subject,
        "level": "General guide",
        "aliases": "",
        "keywords": "",
        "role": role or "Explore options",
        "title": "Getting started with " + short,
        "description": ("There is no administrator-added path for '%s' yet. This is a practical "
                        "starting framework. Ask your administrator to add the exact syllabus, "
                        "careers and steps for this course to get a detailed answer." % subject),
        "steps": [
            {"title": "Understand the course", "detail": "Find the full syllabus, duration, eligibility, entrance exams, fees and subjects for %s." % subject},
            {"title": "Find the career options", "detail": "Look for job roles, higher-study options, government exams and internships connected to %s." % subject},
            {"title": "Build relevant skills", "detail": "Choose 2-3 skills used in this field - communication, computers, maths, lab work, writing or a practical tool - and practise weekly."},
            {"title": "Talk to real people", "detail": "Speak to students, teachers or professionals in %s. Ask what they wish they had known earlier." % subject},
            {"title": "Create proof of interest", "detail": "Do a short course, project, volunteer activity or internship so your choice is based on experience, not just a name."},
            {"title": "Ask for exact guidance", "detail": "Request your administrator to add a dedicated career path for %s in Admin Panel > Career Paths." % subject}
        ],
        "source": "generated"
    }


def role_guide_score(item, role):
    """Score a path as the answer for a person in a particular role."""
    wanted = normalize_path_text(role)
    if not wanted:
        return 0
    field = normalize_path_text(item.get("field"))
    title = normalize_path_text(item.get("title"))
    role_text = normalize_path_text(item.get("role"))
    keywords = normalize_path_text(item.get("keywords"))
    level = normalize_path_text(item.get("level"))

    score = 0
    if wanted == field or wanted == role_text:
        score += 20
    for alias in alias_values(item.get("aliases")):
        if (alias == wanted or
                (len(wanted) > 2 and alias in wanted) or
                (len(alias) > 2 and wanted in alias)):
            score += 12
            break
    for phrase in (field, title, role_text, keywords):
        if phrase and (phrase == wanted or (len(phrase) > 2 and phrase in wanted)):
            score += 6
    if level == "role guide":
        score += 4
    if "any other role" in field:
        score -= 6
    return score


def generated_role_guide(role, study):
    """A clearly labelled guide when no exact role path exists yet."""
    subject = re.sub(r"\s+", " ", (role or "your role")).strip()
    context = (" in " + study.strip()) if study else ""
    short = subject[:70]
    return {
        "id": 0,
        "field": subject,
        "level": "Role guide - General",
        "aliases": "",
        "keywords": "",
        "role": subject,
        "title": "Growth guide for " + short,
        "description": ("There is no administrator-added path for the role '%s'%s yet. "
                        "Use this framework to plan your next steps, and ask your administrator "
                        "to add the exact topics and stages for this role." % (subject, context)),
        "steps": [
            {"title": "Map your current role", "detail": "List the main tasks, skills and results connected to being %s%s." % (subject, context)},
            {"title": "Find the next roles", "detail": "Look up two or three roles that people with this background commonly move into, and read real job descriptions."},
            {"title": "Learn what those roles need", "detail": "Compare your current skills with those job descriptions and pick two skills to build first."},
            {"title": "Create visible proof", "detail": "Do a project, course, certification or measurable piece of work that shows you can do the next role."},
            {"title": "Talk to someone who made the move", "detail": "Ask how they progressed, what they learned and what they would do differently."},
            {"title": "Set a 6-12 month goal", "detail": "Choose one concrete next step with a date, then review it every few months."}
        ],
        "source": "generated"
    }


def relevant_companies(companies, role, study, paths):
    """Pick companies whose work or openings fit the user's role and field."""
    query_tokens = set()
    for value in [role, study] + [str(p.get("keywords") or "") for p in paths]:
        query_tokens.update(
            token for token in normalize_path_text(value).split()
            if len(token) > 2 and token not in PATH_IGNORE_TOKENS
        )

    scored = []
    for company in companies:
        text = normalize_path_text(" ".join(
            str(company.get(key) or "") for key in ("name", "industry", "description")
        ) + " " + " ".join(str(job.get("title") or "") for job in company.get("jobs", [])))
        tokens = set(text.split())
        points = len(query_tokens & tokens)
        if company.get("jobs"):
            points += 1
        scored.append((points, company))
    scored.sort(key=lambda pair: pair[0], reverse=True)

    result = []
    for points, company in scored[:4]:
        result.append({
            "id": company.get("id"),
            "name": company.get("name"),
            "industry": company.get("industry"),
            "location": company.get("location"),
            "jobs": [{
                "title": job.get("title"),
                "location": job.get("location"),
                "experience": job.get("experience"),
                "job_type": job.get("job_type")
            } for job in company.get("jobs", [])[:4]]
        })
    return result


def role_guide_payload(role, study, all_paths, companies):
    """Combine role guidance, study-level paths and target companies."""
    role = (role or "").strip()
    study = (study or "").strip()

    best_role_path = None
    best_role_score = 0
    for item in all_paths:
        points = role_guide_score(item, role)
        if points > best_role_score:
            best_role_path, best_role_score = item, points

    study_matches = []
    if study:
        for item in all_paths:
            points = path_search_score(item, study, "")
            if points >= 6:
                study_matches.append((points, item))
        study_matches.sort(key=lambda pair: pair[0], reverse=True)

    paths = []
    for points, item in study_matches:
        if len(paths) >= 3:
            break
        paths.append(item)
    if best_role_path and best_role_score >= 8 and best_role_path not in paths:
        paths.append(best_role_path)

    if not paths:
        paths = [generated_role_guide(role, study)] if role else (
            [generated_path(study, "")] if study else []
        )

    if role and study:
        interest_word = "interested in" if looks_like_skill(study) else "studying"
        headline = "%s %s %s — here is your route" % (role, interest_word, study)
    elif role:
        headline = "%s — your next steps" % role
    elif study:
        headline = "Interested in %s — here is your route" % study
    else:
        headline = ""

    return {
        "role": role,
        "study": study,
        "interest": study,
        "headline": headline,
        "matched": any(p.get("source") != "generated" for p in paths),
        "paths": paths,
        "topics": [p.get("title") for p in paths if p.get("title")],
        "companies": relevant_companies(companies, role, study, paths)
    }


def is_role_guide(item):
    """True for generic role guides, not for course or study-level paths."""
    return "role guide" in normalize_path_text(item.get("level"))


def is_personal_career_question(lowered):
    """A question that is asking what the logged-in person should do next."""
    if not re.search(r"\b(my|me|mine|myself|i)\b", lowered):
        return False
    return any(word in lowered for word in (
        "career", "path", "next", "future", "role", "stream", "course",
        "suggest", "recommend", "suit", "study", "class", "company", "job"
    ))


def has_course_signal(tokens, path_items):
    """Detect a real course/class question so role guides do not hijack it."""
    course_words = set()
    for item in path_items:
        if is_role_guide(item):
            continue
        for value in (item.get("field"), item.get("aliases"),
                      item.get("keywords"), item.get("level")):
            course_words.update(re.findall(r"[a-z0-9]+", normalize_path_text(value)))
    course_words -= PATH_IGNORE_TOKENS
    course_words -= {
        "guide", "path", "career", "role", "target", "next", "step",
        "general", "student", "faculty", "professional", "graduate",
        "any", "other", "based", "information", "portal"
    }
    return bool(set(tokens) & course_words)


def role_guide_for_user(user, role=None, study=None):
    """Load the same guidance the Career Path page shows for this account."""
    role = (role if role is not None else (user.get("profile_role") or "")).strip()
    study = (study if study is not None else (user.get("career_field") or "")).strip()
    conn = db()
    try:
        path_rows = conn.execute(
            "SELECT * FROM paths ORDER BY COALESCE(level, ''), field, id"
        ).fetchall()
        company_rows = conn.execute("SELECT * FROM companies ORDER BY name").fetchall()
        companies = []
        for row in company_rows:
            item = dict(row)
            jobs = conn.execute(
                "SELECT * FROM jobs WHERE company_id=? ORDER BY posted_on DESC, id DESC",
                (row["id"],),
            ).fetchall()
            item["jobs"] = [dict(job) for job in jobs]
            companies.append(item)
    finally:
        conn.close()
    return role_guide_payload(role, study, [path_to_dict(row) for row in path_rows], companies)


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------
class Way2FutureHandler(BaseHTTPRequestHandler):
    server_version = "Way2Future/1.0"

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))

    # ---------- low-level response helpers ----------
    def _send(self, status, body=b"", content_type="application/json; charset=utf-8", headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def json_response(self, payload, status=200, headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8", headers)

    def ok(self, payload, status=200, headers=None):
        self.json_response({"ok": True, "data": payload}, status, headers)

    def fail(self, message, status=400, headers=None):
        self.json_response({"ok": False, "error": message}, status, headers)

    # ---------- request helpers ----------
    def cookie_value(self, name):
        raw = self.headers.get("Cookie", "")
        try:
            jar = SimpleCookie()
            jar.load(raw)
            return jar[name].value if name in jar else None
        except Exception:
            return None

    def current_user(self):
        token = self.cookie_value(SESSION_COOKIE)
        if not token:
            return None
        conn = db()
        row = conn.execute(
            "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id "
            "WHERE s.token = ? AND s.expires_at > ?",
            (token, time.time()),
        ).fetchone()
        conn.close()
        return dict(row) if row else None

    def require_user(self):
        user = self.current_user()
        if not user:
            self.fail("Please log in to continue.", 401)
            return None
        return user

    def require_admin(self):
        user = self.require_user()
        if not user:
            return None
        if user["role"] != "admin":
            self.fail("Admin access required.", 403)
            return None
        return user

    def read_body(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return b""
        if length <= 0:
            return b""
        if length > MAX_UPLOAD_BYTES + 1024 * 1024:
            return b""
        return self.rfile.read(length)

    def read_json(self):
        raw = self.read_body()
        if not raw:
            return {}
        try:
            value = json.loads(raw.decode("utf-8"))
            return value if isinstance(value, dict) else {}
        except Exception:
            return {}

    def read_multipart(self):
        content_type = self.headers.get("Content-Type", "")
        if "multipart/form-data" not in content_type:
            return {}, {}
        raw = self.read_body()
        if not raw:
            return {}, {}
        try:
            header = ("Content-Type: " + content_type + "\r\nMIME-Version: 1.0\r\n\r\n").encode("utf-8")
            message = BytesParser(policy=policy.default).parsebytes(header + raw)
        except Exception:
            return {}, {}
        fields, files = {}, {}
        for part in message.iter_parts():
            name = part.get_param("name", header="content-disposition")
            if not name:
                continue
            filename = part.get_filename()
            payload = part.get_payload(decode=True) or b""
            if filename:
                files[name] = (filename, payload)
            else:
                charset = part.get_content_charset() or "utf-8"
                fields[name] = payload.decode(charset, "ignore")
        return fields, files

    def make_session(self, user_id):
        token = secrets.token_urlsafe(32)
        conn = db()
        conn.execute(
            "INSERT INTO sessions (token,user_id,expires_at) VALUES (?,?,?)",
            (token, user_id, time.time() + SESSION_DAYS * 86400),
        )
        conn.commit()
        conn.close()
        return token

    def session_headers(self, token, delete=False):
        max_age = 0 if delete else SESSION_DAYS * 86400
        return {"Set-Cookie": "%s=%s; Path=/; HttpOnly; SameSite=Lax; Max-Age=%d"
                              % (SESSION_COOKIE, token, max_age)}

    # ---------- static files ----------
    def serve_static(self, path):
        if path in ("", "/"):
            path = "/index.html"
        relative = path.lstrip("/")

        # Never expose server internals, the database or stored uploads directly.
        blocked = ("data/", "uploads/", "server.py", "start.bat", "__pycache__/")
        if any(relative.lower().startswith(name) for name in blocked):
            return self.fail("Forbidden", 403)

        root = os.path.realpath(BASE_DIR)
        target = os.path.realpath(os.path.join(BASE_DIR, relative))
        if target != root and not target.startswith(root + os.sep):
            return self.fail("Forbidden", 403)
        if not os.path.isfile(target):
            return self.fail("Page not found.", 404)
        types = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".json": "application/json; charset=utf-8",
            ".svg": "image/svg+xml",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".ico": "image/x-icon",
            ".pdf": "application/pdf",
            ".txt": "text/plain; charset=utf-8",
        }
        ext = os.path.splitext(target)[1].lower()
        with open(target, "rb") as handle:
            body = handle.read()
        self._send(200, body, types.get(ext, "application/octet-stream"))

    # ---------- GET ----------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if not path.startswith("/api/"):
            return self.serve_static(path)

        # authentication state
        if path == "/api/auth/me":
            user = self.current_user()
            if not user:
                return self.fail("Not logged in.", 401)
            return self.ok(public_user(user))

        if path == "/api/dashboard":
            if not self.require_user():
                return
            conn = db()
            counts = {
                "notes": conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0],
                "questions": conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0],
                "companies": conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0],
                "jobs": conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],
                "paths": conn.execute("SELECT COUNT(*) FROM paths").fetchone()[0],
                "doubts": conn.execute("SELECT COUNT(*) FROM doubts").fetchone()[0],
                "pending_doubts": conn.execute(
                    "SELECT COUNT(*) FROM doubts WHERE status='pending'"
                ).fetchone()[0],
            }
            conn.close()
            return self.ok(counts)

        # notes
        if path == "/api/notes":
            conn = db()
            rows = conn.execute(
                "SELECT n.*, u.username AS uploaded_by_name FROM notes n "
                "LEFT JOIN users u ON u.id = n.uploaded_by ORDER BY n.created_at DESC, n.id DESC"
            ).fetchall()
            conn.close()
            return self.ok([dict(r) for r in rows])

        match = re.fullmatch(r"/api/notes/(\d+)/file", path)
        if match:
            conn = db()
            row = conn.execute("SELECT * FROM notes WHERE id = ?", (int(match.group(1)),)).fetchone()
            conn.close()
            if not row:
                return self.fail("Note not found.", 404)
            file_path = os.path.join(UPLOAD_DIR, row["stored_name"])
            if not os.path.isfile(file_path):
                return self.fail("File is missing from the server.", 404)
            with open(file_path, "rb") as handle:
                body = handle.read()
            safe_name = row["filename"].replace('"', "'").replace("\r", " ").replace("\n", " ")
            return self._send(200, body, "application/pdf",
                              {"Content-Disposition": 'inline; filename="%s"' % safe_name})

        # question bank
        if path == "/api/questions":
            query = parse_qs(parsed.query)
            company = query.get("company", [""])[0].strip()
            category = query.get("category", [""])[0].strip()
            search = query.get("q", [""])[0].strip()
            clauses, params = [], []
            if company:
                clauses.append("company = ?")
                params.append(company)
            if category:
                clauses.append("category = ?")
                params.append(category)
            if search:
                clauses.append("(question LIKE ? OR answer LIKE ? OR company LIKE ?)")
                params.extend(["%" + search + "%"] * 3)
            sql = "SELECT * FROM questions"
            if clauses:
                sql += " WHERE " + " AND ".join(clauses)
            sql += " ORDER BY company, id"
            conn = db()
            rows = conn.execute(sql, params).fetchall()
            conn.close()
            return self.ok([dict(r) for r in rows])

        # companies (with their vacancies)
        if path in ("/api/companies", "/api/admin/companies-full"):
            if path.startswith("/api/admin/") and not self.require_admin():
                return
            conn = db()
            # Recently posted vacancies first, so companies the admin has just
            # added or updated are visible immediately at the top of the list.
            rows = conn.execute(
                "SELECT c.*, COALESCE(MAX(j.posted_on), c.created_at) AS latest_activity "
                "FROM companies c LEFT JOIN jobs j ON j.company_id = c.id "
                "GROUP BY c.id ORDER BY latest_activity DESC, c.name"
            ).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                jobs = conn.execute(
                    "SELECT * FROM jobs WHERE company_id = ? ORDER BY posted_on DESC, id DESC",
                    (row["id"],),
                ).fetchall()
                item["jobs"] = [dict(j) for j in jobs]
                result.append(item)
            conn.close()
            return self.ok(result)

        match = re.fullmatch(r"/api/companies/(\d+)", path)
        if match:
            conn = db()
            row = conn.execute("SELECT * FROM companies WHERE id = ?", (int(match.group(1)),)).fetchone()
            if not row:
                conn.close()
                return self.fail("Company not found.", 404)
            item = dict(row)
            jobs = conn.execute(
                "SELECT * FROM jobs WHERE company_id = ? ORDER BY posted_on DESC, id DESC", (row["id"],)
            ).fetchall()
            item["jobs"] = [dict(j) for j in jobs]
            conn.close()
            return self.ok(item)

        # career paths
        if path == "/api/paths":
            query = parse_qs(parsed.query)
            field = query.get("field", [""])[0].strip() or query.get("q", [""])[0].strip()
            conn = db()
            if field:
                rows = conn.execute(
                    "SELECT * FROM paths WHERE LOWER(field) LIKE ? OR LOWER(level) LIKE ? "
                    "OR LOWER(aliases) LIKE ? OR LOWER(keywords) LIKE ? OR LOWER(role) LIKE ? "
                    "OR LOWER(title) LIKE ? ORDER BY COALESCE(level, ''), field, id",
                    ("%" + field.lower() + "%",) * 6
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM paths ORDER BY COALESCE(level, ''), field, id"
                ).fetchall()
            conn.close()
            return self.ok([path_to_dict(r) for r in rows])

        # doubts submitted by the logged-in user
        if path == "/api/doubts":
            user = self.require_user()
            if not user:
                return
            conn = db()
            rows = conn.execute(
                "SELECT d.*, a.username AS replied_by_name FROM doubts d "
                "LEFT JOIN users a ON a.id = d.replied_by "
                "WHERE d.user_id = ? ORDER BY d.created_at DESC, d.id DESC",
                (user["id"],)
            ).fetchall()
            conn.close()
            return self.ok([dict(r) for r in rows])

        # all user doubts for the administrator
        if path == "/api/admin/doubts":
            if not self.require_admin():
                return
            conn = db()
            rows = conn.execute(
                "SELECT d.*, u.username AS user_name, u.email AS user_email, "
                "a.username AS replied_by_name FROM doubts d "
                "JOIN users u ON u.id = d.user_id "
                "LEFT JOIN users a ON a.id = d.replied_by "
                "ORDER BY (d.status='pending') DESC, d.created_at DESC, d.id DESC"
            ).fetchall()
            conn.close()
            return self.ok([dict(r) for r in rows])

        return self.fail("Endpoint not found.", 404)

    # ---------- POST ----------
    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # ---- sign up ----
        if path == "/api/auth/signup":
            data = self.read_json()
            username = str(data.get("username", "")).strip()
            email = str(data.get("email", "")).strip().lower()
            password = str(data.get("password", ""))
            career_field = str(data.get("career_field", "")).strip()
            profile_role = str(data.get("profile_role", "") or data.get("role", "")).strip()
            if not username or not email or not password:
                return self.fail("Please fill in all required details.")
            if "@" not in email or "." not in email:
                return self.fail("Please enter a valid email address.")
            if len(password) < 6:
                return self.fail("Password must be at least 6 characters.")
            conn = db()
            if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
                conn.close()
                return self.fail("Email already registered. Please log in.", 409)
            cursor = conn.execute(
                "INSERT INTO users (username,email,password_hash,role,profile_role,career_field,created_at) "
                "VALUES (?,?,?,?,?,?,?)",
                (username, email, hash_password(password), "user", profile_role,
                 career_field, time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            user_id = cursor.lastrowid
            conn.commit()
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            conn.close()
            token = self.make_session(user_id)
            return self.ok(public_user(row), 201, self.session_headers(token))

        # ---- log in ----
        if path == "/api/auth/login":
            data = self.read_json()
            identity = str(data.get("identity", "")).strip().lower()
            password = str(data.get("password", ""))
            conn = db()
            row = conn.execute(
                "SELECT * FROM users WHERE email = ? OR LOWER(username) = ?", (identity, identity)
            ).fetchone()
            conn.close()
            if not row or not verify_password(password, row["password_hash"]):
                return self.fail("Invalid username/email or password.", 401)
            token = self.make_session(row["id"])
            return self.ok(public_user(row), 200, self.session_headers(token))

        # ---- log out ----
        if path == "/api/auth/logout":
            token = self.cookie_value(SESSION_COOKIE)
            if token:
                conn = db()
                conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
                conn.commit()
                conn.close()
            return self.ok({"logged_out": True}, 200, self.session_headers("", delete=True))

        # ---- let the user update his or her own profile ----
        if path == "/api/auth/profile":
            user = self.require_user()
            if not user:
                return
            data = self.read_json()
            username = str(data.get("username", user.get("username") or "")).strip()
            email = str(data.get("email", user.get("email") or "")).strip().lower()
            profile_role = str(data.get("profile_role", user.get("profile_role") or "")).strip()
            career_field = str(data.get("career_field", user.get("career_field") or "")).strip()
            password = str(data.get("password") or "")

            if not username:
                return self.fail("Please enter a username.")
            if "@" not in email or "." not in email:
                return self.fail("Please enter a valid email address.")
            if password and len(password) < 6:
                return self.fail("New password must be at least 6 characters.")

            conn = db()
            duplicate = conn.execute(
                "SELECT 1 FROM users WHERE LOWER(email)=LOWER(?) AND id<>?",
                (email, user["id"]),
            ).fetchone()
            if duplicate:
                conn.close()
                return self.fail("That email is already registered.", 409)

            if password:
                conn.execute(
                    "UPDATE users SET username=?, email=?, password_hash=?, "
                    "profile_role=?, career_field=? WHERE id=?",
                    (username, email, hash_password(password), profile_role,
                     career_field, user["id"]),
                )
            else:
                conn.execute(
                    "UPDATE users SET username=?, email=?, profile_role=?, "
                    "career_field=? WHERE id=?",
                    (username, email, profile_role, career_field, user["id"]),
                )
            conn.commit()
            row = conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
            conn.close()
            # Access level (admin/user) is deliberately never changed here.
            return self.ok(public_user(row))

        # ---- role + interest (skill / habit / subject / class) guidance ----
        if path == "/api/roles/guide":
            user = self.require_user()
            if not user:
                return
            data = self.read_json()
            role = str(data.get("role", user.get("profile_role") or "")).strip()
            interest = str(data.get(
                "interest",
                data.get("field", data.get("study", user.get("career_field") or ""))
            )).strip()
            return self.ok(role_guide_for_user(user, role, interest))

        # ---- career path recommendation (user phase) ----
        if path == "/api/paths/recommend":
            if not self.require_user():
                return
            data = self.read_json()
            field = str(data.get("field", "") or data.get("study", "")).strip()
            role = str(data.get("role", "")).strip()
            if not field and not role:
                return self.fail("Please tell us what you study or your current role.")
            conn = db()
            rows = conn.execute(
                "SELECT * FROM paths ORDER BY COALESCE(level, ''), field, id"
            ).fetchall()
            conn.close()
            all_paths = [path_to_dict(r) for r in rows]

            scored = [(path_search_score(item, field, role), item) for item in all_paths]
            scored.sort(key=lambda pair: pair[0], reverse=True)
            matched = [item for points, item in scored if points >= 6][:3]
            if matched:
                return self.ok({"field": field, "role": role, "study": field or role,
                                "matched": True, "paths": matched})

            # Unknown course: give a useful framework instead of unrelated paths.
            return self.ok({"field": field, "role": role, "study": field or role,
                            "matched": False,
                            "paths": [generated_path(field or role, role)]})

        # ---- user: submit a doubt / question to the administrator ----
        if path == "/api/doubts":
            user = self.require_user()
            if not user:
                return
            data = self.read_json()
            question = str(data.get("question", "")).strip()
            if not question:
                return self.fail("Please type your question.")
            if len(question) > 2000:
                return self.fail("Please keep your question under 2000 characters.")
            conn = db()
            conn.execute(
                "INSERT INTO doubts (user_id,question,status,created_at) VALUES (?,?,?,?)",
                (user["id"], question, "pending", time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
            conn.close()
            return self.ok({"question": question}, 201)

        # ---- admin: upload PDF notes ----
        if path == "/api/admin/notes":
            user = self.require_admin()
            if not user:
                return
            fields, files = self.read_multipart()
            title = fields.get("title", "").strip()
            description = fields.get("description", "").strip()
            if not title:
                return self.fail("Please enter a title for the notes.")
            if "file" not in files:
                return self.fail("Please choose a PDF file.")
            original_name, content = files["file"]
            if not original_name.lower().endswith(".pdf"):
                return self.fail("Only PDF files are allowed.")
            if not content.startswith(b"%PDF"):
                return self.fail("The selected file does not look like a valid PDF.")
            if len(content) > MAX_UPLOAD_BYTES:
                return self.fail("PDF must be smaller than 10 MB.")
            stored_name = secrets.token_hex(16) + ".pdf"
            with open(os.path.join(UPLOAD_DIR, stored_name), "wb") as handle:
                handle.write(content)
            conn = db()
            conn.execute(
                "INSERT INTO notes (title,description,filename,stored_name,uploaded_by,created_at) "
                "VALUES (?,?,?,?,?,?)",
                (title, description, original_name, stored_name, user["id"],
                 time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
            conn.close()
            return self.ok({"title": title}, 201)

        # ---- admin: add question ----
        if path == "/api/admin/questions":
            user = self.require_admin()
            if not user:
                return
            data = self.read_json()
            company = str(data.get("company", "")).strip()
            category = str(data.get("category", "hr")).strip()
            question = str(data.get("question", "")).strip()
            answer = str(data.get("answer", "")).strip()
            difficulty = str(data.get("difficulty", "Easy")).strip()
            if not company or not question:
                return self.fail("Company and question are required.")
            conn = db()
            # An admin may type a company that is not in the list yet. Save it
            # so it immediately appears on the Companies page and in suggestions.
            ensure_company(conn, company)
            conn.execute(
                "INSERT INTO questions (company,category,question,answer,difficulty,uploaded_by,created_at) "
                "VALUES (?,?,?,?,?,?,?)",
                (company, category, question, answer, difficulty, user["id"],
                 time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
            conn.close()
            return self.ok({"question": question}, 201)

        # ---- admin: add company ----
        if path == "/api/admin/companies":
            if not self.require_admin():
                return
            data = self.read_json()
            name = str(data.get("name", "")).strip()
            if not name:
                return self.fail("Company name is required.")
            conn = db()
            if conn.execute("SELECT 1 FROM companies WHERE LOWER(name) = LOWER(?)", (name,)).fetchone():
                conn.close()
                return self.fail("A company with this name already exists.", 409)
            conn.execute(
                "INSERT INTO companies (name,industry,description,website,location,created_at) "
                "VALUES (?,?,?,?,?,?)",
                (name, str(data.get("industry", "")).strip(), str(data.get("description", "")).strip(),
                 str(data.get("website", "")).strip(), str(data.get("location", "")).strip(),
                 time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
            conn.close()
            return self.ok({"name": name}, 201)

        # ---- admin: add job vacancy ----
        if path == "/api/admin/jobs":
            if not self.require_admin():
                return
            data = self.read_json()
            company_name = str(data.get("company", "")).strip()
            title = str(data.get("title", "")).strip()
            requirements = str(data.get("requirements", "")).strip()
            if not title or not requirements:
                return self.fail("Job title and requirements are required.")
            if not company_name and data.get("company_id") in (None, ""):
                return self.fail("Please enter a company name.")
            conn = db()
            if company_name:
                # Free text: reuse an existing company or create a new one.
                company_id = ensure_company(conn, company_name)
            else:
                # Older clients may still send the selected company's id.
                try:
                    company_id = int(data.get("company_id"))
                except (TypeError, ValueError):
                    conn.close()
                    return self.fail("Please enter a valid company.")
                if not conn.execute(
                        "SELECT 1 FROM companies WHERE id = ?", (company_id,)).fetchone():
                    conn.close()
                    return self.fail("Selected company does not exist.")
            conn.execute(
                "INSERT INTO jobs (company_id,title,location,job_type,experience,salary,description,requirements,posted_on) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (company_id, title, str(data.get("location", "")).strip(),
                 str(data.get("job_type", "Full-time")).strip(), str(data.get("experience", "")).strip(),
                 str(data.get("salary", "")).strip(), str(data.get("description", "")).strip(),
                 requirements, time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
            conn.close()
            return self.ok({"title": title}, 201)

        # ---- admin: add career path ----
        if path == "/api/admin/paths":
            if not self.require_admin():
                return
            data = self.read_json()
            field = str(data.get("field", "")).strip()
            title = str(data.get("title", "")).strip()
            if not field or not title:
                return self.fail("Study/course and path title are required.")
            raw_steps = data.get("steps", [])
            steps = []
            if isinstance(raw_steps, list):
                for step in raw_steps:
                    if isinstance(step, dict):
                        detail = str(step.get("detail", "")).strip()
                        label = str(step.get("title", "")).strip()
                    else:
                        detail = str(step).strip()
                        label = ""
                    if detail or label:
                        steps.append({"title": label, "detail": detail})
            elif isinstance(raw_steps, str):
                for line in raw_steps.splitlines():
                    line = line.strip()
                    if line:
                        steps.append({"title": "", "detail": line})
            conn = db()
            conn.execute(
                "INSERT INTO paths (field,level,aliases,keywords,role,title,description,steps,created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (field, str(data.get("level", "")).strip(),
                 str(data.get("aliases", "")).strip(),
                 str(data.get("keywords", "")).strip(),
                 str(data.get("role", "")).strip(), title,
                 str(data.get("description", "")).strip(),
                 json.dumps(steps, ensure_ascii=False), time.strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
            conn.close()
            return self.ok({"title": title}, 201)

        # ---- admin: reply to a user doubt ----
        match = re.fullmatch(r"/api/admin/doubts/(\d+)/reply", path)
        if match:
            user = self.require_admin()
            if not user:
                return
            data = self.read_json()
            reply = str(data.get("reply", "")).strip()
            if not reply:
                return self.fail("Please type a reply before sending.")
            if len(reply) > 5000:
                return self.fail("Please keep your reply under 5000 characters.")
            conn = db()
            row = conn.execute("SELECT id FROM doubts WHERE id = ?", (int(match.group(1)),)).fetchone()
            if not row:
                conn.close()
                return self.fail("Doubt not found.", 404)
            now = time.strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                "UPDATE doubts SET admin_reply=?, status='replied', replied_by=?, replied_at=? "
                "WHERE id=?",
                (reply, user["id"], now, int(match.group(1))),
            )
            conn.commit()
            conn.close()
            return self.ok({"id": int(match.group(1)), "reply": reply})

        return self.fail("Endpoint not found.", 404)

    # ---------- DELETE ----------
    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if not self.require_admin():
            return

        match = re.fullmatch(r"/api/admin/(notes|questions|companies|jobs|paths|doubts)/(\d+)", path)
        if not match:
            return self.fail("Endpoint not found.", 404)
        resource, item_id = match.group(1), int(match.group(2))

        conn = db()
        if resource == "notes":
            row = conn.execute("SELECT stored_name FROM notes WHERE id = ?", (item_id,)).fetchone()
            if not row:
                conn.close()
                return self.fail("Note not found.", 404)
            conn.execute("DELETE FROM notes WHERE id = ?", (item_id,))
            conn.commit()
            conn.close()
            try:
                os.remove(os.path.join(UPLOAD_DIR, row["stored_name"]))
            except OSError:
                pass
            return self.ok({"deleted": item_id})

        if resource not in ("questions", "companies", "jobs", "paths", "doubts"):
            conn.close()
            return self.fail("Endpoint not found.", 404)

        table = resource
        if not conn.execute("SELECT 1 FROM %s WHERE id = ?" % table, (item_id,)).fetchone():
            conn.close()
            return self.fail("Item not found.", 404)
        conn.execute("DELETE FROM %s WHERE id = ?" % table, (item_id,))
        conn.commit()
        conn.close()
        return self.ok({"deleted": item_id})

    # ---------- OPTIONS (preflight, harmless) ----------
    def do_OPTIONS(self):
        self._send(204, b"")


def main():
    init_db()
    port = int(os.environ.get("W2F_PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Way2FutureHandler)
    print("=" * 58)
    print("  WAY 2 FUTURE - Career Guidance Portal")
    print("=" * 58)
    print("  Open:  http://localhost:%d" % port)
    print("  Admin: %s / %s" % (ADMIN_EMAIL, ADMIN_PASSWORD))
    print("  User:  %s / %s" % (DEMO_EMAIL, DEMO_PASSWORD))
    print("  Press Ctrl+C to stop.")
    print("=" * 58)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()


if __name__ == "__main__":
    main()
