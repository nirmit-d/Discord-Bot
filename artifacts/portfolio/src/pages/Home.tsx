import { useState } from "react";
import { motion, useScroll, useSpring, AnimatePresence } from "framer-motion";
import {
  ChevronDown, Terminal, Server, Database, Code2, Copy, Check,
  Shield, Music, Ticket, Users, Megaphone, Gamepad2, Wrench, Swords,
  ChevronRight, Send, X
} from "lucide-react";
import { SiDiscord, SiRoblox } from "react-icons/si";

// ------------------- DATA -------------------

const BOT_CATEGORIES = [
  {
    icon: Shield,
    title: "Moderation",
    color: "text-red-400",
    glow: "group-hover:shadow-red-500/20",
    border: "group-hover:border-red-500/40",
    features: [
      "Auto ban / kick / mute",
      "Anti-spam & anti-raid",
      "Warning system with logs",
      "Role-based permissions",
      "Message purge & audit logs",
      "Custom filter rules",
    ],
  },
  {
    icon: Music,
    title: "Music",
    color: "text-purple-400",
    glow: "group-hover:shadow-purple-500/20",
    border: "group-hover:border-purple-500/40",
    features: [
      "High-quality audio streaming",
      "Queue management",
      "Skip / pause / resume / stop",
      "Loop & shuffle modes",
      "YouTube & Spotify support",
      "Now-playing display",
    ],
  },
  {
    icon: Ticket,
    title: "Ticket System",
    color: "text-yellow-400",
    glow: "group-hover:shadow-yellow-500/20",
    border: "group-hover:border-yellow-500/40",
    features: [
      "One-click ticket creation",
      "Private staff channels",
      "Transcript saving",
      "Auto-close inactive tickets",
      "Category routing",
      "Custom ticket embeds",
    ],
  },
  {
    icon: Users,
    title: "Welcome System",
    color: "text-green-400",
    glow: "group-hover:shadow-green-500/20",
    border: "group-hover:border-green-500/40",
    features: [
      "Custom welcome messages",
      "Auto-assign join roles",
      "Member count display",
      "Leave messages",
      "DM on join",
      "Custom embed styling",
    ],
  },
  {
    icon: Swords,
    title: "Alliance Management",
    color: "text-cyan-400",
    glow: "group-hover:shadow-cyan-500/20",
    border: "group-hover:border-cyan-500/40",
    features: [
      "Automated alliance tracking",
      "Cross-server coordination",
      "Alliance rank system",
      "Diplomatic status logs",
      "Auto role sync",
      "Treaty management",
    ],
  },
  {
    icon: Megaphone,
    title: "Announcements",
    color: "text-orange-400",
    glow: "group-hover:shadow-orange-500/20",
    border: "group-hover:border-orange-500/40",
    features: [
      "Scheduled announcements",
      "Auto event posts",
      "Cross-channel broadcasting",
      "Role-ping automation",
      "Embed builder",
      "Recurring reminders",
    ],
  },
  {
    icon: Gamepad2,
    title: "Fun & Games",
    color: "text-pink-400",
    glow: "group-hover:shadow-pink-500/20",
    border: "group-hover:border-pink-500/40",
    features: [
      "Mini-games & trivia",
      "Meme generator",
      "Economy system",
      "Leaderboards",
      "Custom fun commands",
      "Polls & votes",
    ],
  },
  {
    icon: Wrench,
    title: "Utility",
    color: "text-blue-400",
    glow: "group-hover:shadow-blue-500/20",
    border: "group-hover:border-blue-500/40",
    features: [
      "Server info & stats",
      "User info lookup",
      "Polls & countdowns",
      "Reminders",
      "Role management",
      "Embed / message tools",
    ],
  },
];

