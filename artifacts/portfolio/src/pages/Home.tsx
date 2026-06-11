import { useState, useEffect } from "react";
import { motion, useScroll, useSpring } from "framer-motion";
import { ChevronDown, Terminal, Server, Database, Code2, Copy, Check } from "lucide-react";
import { SiDiscord } from "react-icons/si";

// ------------------- COMPONENTS -------------------

const Hero = () => {
  return (
    <section id="hero" className="min-h-[100dvh] flex flex-col justify-center relative px-6 py-24 sm:px-12 md:px-24">
      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, ease: "easeOut" }}
        className="max-w-4xl mx-auto w-full z-10"
      >
        <div className="flex items-center gap-2 mb-6">
          <span className="h-px w-8 bg-primary"></span>
          <p className="text-primary font-mono text-sm tracking-wider uppercase">System Initialized</p>
        </div>
        
        <h1 className="text-5xl sm:text-7xl font-bold tracking-tight mb-6 text-foreground">
          Nirmit. <br />
          <span className="text-muted-foreground">Bot Architect.</span>
        </h1>
        
        <p className="text-lg sm:text-xl text-muted-foreground max-w-2xl font-mono leading-relaxed mb-10">
          I build custom, high-performance Discord bots in Python & Java. 
          From simple utilities to complex automated alliance management with SQL database support.
        </p>
        
        <div className="flex flex-wrap items-center gap-4">
          <a href="#contact" className="bg-primary text-primary-foreground hover:bg-primary/90 px-8 py-3 rounded-sm font-mono font-medium transition-colors">
            Initialize_Contact
          </a>
          <a href="#projects" className="border border-border hover:bg-muted px-8 py-3 rounded-sm font-mono font-medium transition-colors text-foreground">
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

      {/* Background Decor */}
      <div className="absolute top-1/4 right-[10%] w-64 h-64 bg-primary/10 rounded-full blur-[100px] -z-10 pointer-events-none"></div>
      <div className="absolute bottom-1/4 left-[10%] w-64 h-64 bg-secondary/10 rounded-full blur-[100px] -z-10 pointer-events-none"></div>
    </section>
  );
};

