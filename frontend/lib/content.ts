import type {
  Bootcamp,
  CodezyEvent,
  Course,
  LabPath,
  Project,
  TeamMember,
} from "./types";

/**
 * Typed temporary content source.
 *
 * The production source of truth is the API/CMS (see backend). This module exists
 * so the public site renders real, complete content before the API is reachable,
 * and so the API seed script and this file stay in sync during development.
 * Team entries are clearly labelled placeholders until the organization supplies
 * real profiles — they are NOT presented as real people.
 */

export const COURSES: Course[] = [
  {
    slug: "python-foundations",
    title: "Python Foundations",
    summary:
      "Variables, loops, functions, and problem-solving habits. The first language of builders — taught by building small, real things from day one.",
    level: "Beginner",
    durationWeeks: 6,
    priceBdt: 0,
    path: "ai",
    published: true,
  },
  {
    slug: "web-from-zero",
    title: "Web From Zero",
    summary:
      "HTML, CSS, and JavaScript by shipping real pages. Understand how the web actually works before reaching for frameworks.",
    level: "Beginner",
    durationWeeks: 8,
    priceBdt: 1500,
    path: "web",
    published: true,
  },
  {
    slug: "machine-learning-basics",
    title: "Machine Learning Basics",
    summary:
      "Regression, classification, and how models learn — with hands-on notebooks and a final project that predicts something real.",
    level: "Intermediate",
    durationWeeks: 10,
    priceBdt: 4500,
    path: "ai",
    published: true,
  },
  {
    slug: "game-dev-2d",
    title: "2D Game Development",
    summary:
      "Sprites, physics, and game feel. Build two complete games and learn the loop of design, code, playtest, iterate.",
    level: "Beginner",
    durationWeeks: 8,
    priceBdt: 2500,
    path: "games",
    published: true,
  },
  {
    slug: "data-thinking",
    title: "Data Thinking",
    summary:
      "Spreadsheets to SQL to charts that tell the truth. Learn to ask good questions of messy data and defend your answers.",
    level: "Beginner",
    durationWeeks: 6,
    priceBdt: 2000,
    path: "data",
    published: true,
  },
  {
    slug: "math-for-builders",
    title: "Mathematics for Builders",
    summary:
      "The math that actually shows up in code: logic, functions, probability, and vectors — learned through problems, not proofs.",
    level: "Intermediate",
    durationWeeks: 8,
    priceBdt: 2500,
    path: "math",
    published: true,
  },
  {
    slug: "creative-coding",
    title: "Creative Coding",
    summary:
      "Generative art, shaders, and interactive installations. Code as a medium for expression, not just utility.",
    level: "Intermediate",
    durationWeeks: 6,
    priceBdt: 3000,
    path: "creative",
    published: true,
  },
  {
    slug: "automation-workflows",
    title: "Automation Workflows",
    summary:
      "Make computers do the boring parts: scripts, scheduled jobs, and small tools that save hours every week.",
    level: "Beginner",
    durationWeeks: 5,
    priceBdt: 1800,
    path: "automation",
    published: true,
  },
];

export const BOOTCAMPS: Bootcamp[] = [
  {
    slug: "builder-bootcamp",
    title: "Builder Bootcamp",
    summary:
      "A 12-week intensive: Python, web development, and a capstone project shipped to a real audience. For committed beginners who want momentum.",
    durationWeeks: 12,
    priceBdt: 12000,
    nextCohort: "2026-02-02",
    seats: 40,
    published: true,
  },
  {
    slug: "ai-bootcamp",
    title: "AI Bootcamp",
    summary:
      "A 12-week intensive in applied machine learning: data, models, and deployment — ending with a demo day where you present what you built.",
    durationWeeks: 12,
    priceBdt: 18000,
    nextCohort: "2026-03-02",
    seats: 30,
    published: true,
  },
];

export const EVENTS: CodezyEvent[] = [
  {
    slug: "build-night-jan",
    title: "Build Night: Ship Something Small",
    summary:
      "Bring an idea, leave with a working prototype. Mentors on hand, pizza guaranteed, perfection optional.",
    startsAt: "2026-01-17T18:00:00+06:00",
    location: "Codezy Space, Dhaka",
    capacity: 60,
    registered: 41,
    published: true,
  },
  {
    slug: "hackathon-spring",
    title: "Codezy Spring Hackathon",
    summary:
      "36 hours, one theme, teams of up to four. Build what doesn't exist — then demo it to judges from the community.",
    startsAt: "2026-03-20T09:00:00+06:00",
    location: "Codezy Space, Dhaka",
    capacity: 200,
    registered: 87,
    published: true,
  },
  {
    slug: "robotics-showcase",
    title: "Robotics Showcase & Open Lab",
    summary:
      "See what the robotics path has been building this term. Live demos, open lab time, and a chance to join the next build team.",
    startsAt: "2026-02-14T10:00:00+06:00",
    location: "Codezy Space, Dhaka",
    capacity: 120,
    registered: 63,
    published: true,
  },
];