const PRICING_PLANS = [
  {
    title: "Bot Files",
    subtitle: "You host, you own",
    price: "Custom",
    priceNote: "Depends on features",
    accent: "border-primary/60 shadow-primary/10",
    badge: null,
    items: [
      "Full source code delivered",
      "Setup guide included",
      "You run it on your own server",
      "One-time payment",
      "Price set after reviewing your requirements",
    ],
    payments: ["Robux", "UPI"],
  },
  {
    title: "Hosted Bot",
    subtitle: "We run it for you",
    price: "150",
    priceNote: "Robux / week",
    accent: "border-cyan-400/60 shadow-cyan-400/10",
    badge: "Popular",
    items: [
      "Bot hosted & maintained by us",
      "Always online, no setup needed",
      "Updates & fixes included",
      "Weekly renewal",
      "Supports all bot types",
    ],
    payments: ["Robux"],
  },
];

// ------------------- HERO -------------------

const Hero = () => (
  <section
    id="hero"
    className="min-h-[100dvh] flex flex-col justify-center relative px-6 py-24 sm:px-12 md:px-24"
  >
    <motion.div
      initial={{ opacity: 0, y: 30 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.8, ease: "easeOut" }}
      className="max-w-4xl mx-auto w-full z-10"
    >
      <div className="flex items-center gap-2 mb-6">
        <span className="h-px w-8 bg-primary"></span>
        <p className="text-primary font-mono text-sm tracking-wider uppercase">
          System Initialized
        </p>
      </div>

      <h1 className="text-5xl sm:text-7xl font-bold tracking-tight mb-6 text-foreground">
        Nirmit. <br />
        <span className="text-muted-foreground">Bot Architect.</span>
      </h1>

      <p className="text-lg sm:text-xl text-muted-foreground max-w-2xl font-mono leading-relaxed mb-10">
        I build custom, high-performance Discord bots in Python &amp; Java.
        From simple utilities to complex automated alliance management with SQL
        database support.
      </p>

      <div className="flex flex-wrap items-center gap-4">
        <a
          href="#request"
          className="bg-primary text-primary-foreground hover:bg-primary/90 px-8 py-3 rounded-sm font-mono font-medium transition-colors"
        >
          Request_a_Bot
        </a>
        <a
          href="#projects"
          className="border border-border hover:bg-muted px-8 py-3 rounded-sm font-mono font-medium transition-colors text-foreground"
        >
          View_Logs
        </a>
      </div>
    </motion.div>

    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ delay: 1, duration: 1 }}
      className="absolute bottom-10 left-1/2 -translate-x-1/2 text-muted-foreground animate-bounce"
    >
      <a href="#about" aria-label="Scroll down">
        <ChevronDown size={24} />
      </a>
    </motion.div>

    <div className="absolute top-1/4 right-[10%] w-64 h-64 bg-primary/10 rounded-full blur-[100px] -z-10 pointer-events-none"></div>
    <div className="absolute bottom-1/4 left-[10%] w-64 h-64 bg-secondary/10 rounded-full blur-[100px] -z-10 pointer-events-none"></div>
  </section>
);

// ------------------- ABOUT -------------------

const About = () => (
  <section
    id="about"
    className="py-24 px-6 sm:px-12 md:px-24 bg-card/30 border-y border-border/50"
  >
    <div className="max-w-5xl mx-auto w-full">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-100px" }}
        transition={{ duration: 0.6 }}
      >
        <h2 className="text-3xl font-bold mb-12 font-mono flex items-center gap-4">
          <span className="text-primary">&gt;</span> ./about.sh
        </h2>

        <div className="grid md:grid-cols-2 gap-12 items-center">
          <div className="space-y-6 text-muted-foreground font-mono leading-relaxed">
            <p>
              I am a solo developer wandering server to server, offering
              bespoke bot solutions. I don't rely on generic, one-size-fits-all
              bot templates. Every line of code is written to serve the exact
              needs of your community.
            </p>
            <p>
              Whether it's complex moderation systems, seamless database
              integrations via SQL, or specialized alliance management, I
              architect robust tools that run quietly and flawlessly in the
              background.
            </p>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="p-6 bg-card border border-border rounded-sm flex flex-col gap-3">
              <Code2 className="text-primary w-8 h-8" />
              <h3 className="text-foreground font-medium">Polyglot</h3>
              <p className="text-sm text-muted-foreground">
                Fluent in Python &amp; Java for robust backend logic.
              </p>
            </div>
            <div className="p-6 bg-card border border-border rounded-sm flex flex-col gap-3">
              <Database className="text-secondary w-8 h-8" />
              <h3 className="text-foreground font-medium">Data-Driven</h3>
              <p className="text-sm text-muted-foreground">
                SQL database support for persistent, reliable data.
              </p>
            </div>
            <div className="p-6 bg-card border border-border rounded-sm flex flex-col gap-3">
              <Server className="text-primary w-8 h-8" />
              <h3 className="text-foreground font-medium">Server-Ready</h3>
              <p className="text-sm text-muted-foreground">
                Optimised for high-traffic environments and low latency.
              </p>
            </div>
            <div className="p-6 bg-card border border-border rounded-sm flex flex-col gap-3">
              <Terminal className="text-secondary w-8 h-8" />
              <h3 className="text-foreground font-medium">Custom Built</h3>
              <p className="text-sm text-muted-foreground">
                Tailored from the ground up for your specific use-case.
              </p>
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  </section>
);