const About = () => {
  return (
    <section id="about" className="py-24 px-6 sm:px-12 md:px-24 bg-card/30 border-y border-border/50">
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
                I am a solo developer wandering server to server, offering bespoke bot solutions. 
                I don't rely on generic, one-size-fits-all bot templates. Every line of code is written 
                to serve the exact needs of your community.
              </p>
              <p>
                Whether it's complex moderation systems, seamless database integrations via SQL, 
                or specialized alliance management, I architecture robust tools that run quietly 
                and flawlessly in the background.
              </p>
            </div>
            
            <div className="grid grid-cols-2 gap-4">
              <div className="p-6 bg-card border border-border rounded-sm flex flex-col gap-3">
                <Code2 className="text-primary w-8 h-8" />
                <h3 className="text-foreground font-medium">Polyglot</h3>
                <p className="text-sm text-muted-foreground">Fluent in Python & Java for robust backend logic.</p>
              </div>
              <div className="p-6 bg-card border border-border rounded-sm flex flex-col gap-3">
                <Database className="text-secondary w-8 h-8" />
                <h3 className="text-foreground font-medium">Data-Driven</h3>
                <p className="text-sm text-muted-foreground">SQL database support for persistent, reliable data.</p>
              </div>
              <div className="p-6 bg-card border border-border rounded-sm flex flex-col gap-3">
                <Server className="text-primary w-8 h-8" />
                <h3 className="text-foreground font-medium">Server-Ready</h3>
                <p className="text-sm text-muted-foreground">Optimized for high-traffic environments and low latency.</p>
              </div>
              <div className="p-6 bg-card border border-border rounded-sm flex flex-col gap-3">
                <Terminal className="text-secondary w-8 h-8" />
                <h3 className="text-foreground font-medium">Custom Built</h3>
                <p className="text-sm text-muted-foreground">Tailored from the ground up for your specific use-case.</p>
              </div>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
};

const Projects = () => {
  const projects = [
    {
      title: "Personal Test Bot",
      server: "Private Sandbox",
      desc: "A personal bot built for practice and exploration. The most feature-rich bot in my portfolio.",
      tags: ["160+ Commands", "Various Categories", "Exploration"]
    },
    {
      title: "Giveaway Hangout — Music 1 & 2",
      server: "Giveaway Hangout",
      desc: "Developed two dedicated music bots for seamless audio streaming within the server.",
      tags: ["Music Playback", "Queue Management", "Controls"]
    },
    {
      title: "Giveaway Hangout — Multi-Purpose",
      server: "Giveaway Hangout",
      desc: "A versatile bot managing multiple facets of the server to keep the community engaged.",
      tags: ["Moderation", "Fun Commands", "Utilities"]
    },
    {
      title: "Clover",
      server: "Clover",
      desc: "Engineered for high-end server administration and automated management.",
      tags: ["Advanced Moderation", "Automated Alliance System"]
    },
    {
      title: "Lorevia Hotel",
      server: "Lorevia Hotel",
      desc: "A hospitality-themed moderation and community management system.",
      tags: ["Ticket System", "Welcome System", "Auto Announcements"]
    },
    {
      title: "Canvas Cafe",
      server: "Canvas Cafe",
      desc: "Community management with specialized alliance tooling.",
      tags: ["Moderation", "Alliance Management"]
    }
  ];

  return (
    <section id="projects" className="py-24 px-6 sm:px-12 md:px-24">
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
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.5, delay: i * 0.1 }}
                className="bg-card border border-border hover:border-primary/50 transition-colors p-6 flex flex-col group relative overflow-hidden"
              >
                <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity">
                  <Terminal size={48} />
                </div>
                
                <h3 className="text-xl font-bold text-foreground mb-1 relative z-10">{project.title}</h3>
                <p className="text-xs text-primary font-mono mb-4 relative z-10">@ {project.server}</p>
                <p className="text-sm text-muted-foreground flex-grow mb-6 relative z-10">{project.desc}</p>
                
                <div className="flex flex-wrap gap-2 relative z-10">
                  {project.tags.map((tag, j) => (
                    <span key={j} className="text-xs font-mono bg-muted text-muted-foreground px-2 py-1 rounded-sm">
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

const Skills = () => {
  const skills = ["Python", "Java", "SQL/Database", "Discord API", "Bot Architecture", "Async Processing", "Data Persistence", "Server Management"];
  
  return (
    <section className="py-24 px-6 sm:px-12 md:px-24 bg-card/30 border-y border-border/50 overflow-hidden relative">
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
      
      {/* Decorative background grid */}
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#80808012_1px,transparent_1px),linear-gradient(to_bottom,#80808012_1px,transparent_1px)] bg-[size:24px_24px] pointer-events-none"></div>
    </section>
  );
};

const Contact = () => {
  const [copied, setCopied] = useState(false);
  const handle = "@Nirmit1950";

  const handleCopy = () => {
    navigator.clipboard.writeText(handle);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <section id="contact" className="py-32 px-6 sm:px-12 md:px-24 relative">
      <div className="max-w-3xl mx-auto w-full text-center">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
        >
          <h2 className="text-4xl md:text-5xl font-bold mb-6 text-foreground tracking-tight">Ready for deployment?</h2>
          <p className="text-lg text-muted-foreground font-mono mb-12 max-w-xl mx-auto">
            Need a custom bot for your server? Reach out on Discord and let's architect a solution that fits your exact needs.
          </p>
          
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <div className="flex items-center bg-card border border-border px-6 py-4 rounded-sm w-full sm:w-auto max-w-sm gap-4">
              <SiDiscord className="text-[#5865F2] w-8 h-8 shrink-0" />
              <div className="text-left flex-grow">
                <p className="text-xs text-muted-foreground font-mono uppercase tracking-wider mb-1">Discord Handle</p>
                <p className="text-xl font-bold text-foreground">{handle}</p>
              </div>
              <button 
                onClick={handleCopy}
                className="p-3 bg-muted hover:bg-muted/80 text-foreground rounded-sm transition-colors border border-border"
                aria-label="Copy Discord handle"
              >
                {copied ? <Check size={20} className="text-primary" /> : <Copy size={20} />}
              </button>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
};

const Footer = () => {
  return (
    <footer className="py-8 text-center border-t border-border/50 text-sm font-mono text-muted-foreground">
      <p>&copy; {new Date().getFullYear()} Nirmit. All rights reserved. &lt;/ EOF &gt;</p>
    </footer>
  );
};

// ------------------- MAIN PAGE -------------------

export default function Home() {
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, {
    stiffness: 100,
    damping: 30,
    restDelta: 0.001
  });

  return (
    <div className="bg-background text-foreground min-h-[100dvh] font-sans selection:bg-primary/30 selection:text-primary relative">
      {/* Progress Bar */}
      <motion.div 
        className="fixed top-0 left-0 right-0 h-1 bg-primary origin-left z-50"
        style={{ scaleX }}
      />
      
      {/* Noise Texture */}
      <div className="fixed inset-0 opacity-[0.015] pointer-events-none z-50 bg-[url('data:image/svg+xml;base64,PHN2ZyB2aWV3Qm94PSIwIDAgMjAwIDIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48ZmlsdGVyIGlkPSJhIj48ZmVUdXJidWxlbmNlIHR5cGU9ImZyYWN0YWxOb2lzZSIgYmFzZUZyZXF1ZW5jeT0iMC42NSIgbnVtT2N0YXZlcz0iMyIgc3RpdGNoVGlsZXM9InN0aXRjaCIvPjwvZmlsdGVyPjxyZWN0IHdpZHRoPSIxMDAlIiBoZWlnaHQ9IjEwMCUiIGZpbHRlcj0idXJsKCNhKSIvPjwvc3ZnPg==')]"></div>

      <Hero />
      <About />
      <Projects />
      <Skills />
      <Contact />
      <Footer />
    </div>
  );
}