export const PROJECTS: Project[] = [
  {
    slug: "study-buddy-bot",
    title: "Study Buddy Bot",
    summary:
      "A Telegram bot that turns lecture notes into flashcards and quizzes. Built by three first-year students in one term.",
    authors: "Nusrat, Tanvir, Priya",
    path: "ai",
    published: true,
  },
  {
    slug: "line-follower-v2",
    title: "Line Follower, Round Two",
    summary:
      "A sensor-array robot that navigates a maze course. Second iteration — faster, smarter, and slightly less likely to fall off the table.",
    authors: "Arif, Mehjabin",
    path: "robotics",
    published: true,
  },
  {
    slug: "dhaka-bus-tracker",
    title: "Dhaka Bus Tracker",
    summary:
      "Crowdsourced live bus positions for Dhaka routes, with a map that works on cheap phones and slow networks.",
    authors: "Shakib, Farhana, Imran",
    path: "web",
    published: true,
  },
  {
    slug: "garden-game",
    title: "Monsoon Garden",
    summary:
      "A 2D farming game about growing through the rainy season. 4,000 downloads in its first month.",
    authors: "Ayesha, Rafi",
    path: "games",
    published: true,
  },
];

export const LAB_PATHS: LabPath[] = [
  {
    id: "ai",
    name: "Artificial Intelligence",
    tagline: "Teach machines to notice patterns.",
    description:
      "Start with Python and data, then train your first models. You'll learn how ML actually works — not just how to call an API — and finish by deploying something people can use.",
    firstSteps: [
      "Take Python Foundations",
      "Work through Data Thinking",
      "Build a tiny classifier in week one of ML Basics",
    ],
    courseSlugs: ["python-foundations", "machine-learning-basics", "data-thinking"],
    projectSlugs: ["study-buddy-bot"],
    eventSlugs: ["hackathon-spring"],
  },
  {
    id: "web",
    name: "Web Development",
    tagline: "Build for the browser, ship to the world.",
    description:
      "HTML, CSS, and JavaScript first — the fundamentals that never expire. Then modern frameworks, APIs, and the craft of making interfaces people enjoy using.",
    firstSteps: [
      "Start with Web From Zero",
      "Ship a personal page in the first two weeks",
      "Join a Build Night to get feedback",
    ],
    courseSlugs: ["web-from-zero"],
    projectSlugs: ["dhaka-bus-tracker"],
    eventSlugs: ["build-night-jan", "hackathon-spring"],
  },
  {
    id: "robotics",
    name: "Robotics",
    tagline: "Code that moves in the physical world.",
    description:
      "Sensors, motors, and control loops. Build robots that sense and react, and learn the debugging discipline that physical systems demand.",
    firstSteps: [
      "Take Python Foundations",
      "Join the open lab sessions",
      "Build a line follower with the robotics team",
    ],
    courseSlugs: ["python-foundations"],
    projectSlugs: ["line-follower-v2"],
    eventSlugs: ["robotics-showcase"],
  },
  {
    id: "automation",
    name: "Automation",
    tagline: "Make the boring parts disappear.",
    description:
      "Scripts, scheduled jobs, and small tools that save hours. Automation is the highest-leverage skill a beginner can learn — it compounds forever.",
    firstSteps: [
      "Take Automation Workflows",
      "Automate one annoying task this week",
      "Share your workflow at Build Night",
    ],
    courseSlugs: ["automation-workflows"],
    projectSlugs: ["study-buddy-bot"],
    eventSlugs: ["build-night-jan"],
  },
  {
    id: "games",
    name: "Game Development",
    tagline: "Design, code, playtest, repeat.",
    description:
      "Learn the loop that makes games fun: design a small mechanic, implement it, watch someone play, fix what breaks. Ship two complete games.",
    firstSteps: [
      "Start with 2D Game Development",
      "Playtest your first prototype with a friend",
      "Enter the Spring Hackathon game track",
    ],
    courseSlugs: ["game-dev-2d"],
    projectSlugs: ["garden-game"],
    eventSlugs: ["hackathon-spring"],
  },
  {
    id: "data",
    name: "Data",
    tagline: "Ask better questions of messy data.",
    description:
      "From spreadsheets to SQL to honest charts. Data skills turn curiosity into evidence — and evidence into decisions.",
    firstSteps: [
      "Take Data Thinking",
      "Find one public dataset you care about",
      "Publish a chart that tells a true story",
    ],
    courseSlugs: ["data-thinking"],
    projectSlugs: ["dhaka-bus-tracker"],
    eventSlugs: ["build-night-jan"],
  },
  {
    id: "math",
    name: "Mathematics",
    tagline: "The math that actually shows up in code.",
    description:
      "Logic, functions, probability, and vectors — taught through problems you'll actually solve while programming, not abstract proofs.",
    firstSteps: [
      "Take Mathematics for Builders",
      "Apply one concept per week in your own projects",
      "Bring your questions to open lab",
    ],
    courseSlugs: ["math-for-builders"],
    projectSlugs: [],
    eventSlugs: ["build-night-jan"],
  },
  {
    id: "creative",
    name: "Creative Technology",
    tagline: "Code as a medium for expression.",
    description:
      "Generative art, shaders, sound, and interactive installations. For builders who think in images and motion as much as logic.",
    firstSteps: [
      "Take Creative Coding",
      "Make one sketch every week",
      "Exhibit at the term showcase",
    ],
    courseSlugs: ["creative-coding"],
    projectSlugs: ["garden-game"],
    eventSlugs: ["robotics-showcase"],
  },
];