// ------------------- CATEGORIES -------------------

const CategoryModal = ({
  cat,
  onClose,
}: {
  cat: (typeof BOT_CATEGORIES)[0];
  onClose: () => void;
}) => (
  <motion.div
    className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm"
    initial={{ opacity: 0 }}
    animate={{ opacity: 1 }}
    exit={{ opacity: 0 }}
    onClick={onClose}
  >
    <motion.div
      className="bg-card border border-border rounded-sm max-w-md w-full p-8 relative"
      initial={{ scale: 0.9, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      exit={{ scale: 0.9, opacity: 0 }}
      onClick={(e) => e.stopPropagation()}
    >
      <button
        onClick={onClose}
        className="absolute top-4 right-4 text-muted-foreground hover:text-foreground"
        aria-label="Close"
      >
        <X size={20} />
      </button>

      <div className="flex items-center gap-3 mb-6">
        <cat.icon className={`w-8 h-8 ${cat.color}`} />
        <h3 className="text-2xl font-bold text-foreground">{cat.title}</h3>
      </div>

      <p className="text-sm text-muted-foreground font-mono mb-4">
        Features I can build for this category:
      </p>
      <ul className="space-y-3">
        {cat.features.map((f) => (
          <li key={f} className="flex items-start gap-3 text-sm text-foreground">
            <ChevronRight className={`w-4 h-4 mt-0.5 shrink-0 ${cat.color}`} />
            {f}
          </li>
        ))}
      </ul>

      <a
        href="#request"
        onClick={onClose}
        className="mt-8 w-full block text-center bg-primary text-primary-foreground hover:bg-primary/90 px-6 py-3 rounded-sm font-mono font-medium transition-colors"
      >
        Request this type
      </a>
    </motion.div>
  </motion.div>
);

const Categories = () => {
  const [active, setActive] = useState<(typeof BOT_CATEGORIES)[0] | null>(null);

  return (
    <section
      id="categories"
      className="py-24 px-6 sm:px-12 md:px-24 relative overflow-hidden"
    >
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#80808012_1px,transparent_1px),linear-gradient(to_bottom,#80808012_1px,transparent_1px)] bg-[size:24px_24px] pointer-events-none"></div>

      <div className="max-w-5xl mx-auto w-full relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-100px" }}
          transition={{ duration: 0.6 }}
        >
          <h2 className="text-3xl font-bold mb-4 font-mono flex items-center gap-4">
            <span className="text-primary">&gt;</span> cat categories.json
          </h2>
          <p className="text-muted-foreground font-mono text-sm mb-12">
            Click any category to see what I can build for it.
          </p>

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {BOT_CATEGORIES.map((cat, i) => (
              <motion.button
                key={cat.title}
                data-testid={`category-card-${i}`}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.4, delay: i * 0.07 }}
                onClick={() => setActive(cat)}
                className={`group bg-card border border-border ${cat.border} p-6 rounded-sm text-left flex flex-col gap-3 transition-all duration-300 hover:shadow-lg ${cat.glow} cursor-pointer`}
              >
                <cat.icon className={`w-7 h-7 ${cat.color}`} />
                <span className="text-foreground font-semibold">{cat.title}</span>
                <span className="text-xs text-muted-foreground font-mono">
                  {cat.features.length} features — click to expand
                </span>
              </motion.button>
            ))}
          </div>
        </motion.div>
      </div>

      <AnimatePresence>
        {active && <CategoryModal cat={active} onClose={() => setActive(null)} />}
      </AnimatePresence>
    </section>
  );
};

