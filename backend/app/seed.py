"""Seed script: populate the database with demo content.

Mirrors the frontend's typed content source (frontend/lib/content.ts) so the
API and the fallback stay in sync during development. Team entries are
clearly labelled placeholders — NOT real people.

Usage: python -m app.seed
"""

from datetime import datetime, timezone

from app.core.database import SessionLocal, engine
from app.core.database import Base
from app.modules.catalog import Bootcamp, Course, Event, Project
from app.modules.team import TeamMember
from app.modules.users import User
from app.modules.learning import Lesson
from app.core.security import hash_password
from app.core.config import get_settings

LAB_PATHS = [
    {
        "id": "ai",
        "name": "Artificial Intelligence",
        "tagline": "Teach machines to notice patterns.",
        "description": "Start with Python and data, then train your first models. You'll learn how ML actually works — not just how to call an API — and finish by deploying something people can use.",
        "first_steps": ["Take Python Foundations", "Work through Data Thinking", "Build a tiny classifier in week one of ML Basics"],
        "course_slugs": ["python-foundations", "machine-learning-basics", "data-thinking"],
        "project_slugs": ["study-buddy-bot"],
        "event_slugs": ["hackathon-spring"],
    },
    {
        "id": "web",
        "name": "Web Development",
        "tagline": "Build for the browser, ship to the world.",
        "description": "HTML, CSS, and JavaScript first — the fundamentals that never expire. Then modern frameworks, APIs, and the craft of making interfaces people enjoy using.",
        "first_steps": ["Start with Web From Zero", "Ship a personal page in the first two weeks", "Join a Build Night to get feedback"],
        "course_slugs": ["web-from-zero"],
        "project_slugs": ["dhaka-bus-tracker"],
        "event_slugs": ["build-night-jan", "hackathon-spring"],
    },
    {
        "id": "robotics",
        "name": "Robotics",
        "tagline": "Code that moves in the physical world.",
        "description": "Sensors, motors, and control loops. Build robots that sense and react, and learn the debugging discipline that physical systems demand.",
        "first_steps": ["Take Python Foundations", "Join the open lab sessions", "Build a line follower with the robotics team"],
        "course_slugs": ["python-foundations"],
        "project_slugs": ["line-follower-v2"],
        "event_slugs": ["robotics-showcase"],
    },
    {
        "id": "automation",
        "name": "Automation",
        "tagline": "Make the boring parts disappear.",
        "description": "Scripts, scheduled jobs, and small tools that save hours. Automation is the highest-leverage skill a beginner can learn — it compounds forever.",
        "first_steps": ["Take Automation Workflows", "Automate one annoying task this week", "Share your workflow at Build Night"],
        "course_slugs": ["automation-workflows"],
        "project_slugs": ["study-buddy-bot"],
        "event_slugs": ["build-night-jan"],
    },
    {
        "id": "games",
        "name": "Game Development",
        "tagline": "Design, code, playtest, repeat.",
        "description": "Learn the loop that makes games fun: design a small mechanic, implement it, watch someone play, fix what breaks. Ship two complete games.",
        "first_steps": ["Start with 2D Game Development", "Playtest your first prototype with a friend", "Enter the Spring Hackathon game track"],
        "course_slugs": ["game-dev-2d"],
        "project_slugs": ["garden-game"],
        "event_slugs": ["hackathon-spring"],
    },
    {
        "id": "data",
        "name": "Data",
        "tagline": "Ask better questions of messy data.",
        "description": "From spreadsheets to SQL to honest charts. Data skills turn curiosity into evidence — and evidence into decisions.",
        "first_steps": ["Take Data Thinking", "Find one public dataset you care about", "Publish a chart that tells a true story"],
        "course_slugs": ["data-thinking"],
        "project_slugs": ["dhaka-bus-tracker"],
        "event_slugs": ["build-night-jan"],
    },
    {
        "id": "math",
        "name": "Mathematics",
        "tagline": "The math that actually shows up in code.",
        "description": "Logic, functions, probability, and vectors — taught through problems you'll actually solve while programming, not abstract proofs.",
        "first_steps": ["Take Mathematics for Builders", "Apply one concept per week in your own projects", "Bring your questions to open lab"],
        "course_slugs": ["math-for-builders"],
        "project_slugs": [],
        "event_slugs": ["build-night-jan"],
    },
    {
        "id": "creative",
        "name": "Creative Technology",
        "tagline": "Code as a medium for expression.",
        "description": "Generative art, shaders, sound, and interactive installations. For builders who think in images and motion as much as logic.",
        "first_steps": ["Take Creative Coding", "Make one sketch every week", "Exhibit at the term showcase"],
        "course_slugs": ["creative-coding"],
        "project_slugs": ["garden-game"],
        "event_slugs": ["robotics-showcase"],
    },
]