/**
 * Placeholder team entries — clearly labelled, NOT real people.
 * Replace via the admin CMS (Phase E) or by editing this file until then.
 */
export const TEAM_PLACEHOLDERS: TeamMember[] = [
  {
    id: "placeholder-1",
    name: "Placeholder — Founder",
    role: "Founder & Lead Instructor",
    intro:
      "Placeholder entry. The organization will replace this with a real profile: who they are, why Codezy exists, and what they care about.",
    focus: "Curriculum, mentorship, and keeping the community welcoming.",
    skills: ["Teaching", "Python", "Community building"],
    principle: "Placeholder principle: beginners deserve better than gatekeeping.",
    links: [],
    order: 1,
    published: true,
    placeholder: true,
  },
  {
    id: "placeholder-2",
    name: "Placeholder — Engineering",
    role: "Head of Engineering",
    intro:
      "Placeholder entry. Replace with a real profile covering their background and what they build at Codezy.",
    focus: "The platform itself — this website, the learning tools, and the lab infrastructure.",
    skills: ["Web development", "Systems", "Open source"],
    links: [],
    order: 2,
    published: true,
    placeholder: true,
  },
  {
    id: "placeholder-3",
    name: "Placeholder — Robotics",
    role: "Robotics Lab Lead",
    intro:
      "Placeholder entry. Replace with a real profile about the robotics program and open lab.",
    focus: "Robotics path, hardware lab, and the annual showcase.",
    skills: ["Embedded systems", "Control", "Mentoring"],
    links: [],
    order: 3,
    published: true,
    placeholder: true,
  },
  {
    id: "placeholder-4",
    name: "Placeholder — Events",
    role: "Events & Community Lead",
    intro:
      "Placeholder entry. Replace with a real profile about events, hackathons, and community care.",
    focus: "Build Nights, hackathons, and making sure everyone finds their people.",
    skills: ["Events", "Logistics", "Hospitality"],
    links: [],
    order: 4,
    published: true,
    placeholder: true,
  },
  {
    id: "placeholder-5",
    name: "Placeholder — Design",
    role: "Design Lead",
    intro:
      "Placeholder entry. Replace with a real profile about design at Codezy and the brand.",
    focus: "The look and feel of Codezy — and teaching design thinking to builders.",
    skills: ["Interaction design", "Typography", "Prototyping"],
    links: [],
    order: 5,
    published: true,
    placeholder: true,
  },
  {
    id: "placeholder-6",
    name: "Placeholder — Data & AI",
    role: "Data & AI Instructor",
    intro:
      "Placeholder entry. Replace with a real profile about the data and AI programs.",
    focus: "Data Thinking and Machine Learning Basics courses.",
    skills: ["Machine learning", "Statistics", "Visualization"],
    links: [],
    order: 6,
    published: true,
    placeholder: true,
  },
];