// ------------------- PROJECTS -------------------

const Projects = () => {
  const projects = [
    {
      title: "Personal Test Bot",
      server: "Private Sandbox",
      desc: "A personal bot built for practice and exploration. The most feature-rich bot in my portfolio.",
      tags: ["160+ Commands", "Various Categories", "Exploration"],
    },
    {
      title: "Giveaway Hangout — Music 1 & 2",
      server: "Giveaway Hangout",
      desc: "Developed two dedicated music bots for seamless audio streaming within the server.",
      tags: ["Music Playback", "Queue Management", "Controls"],
    },
    {
      title: "Giveaway Hangout — Multi-Purpose",
      server: "Giveaway Hangout",
      desc: "A versatile bot managing multiple facets of the server to keep the community engaged.",
      tags: ["Moderation", "Fun Commands", "Utilities"],
    },
    {
      title: "Clover",
      server: "Clover",
      desc: "Engineered for high-end server administration and automated management.",
      tags: ["Advanced Moderation", "Automated Alliance System"],
    },
    {
      title: "Lorevia Hotel",
      server: "Lorevia Hotel",
      desc: "A hospitality-themed moderation and community management system.",
      tags: ["Ticket System", "Welcome System", "Auto Announcements"],
    },
    {
      title: "Canvas Cafe",
      server: "Canvas Cafe",
      desc: "Community management with specialised alliance tooling.",
      tags: ["Moderation", "Alliance Management"],
    },
  ];

  return (
    <section
      id="projects"
      className="py-24 px-6 sm:px-12 md:px-24 bg-card/30 border-y border-border/50"
    >
      <div className="max-w-5xl mx-auto w-full">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-100px" }}
          transition={{ duration: 0.6 }}
        >
          <h2 className="text-3xl font-bold mb-12 font-mono flex items-center gap-4">
            <span className="text-primary">&gt;</span> ls -la ./projects
          </h2>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {projects.map((project, i) => (
              <motion.div
                key={i}
                data-testid={`project-card-${i}`}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.5, delay: i * 0.1 }}
                className="bg-card border border-border hover:border-primary/50 transition-colors p-6 flex flex-col group relative overflow-hidden"
              >
                <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity">
                  <Terminal size={48} />
                </div>
                <h3 className="text-xl font-bold text-foreground mb-1 relative z-10">
                  {project.title}
                </h3>
                <p className="text-xs text-primary font-mono mb-4 relative z-10">
                  @ {project.server}
                </p>
                <p className="text-sm text-muted-foreground flex-grow mb-6 relative z-10">
                  {project.desc}
                </p>
                <div className="flex flex-wrap gap-2 relative z-10">
                  {project.tags.map((tag, j) => (
                    <span
                      key={j}
                      className="text-xs font-mono bg-muted text-muted-foreground px-2 py-1 rounded-sm"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              </motion.div>
            ))}
          </div>
        </motion.div>
      </div>
    </section>
  );
};

// ------------------- SKILLS -------------------

const Skills = () => {
  const skills = [
    "Python",
    "Java",
    "SQL/Database",
    "Discord API",
    "Bot Architecture",
    "Async Processing",
    "Data Persistence",
    "Server Management",
  ];

  return (
    <section className="py-24 px-6 sm:px-12 md:px-24 overflow-hidden relative">
      <div className="max-w-5xl mx-auto w-full relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-100px" }}
          transition={{ duration: 0.6 }}
        >
          <h2 className="text-3xl font-bold mb-12 font-mono flex items-center gap-4">
            <span className="text-primary">&gt;</span> cat skills.json
          </h2>

          <div className="flex flex-wrap gap-4">
            {skills.map((skill, i) => (
              <motion.div
                key={skill}
                initial={{ opacity: 0, scale: 0.9 }}
                whileInView={{ opacity: 1, scale: 1 }}
                viewport={{ once: true }}
                transition={{ duration: 0.4, delay: i * 0.05 }}
                className="px-4 py-2 border border-border text-foreground font-mono bg-background shadow-sm hover:border-primary transition-colors cursor-default"
              >
                {skill}
              </motion.div>
            ))}
          </div>
        </motion.div>
      </div>
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#80808012_1px,transparent_1px),linear-gradient(to_bottom,#80808012_1px,transparent_1px)] bg-[size:24px_24px] pointer-events-none"></div>
    </section>
  );
};