COURSES = [
    ("python-foundations", "Python Foundations", "Variables, loops, functions, and problem-solving habits. The first language of builders — taught by building small, real things from day one.", "Beginner", 6, 0, "ai"),
    ("web-from-zero", "Web From Zero", "HTML, CSS, and JavaScript by shipping real pages. Understand how the web actually works before reaching for frameworks.", "Beginner", 8, 150000, "web"),
    ("machine-learning-basics", "Machine Learning Basics", "Regression, classification, and how models learn — with hands-on notebooks and a final project that predicts something real.", "Intermediate", 10, 450000, "ai"),
    ("game-dev-2d", "2D Game Development", "Sprites, physics, and game feel. Build two complete games and learn the loop of design, code, playtest, iterate.", "Beginner", 8, 250000, "games"),
    ("data-thinking", "Data Thinking", "Spreadsheets to SQL to charts that tell the truth. Learn to ask good questions of messy data and defend your answers.", "Beginner", 6, 200000, "data"),
    ("math-for-builders", "Mathematics for Builders", "The math that actually shows up in code: logic, functions, probability, and vectors — learned through problems, not proofs.", "Intermediate", 8, 250000, "math"),
    ("creative-coding", "Creative Coding", "Generative art, shaders, and interactive installations. Code as a medium for expression, not just utility.", "Intermediate", 6, 300000, "creative"),
    ("automation-workflows", "Automation Workflows", "Make computers do the boring parts: scripts, scheduled jobs, and small tools that save hours every week.", "Beginner", 5, 180000, "automation"),
]

BOOTCAMPS = [
    ("builder-bootcamp", "Builder Bootcamp", "A 12-week intensive: Python, web development, and a capstone project shipped to a real audience. For committed beginners who want momentum.", 12, 1200000, "2026-02-02T09:00:00+06:00", 40),
    ("ai-bootcamp", "AI Bootcamp", "A 12-week intensive in applied machine learning: data, models, and deployment — ending with a demo day where you present what you built.", 12, 1800000, "2026-03-02T09:00:00+06:00", 30),
]

EVENTS = [
    ("build-night-jan", "Build Night: Ship Something Small", "Bring an idea, leave with a working prototype. Mentors on hand, pizza guaranteed, perfection optional.", "2026-01-17T18:00:00+06:00", "Codezy Space, Dhaka", 60, 41),
    ("hackathon-spring", "Codezy Spring Hackathon", "36 hours, one theme, teams of up to four. Build what doesn't exist — then demo it to judges from the community.", "2026-03-20T09:00:00+06:00", "Codezy Space, Dhaka", 200, 87),
    ("robotics-showcase", "Robotics Showcase & Open Lab", "See what the robotics path has been building this term. Live demos, open lab time, and a chance to join the next build team.", "2026-02-14T10:00:00+06:00", "Codezy Space, Dhaka", 120, 63),
]

PROJECTS = [
    ("study-buddy-bot", "Study Buddy Bot", "A Telegram bot that turns lecture notes into flashcards and quizzes. Built by three first-year students in one term.", "Nusrat, Tanvir, Priya", "ai"),
    ("line-follower-v2", "Line Follower, Round Two", "A sensor-array robot that navigates a maze course. Second iteration — faster, smarter, and slightly less likely to fall off the table.", "Arif, Mehjabin", "robotics"),
    ("dhaka-bus-tracker", "Dhaka Bus Tracker", "Crowdsourced live bus positions for Dhaka routes, with a map that works on cheap phones and slow networks.", "Shakib, Farhana, Imran", "web"),
    ("garden-game", "Monsoon Garden", "A 2D farming game about growing through the rainy season. 4,000 downloads in its first month.", "Ayesha, Rafi", "games"),
]