// ------------------- PRICING -------------------

const Pricing = () => (
  <section
    id="pricing"
    className="py-24 px-6 sm:px-12 md:px-24 bg-card/30 border-y border-border/50"
  >
    <div className="max-w-5xl mx-auto w-full">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-100px" }}
        transition={{ duration: 0.6 }}
      >
        <h2 className="text-3xl font-bold mb-4 font-mono flex items-center gap-4">
          <span className="text-primary">&gt;</span> cat pricing.json
        </h2>
        <p className="text-muted-foreground font-mono text-sm mb-12">
          Two delivery options. Two accepted payment methods.
        </p>

        <div className="grid md:grid-cols-2 gap-6 mb-12">
          {PRICING_PLANS.map((plan, i) => (
            <motion.div
              key={plan.title}
              data-testid={`pricing-card-${i}`}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: i * 0.15 }}
              className={`relative bg-card border-2 ${plan.accent} rounded-sm p-8 flex flex-col shadow-lg`}
            >
              {plan.badge && (
                <span className="absolute -top-3 left-6 bg-cyan-400 text-black text-xs font-bold font-mono px-3 py-1 rounded-sm">
                  {plan.badge}
                </span>
              )}

              <h3 className="text-xl font-bold text-foreground mb-1">
                {plan.title}
              </h3>
              <p className="text-sm text-muted-foreground font-mono mb-6">
                {plan.subtitle}
              </p>

              <div className="mb-6">
                {plan.price === "Custom" ? (
                  <p className="text-3xl font-bold text-foreground font-mono">
                    Custom
                  </p>
                ) : (
                  <p className="text-3xl font-bold text-foreground font-mono">
                    {plan.price}{" "}
                    <span className="text-lg font-normal text-muted-foreground">
                      Robux
                    </span>
                  </p>
                )}
                <p className="text-xs text-muted-foreground font-mono mt-1">
                  {plan.priceNote}
                </p>
              </div>

              <ul className="space-y-3 flex-grow mb-8">
                {plan.items.map((item) => (
                  <li
                    key={item}
                    className="flex items-start gap-3 text-sm text-foreground"
                  >
                    <ChevronRight className="w-4 h-4 mt-0.5 shrink-0 text-primary" />
                    {item}
                  </li>
                ))}
              </ul>

              <div>
                <p className="text-xs text-muted-foreground font-mono uppercase tracking-wider mb-3">
                  Accepted payments
                </p>
                <div className="flex flex-wrap gap-2">
                  {plan.payments.map((p) => (
                    <span
                      key={p}
                      className="flex items-center gap-2 text-xs font-mono bg-muted border border-border px-3 py-1.5 rounded-sm text-foreground"
                    >
                      {p === "Robux" ? (
                        <SiRoblox className="w-3.5 h-3.5 text-red-400" />
                      ) : (
                        <span className="font-bold text-green-400">₹</span>
                      )}
                      {p}
                    </span>
                  ))}
                </div>
              </div>
            </motion.div>
          ))}
        </div>

        {/* Payment info note */}
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5, delay: 0.3 }}
          className="bg-muted/50 border border-border rounded-sm p-6 font-mono text-sm text-muted-foreground space-y-2"
        >
          <p className="text-foreground font-semibold mb-3">Payment notes</p>
          <p>
            <span className="text-primary">Robux</span> — payment details shared
            after your requirements are confirmed.
          </p>
          <p>
            <span className="text-green-400">UPI</span> — available for Bot Files
            delivery. UPI ID shared after the bot is ready for handoff.
          </p>
          <p>
            <span className="text-muted-foreground/60">
              Final price for Bot Files is decided after reviewing your feature
              list. Complex systems cost more than simple ones.
            </span>
          </p>
        </motion.div>
      </motion.div>
    </div>
  </section>
);

// ------------------- REQUEST A BOT -------------------

type FormState = {
  serverName: string;
  discordHandle: string;
  categories: string[];
  details: string;
  payment: string;
  delivery: string;
};

const REQUEST_CATEGORIES = BOT_CATEGORIES.map((c) => c.title);

const RequestBot = () => {
  const [form, setForm] = useState<FormState>({
    serverName: "",
    discordHandle: "",
    categories: [],
    details: "",
    payment: "",
    delivery: "",
  });
  const [submitted, setSubmitted] = useState(false);

  const toggleCategory = (cat: string) => {
    setForm((prev) => ({
      ...prev,
      categories: prev.categories.includes(cat)
        ? prev.categories.filter((c) => c !== cat)
        : [...prev.categories, cat],
    }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitted(true);
  };

  return (
    <section
      id="request"
      className="py-24 px-6 sm:px-12 md:px-24 relative overflow-hidden"
    >
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#80808012_1px,transparent_1px),linear-gradient(to_bottom,#80808012_1px,transparent_1px)] bg-[size:24px_24px] pointer-events-none"></div>

      <div className="max-w-3xl mx-auto w-full relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-100px" }}
          transition={{ duration: 0.6 }}
        >
          <h2 className="text-3xl font-bold mb-4 font-mono flex items-center gap-4">
            <span className="text-primary">&gt;</span> ./request-bot.sh
          </h2>
          <p className="text-muted-foreground font-mono text-sm mb-12">
            Fill out the form and I'll reach out via Discord within 24 hours.
          </p>

          <AnimatePresence mode="wait">
            {submitted ? (
              <motion.div
                key="success"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0 }}
                className="bg-card border border-primary/40 rounded-sm p-12 text-center"
              >
                <div className="w-16 h-16 rounded-full bg-primary/10 border border-primary/30 flex items-center justify-center mx-auto mb-6">
                  <Check className="w-8 h-8 text-primary" />
                </div>
                <h3 className="text-2xl font-bold text-foreground mb-3">
                  Request received
                </h3>
                <p className="text-muted-foreground font-mono text-sm max-w-sm mx-auto mb-8">
                  I'll message you on Discord at{" "}
                  <span className="text-foreground font-bold">
                    {form.discordHandle || "your handle"}
                  </span>{" "}
                  within 24 hours to discuss requirements and pricing.
                </p>
                <button
                  onClick={() => {
                    setSubmitted(false);
                    setForm({
                      serverName: "",
                      discordHandle: "",
                      categories: [],
                      details: "",
                      payment: "",
                      delivery: "",
                    });
                  }}
                  className="text-sm font-mono text-muted-foreground hover:text-foreground transition-colors border border-border px-4 py-2 rounded-sm"
                >
                  Submit another request
                </button>
              </motion.div>
            ) : (
              <motion.form
                key="form"
                onSubmit={handleSubmit}
                className="space-y-8"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
              >
                {/* Server Name */}
                <div>
                  <label className="block text-sm font-mono text-muted-foreground mb-2">
                    Server name <span className="text-primary">*</span>
                  </label>
                  <input
                    data-testid="input-server-name"
                    required
                    type="text"
                    placeholder="e.g. My Gaming Community"
                    value={form.serverName}
                    onChange={(e) =>
                      setForm((p) => ({ ...p, serverName: e.target.value }))
                    }
                    className="w-full bg-card border border-border focus:border-primary outline-none px-4 py-3 font-mono text-sm text-foreground placeholder:text-muted-foreground/50 rounded-sm transition-colors"
                  />
                </div>

                {/* Discord Handle */}
                <div>
                  <label className="block text-sm font-mono text-muted-foreground mb-2">
                    Your Discord handle <span className="text-primary">*</span>
                  </label>
                  <input
                    data-testid="input-discord-handle"
                    required
                    type="text"
                    placeholder="e.g. @username"
                    value={form.discordHandle}
                    onChange={(e) =>
                      setForm((p) => ({ ...p, discordHandle: e.target.value }))
                    }
                    className="w-full bg-card border border-border focus:border-primary outline-none px-4 py-3 font-mono text-sm text-foreground placeholder:text-muted-foreground/50 rounded-sm transition-colors"
                  />
                </div>

                {/* Categories */}
                <div>
                  <label className="block text-sm font-mono text-muted-foreground mb-3">
                    Bot categories needed{" "}
                    <span className="text-muted-foreground/60">
                      (select all that apply)
                    </span>
                  </label>
                  <div className="flex flex-wrap gap-2">
                    {REQUEST_CATEGORIES.map((cat) => {
                      const selected = form.categories.includes(cat);
                      return (
                        <button
                          type="button"
                          key={cat}
                          data-testid={`category-toggle-${cat}`}
                          onClick={() => toggleCategory(cat)}
                          className={`text-xs font-mono px-3 py-2 rounded-sm border transition-all ${
                            selected
                              ? "bg-primary/20 border-primary text-primary"
                              : "bg-card border-border text-muted-foreground hover:border-primary/50"
                          }`}
                        >
                          {cat}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Details */}
                <div>
                  <label className="block text-sm font-mono text-muted-foreground mb-2">
                    Describe what you need{" "}
                    <span className="text-primary">*</span>
                  </label>
                  <textarea
                    data-testid="input-details"
                    required
                    rows={4}
                    placeholder="Describe your bot requirements, any specific commands, systems, or integrations you have in mind..."
                    value={form.details}
                    onChange={(e) =>
                      setForm((p) => ({ ...p, details: e.target.value }))
                    }
                    className="w-full bg-card border border-border focus:border-primary outline-none px-4 py-3 font-mono text-sm text-foreground placeholder:text-muted-foreground/50 rounded-sm transition-colors resize-none"
                  />
                </div>

                {/* Delivery + Payment row */}
                <div className="grid sm:grid-cols-2 gap-6">
                  <div>
                    <label className="block text-sm font-mono text-muted-foreground mb-2">
                      Delivery type <span className="text-primary">*</span>
                    </label>
                    <div className="flex flex-col gap-2">
                      {["Bot Files (self-hosted)", "Hosted Bot (150 Robux/wk)"].map(
                        (opt) => (
                          <button
                            type="button"
                            key={opt}
                            data-testid={`delivery-option-${opt}`}
                            onClick={() =>
                              setForm((p) => ({ ...p, delivery: opt }))
                            }
                            className={`text-left text-xs font-mono px-3 py-2 rounded-sm border transition-all ${
                              form.delivery === opt
                                ? "bg-primary/20 border-primary text-primary"
                                : "bg-card border-border text-muted-foreground hover:border-primary/50"
                            }`}
                          >
                            {opt}
                          </button>
                        )
                      )}
                    </div>
                  </div>

                  <div>
                    <label className="block text-sm font-mono text-muted-foreground mb-2">
                      Preferred payment <span className="text-primary">*</span>
                    </label>
                    <div className="flex flex-col gap-2">
                      {["Robux", "UPI (Bot Files only)"].map((opt) => (
                        <button
                          type="button"
                          key={opt}
                          data-testid={`payment-option-${opt}`}
                          onClick={() =>
                            setForm((p) => ({ ...p, payment: opt }))
                          }
                          className={`text-left text-xs font-mono px-3 py-2 rounded-sm border transition-all ${
                            form.payment === opt
                              ? "bg-primary/20 border-primary text-primary"
                              : "bg-card border-border text-muted-foreground hover:border-primary/50"
                          }`}
                        >
                          {opt}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                <button
                  type="submit"
                  data-testid="button-submit-request"
                  className="flex items-center gap-3 bg-primary text-primary-foreground hover:bg-primary/90 px-8 py-4 rounded-sm font-mono font-medium transition-colors text-sm"
                >
                  <Send size={16} />
                  Submit Request
                </button>
              </motion.form>
            )}
          </AnimatePresence>
        </motion.div>
      </div>
    </section>
  );
};

// ------------------- CONTACT -------------------

const Contact = () => {
  const [copied, setCopied] = useState(false);
  const handle = "@Nirmit1950";

  const handleCopy = () => {
    navigator.clipboard.writeText(handle);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <section
      id="contact"
      className="py-32 px-6 sm:px-12 md:px-24 bg-card/30 border-t border-border/50 relative"
    >
      <div className="max-w-3xl mx-auto w-full text-center">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
        >
          <h2 className="text-4xl md:text-5xl font-bold mb-6 text-foreground tracking-tight">
            Ready for deployment?
          </h2>
          <p className="text-lg text-muted-foreground font-mono mb-12 max-w-xl mx-auto">
            Need a custom bot for your server? Reach out on Discord and let's
            architect a solution that fits your exact needs.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <div className="flex items-center bg-card border border-border px-6 py-4 rounded-sm w-full sm:w-auto max-w-sm gap-4">
              <SiDiscord className="text-[#5865F2] w-8 h-8 shrink-0" />
              <div className="text-left flex-grow">
                <p className="text-xs text-muted-foreground font-mono uppercase tracking-wider mb-1">
                  Discord Handle
                </p>
                <p className="text-xl font-bold text-foreground">{handle}</p>
              </div>
              <button
                onClick={handleCopy}
                data-testid="button-copy-discord"
                className="p-3 bg-muted hover:bg-muted/80 text-foreground rounded-sm transition-colors border border-border"
                aria-label="Copy Discord handle"
              >
                {copied ? (
                  <Check size={20} className="text-primary" />
                ) : (
                  <Copy size={20} />
                )}
              </button>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
};

// ------------------- FOOTER -------------------

const Footer = () => (
  <footer className="py-8 text-center border-t border-border/50 text-sm font-mono text-muted-foreground">
    <p>&copy; {new Date().getFullYear()} Nirmit. All rights reserved. &lt;/ EOF &gt;</p>
  </footer>
);

// ------------------- MAIN PAGE -------------------

export default function Home() {
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, {
    stiffness: 100,
    damping: 30,
    restDelta: 0.001,
  });

  return (
    <div className="bg-background text-foreground min-h-[100dvh] font-sans selection:bg-primary/30 selection:text-primary relative">
      <motion.div
        className="fixed top-0 left-0 right-0 h-1 bg-primary origin-left z-50"
        style={{ scaleX }}
      />

      <div className="fixed inset-0 opacity-[0.015] pointer-events-none z-50 bg-[url('data:image/svg+xml;base64,PHN2ZyB2aWV3Qm94PSIwIDAgMjAwIDIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48ZmlsdGVyIGlkPSJhIj48ZmVUdXJidWxlbmNlIHR5cGU9ImZyYWN0YWxOb2lzZSIgYmFzZUZyZXF1ZW5jeT0iMC42NSIgbnVtT2N0YXZlcz0iMyIgc3RpdGNoVGlsZXM9InN0aXRjaCIvPjwvZmlsdGVyPjxyZWN0IHdpZHRoPSIxMDAlIiBoZWlnaHQ9IjEwMCUiIGZpbHRlcj0idXJsKCNhKSIvPjwvc3ZnPg==')]"></div>

      <Hero />
      <About />
      <Categories />
      <Projects />
      <Skills />
      <Pricing />
      <RequestBot />
      <Contact />
      <Footer />
    </div>
  );
}