TEAM = [
    ("placeholder-1", "Placeholder — Founder", "Founder & Lead Instructor", "Placeholder entry. The organization will replace this with a real profile: who they are, why Codezy exists, and what they care about.", "Curriculum, mentorship, and keeping the community welcoming.", ["Teaching", "Python", "Community building"], "Placeholder principle: beginners deserve better than gatekeeping.", 1),
    ("placeholder-2", "Placeholder — Engineering", "Head of Engineering", "Placeholder entry. Replace with a real profile covering their background and what they build at Codezy.", "The platform itself — this website, the learning tools, and the lab infrastructure.", ["Web development", "Systems", "Open source"], None, 2),
    ("placeholder-3", "Placeholder — Robotics", "Robotics Lab Lead", "Placeholder entry. Replace with a real profile about the robotics program and open lab.", "Robotics path, hardware lab, and the annual showcase.", ["Embedded systems", "Control", "Mentoring"], None, 3),
    ("placeholder-4", "Placeholder — Events", "Events & Community Lead", "Placeholder entry. Replace with a real profile about events, hackathons, and community care.", "Build Nights, hackathons, and making sure everyone finds their people.", ["Events", "Logistics", "Hospitality"], None, 4),
    ("placeholder-5", "Placeholder — Design", "Design Lead", "Placeholder entry. Replace with a real profile about design at Codezy and the brand.", "The look and feel of Codezy — and teaching design thinking to builders.", ["Interaction design", "Typography", "Prototyping"], None, 5),
    ("placeholder-6", "Placeholder — Data & AI", "Data & AI Instructor", "Placeholder entry. Replace with a real profile about the data and AI programs.", "Data Thinking and Machine Learning Basics courses.", ["Machine learning", "Statistics", "Visualization"], None, 6),
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        for slug, title, summary, level, weeks, price, path in COURSES:
            if db.get(Course, slug) is None:
                db.add(Course(slug=slug, title=title, summary=summary, level=level,
                              duration_weeks=weeks, price_cents=price, path=path, published=True))
        for slug, title, summary, weeks, price, cohort, seats in BOOTCAMPS:
            if db.get(Bootcamp, slug) is None:
                db.add(Bootcamp(slug=slug, title=title, summary=summary, duration_weeks=weeks,
                                price_cents=price, next_cohort=datetime.fromisoformat(cohort),
                                seats=seats, published=True))
        for slug, title, summary, starts, location, capacity, registered in EVENTS:
            if db.get(Event, slug) is None:
                db.add(Event(slug=slug, title=title, summary=summary,
                             starts_at=datetime.fromisoformat(starts), location=location,
                             capacity=capacity, registered=0, published=True))
        for slug, title, summary, authors, path in PROJECTS:
            if db.get(Project, slug) is None:
                db.add(Project(slug=slug, title=title, summary=summary, authors=authors,
                               path=path, published=True))
        for pid, name, role, intro, focus, skills, principle, order in TEAM:
            if db.get(TeamMember, pid) is None:
                db.add(TeamMember(id=pid, name=name, role=role, intro=intro, focus=focus,
                                  skills=skills, principle=principle, links=[],
                                  order=order, published=True, placeholder=True))
        # Clearly labelled local-only lesson; real curriculum must be supplied by Codezy.
        if get_settings().environment == "development" and not db.get(Lesson, "demo-python-hello"):
            db.add(Lesson(id="demo-python-hello", course_slug="python-foundations", slug="demo-hello-python", title="Demo lesson: Hello, Python", body="This is example content for testing the learning flow, not an official Codezy curriculum.\n\nPython can display text with print():\n\nprint(\"Hello, world!\")\n\nTry changing the text inside the quotes and running it in a Python environment. This website does not yet provide an in-browser code runner.", position=0, published=True))
        # Demo admin for local development (password: admin12345 — change in production)
        admin = db.query(User).filter(User.email == "admin@codezy.dev").first()
        if admin is None and get_settings().environment == "development":
            db.add(User(email="admin@codezy.dev", name="Demo Admin",
                        password_hash=hash_password("admin12345"), role="admin", email_verified=True))
        db.commit()
        print("Seed complete: catalog and team placeholders; a demo admin is created only in development.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
