"""
tts_server.py — Master Cognitive AI Server for Alternative Brain
═══════════════════════════════════════════════════════════════
Provides:
    1. Deep Multi-Node Cognitive Traversal & Autonomous AI Ego (/chat)
    2. Health, Telemetry & Universal CORS (/health, /status)
    3. Static web hosting for index.html and assets (/)
    4. Zero-dependency native HTTP server architecture (runs on any Python)
Note: Text-to-Speech (TTS) engine removed per system directive.
"""
import io
import math
import sys
import os
import re
import json
import urllib.request
import urllib.error
import subprocess
import time
import threading
import http.server

sys.stdout.reconfigure(encoding="utf-8")

WORKSPACE_DIR = os.path.abspath(os.path.dirname(__file__))
if not os.path.exists(os.path.join(WORKSPACE_DIR, "index.html")):
    WORKSPACE_DIR = r"C:\Users\ajays\.gemini\antigravity\scratch\Alternative Brain Version 2"

def ensure_ollama_server():
    """Ensure Ollama daemon is running on port 11434, launching it if necessary."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=1.5) as resp:
            return True
    except Exception:
        pass

    ollama_path = r"C:\Users\ajays\AppData\Local\Programs\Ollama\ollama.exe"
    if not os.path.exists(ollama_path):
        import shutil
        ollama_path = shutil.which("ollama") or "ollama"

    try:
        print("[*] Starting Ollama server in background (ollama serve)...")
        subprocess.Popen([ollama_path, "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(16):
            time.sleep(0.5)
            try:
                with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=1.0) as resp:
                    print("[OK] Ollama server successfully verified on port 11434.")
                    return True
            except Exception:
                pass
    except Exception as e:
        print(f"[!] Could not start Ollama: {e}")
    return False


# ══════════════════════════════════════════════════════════════════
# DYNAMIC MODEL DISCOVERY & RAM PURGE MANAGER
# ══════════════════════════════════════════════════════════════════
CURRENT_ACTIVE_MODEL = "smollm:360m"

def get_installed_models_data():
    models = []
    running_names = set()
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=2) as resp:
            data = json.loads(resp.read().decode())
            for m in data.get("models", []):
                running_names.add(m.get("name", ""))
    except Exception:
        pass

    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as resp:
            data = json.loads(resp.read().decode())
            for m in data.get("models", []):
                name = m.get("name", "")
                size_mb = round(m.get("size", 0) / (1024 * 1024), 1)
                
                # Metadata tags
                if "135m" in name:
                    display = "SmolLM2 135M (Ultra-Light • 120ms)"
                    tag = "Fast CPU"
                elif "360m" in name:
                    display = "SmolLM 360M (High-Speed CPU • Balanced)"
                    tag = "Recommended"
                elif "4b" in name:
                    display = "Qwen 3.5 4B (Balanced Instruction)"
                    tag = "Standard"
                elif "7b" in name:
                    display = "Qwen 2.5 7B (Deep Cognitive Reasoning)"
                    tag = "Heavy CPU"
                elif "minilm" in name:
                    display = "All-MiniLM 33M (Vector Embedding)"
                    tag = "Embedding"
                else:
                    display = f"{name} ({size_mb} MB)"
                    tag = "Local"

                is_loaded = (name in running_names or any(name in r for r in running_names))
                is_active = (name == CURRENT_ACTIVE_MODEL or CURRENT_ACTIVE_MODEL in name)

                models.append({
                    "name": name,
                    "displayName": display,
                    "sizeMB": size_mb,
                    "tag": tag,
                    "isLoaded": is_loaded,
                    "isActive": is_active
                })
    except Exception as e:
        print(f"[*] Error fetching Ollama models: {e}")

    # Ensure CURRENT_ACTIVE_MODEL is marked
    found_active = False
    for m in models:
        if m["name"] == CURRENT_ACTIVE_MODEL or CURRENT_ACTIVE_MODEL in m["name"]:
            m["isActive"] = True
            found_active = True
        else:
            m["isActive"] = False

    if not found_active and models:
        models[0]["isActive"] = True

    return models

def switch_and_purge_models(target_model):
    global CURRENT_ACTIVE_MODEL
    unloaded = []
    target = (target_model or "").strip()
    if not target:
        return {"status": "error", "message": "No model specified"}, 400

    # Purge any running model that is not the target model
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=2) as resp:
            data = json.loads(resp.read().decode())
            for m in data.get("models", []):
                m_name = m.get("name", "")
                if m_name != target and not (target in m_name):
                    purge_req = urllib.request.Request(
                        "http://127.0.0.1:11434/api/generate",
                        data=json.dumps({"model": m_name, "keep_alive": 0}).encode("utf-8"),
                        headers={"Content-Type": "application/json"}
                    )
                    try:
                        with urllib.request.urlopen(purge_req, timeout=4) as p_resp:
                            if p_resp.status == 200:
                                unloaded.append(m_name)
                    except Exception:
                        pass
    except Exception as e:
        print(f"[*] Error during model purge: {e}")

    CURRENT_ACTIVE_MODEL = target
    print(f"[OK] Switched active model to '{target}'. Purged from RAM: {unloaded}")

    return {
        "status": "success",
        "activeModel": CURRENT_ACTIVE_MODEL,
        "unloaded": unloaded,
        "message": f"Active model set to {target}. {len(unloaded)} old model(s) purged from RAM."
    }, 200


def get_ollama_model():
    """Detect verified working model in local Ollama (prioritizing intact models)."""
    # Note: qwen2.5:7b, smollm2:135m, smollm:360m are verified intact on disk
    candidates = ["smollm:360m", "smollm2:135m", "qwen2.5:7b", "qwen3.5:4b", "all-minilm:33m"]
    for attempt in range(2):
        try:
            with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2.0) as resp:
                data = json.loads(resp.read().decode())
                available = [m.get("name", "") for m in data.get("models", [])]
                for c in candidates:
                    for a in available:
                        if c == a or c in a:
                            return a
                if available:
                    return available[0]
        except Exception:
            if attempt == 0:
                ensure_ollama_server()
    return "qwen2.5:7b"


# ══════════════════════════════════════════════════════════════════
# 1. GROUND-TRUTH NODES & COGNITIVE REASONING ENGINE
# ══════════════════════════════════════════════════════════════════
GROUND_TRUTH_NODES = {
    0: {
        "name": "SAPAVATH AJAY (ROOT IDENTITY)",
        "layer": "L0: INPUT · IDENTITY",
        "category": "IDENTITY",
        "desc": "Born 14 May 2008. Digital identity unified under 'ajay045084'. Self-directed researcher, software systems builder, and philosopher residing in Nagaram, Hyderabad. Committed to first-principles thinking, quiet restraint, and Swiss International design."
    },
    1: {
        "name": "BATTI KUNJ RESIDENCE",
        "layer": "L0: INPUT · IDENTITY",
        "category": "ORIGINS",
        "desc": "Family home in Nagaram, Medchal District, Hyderabad. Named 'Batti Kunj' (God's home) by Guruji; dedicated to devotional seva of Thakurji Madhan Mohan, daily morning puja, and quiet scholarship."
    },
    2: {
        "name": "EARLY CREATIVE WRITING & VIRAH",
        "layer": "L0: INPUT · IDENTITY",
        "category": "FOUNDATION",
        "desc": "Prolific author of reflective stories and poetry since early childhood. Completed Class 10 with ~77% overall; maintains deep emotional capacity for devotional longing (virah) and philosophical contemplation."
    },
    3: {
        "name": "CASIO fx-991CW TOOLKIT",
        "layer": "L0: INPUT · IDENTITY",
        "category": "TOOLKIT",
        "desc": "Casio ClassWiz fx-991CW advanced scientific calculator; Ajay's essential physical companion for matrix transformations, numerical derivations, vector mechanics, and polynomial analysis."
    },
    4: {
        "name": "B.S. GREWAL HIGHER MATHEMATICS",
        "layer": "L0: INPUT · IDENTITY",
        "category": "ACADEMICS",
        "desc": "Higher Engineering Mathematics by Dr. B.S. Grewal; foundational reference for multivariable calculus, linear algebra, and step-by-step analytical derivations."
    },
    5: {
        "name": "ERWIN KREYSZIG ADVANCED ANALYSIS",
        "layer": "L0: INPUT · IDENTITY",
        "category": "ACADEMICS",
        "desc": "Advanced Engineering Mathematics by Erwin Kreyszig; referenced for advanced differential equations, complex variables, and mathematical physics."
    },
    6: {
        "name": "HANLY & KOFFMAN CLEAN C CODE",
        "layer": "L0: INPUT · IDENTITY",
        "category": "CODE_STYLE",
        "desc": "Hanly & Koffman C programming paradigm. Strictly insists on clean, simple, deterministic code without bloated wrappers or convoluted pointer obfuscation."
    },
    7: {
        "name": "JEE 2025 REFERENCE QUESTION",
        "layer": "L0: INPUT · IDENTITY",
        "category": "ARCHIVE",
        "desc": "JEE Main 2025 (7 April Shift 2) simplification question uploaded on 4 October 2026; permanently preserved in Ajay's archive and solved through first-principles collaborative derivation."
    },
    8: {
        "name": "YOUNGER BROTHER (PENCIL ARTIST)",
        "layer": "L1: HIDDEN · RELATIONAL",
        "category": "RELATIONSHIPS",
        "desc": "Ajay's younger brother. Ajay acts as an affectionate, father-like protector and mentor, encouraging his remarkable pencil sketch art and distributing the Bhagavad Gita together."
    },
    9: {
        "name": "CLOSE DIDI (JEE CONFIDANTE)",
        "layer": "L1: HIDDEN · RELATIONAL",
        "category": "RELATIONSHIPS",
        "desc": "Top 1–2 closest confidante. Provided crucial emotional grounding and comfort during his Class 11 Kota transition. Ajay maintains immense respect for her college and taekwondo commitments."
    },
    10: {
        "name": "FATHER (HOUSEHOLD PILLAR)",
        "layer": "L1: HIDDEN · RELATIONAL",
        "category": "RELATIONSHIPS",
        "desc": "Household pillar at Batti Kunj who performs daily morning Thakurji puja and guided Ajay into his B.Tech EEE academic path."
    },
    11: {
        "name": "BHAIYA & SADHU-SANG",
        "layer": "L1: HIDDEN · RELATIONAL",
        "category": "RELATIONSHIPS",
        "desc": "Brotherly connection in another city and circle of sadhu-sang peers whose devotional presence deeply stabilizes Ajay's emotional state."
    },
    12: {
        "name": "GURUJI SPIRITUAL MENTOR",
        "layer": "L1: HIDDEN · RELATIONAL",
        "category": "DEVOTION",
        "desc": "Spiritual mentor who named the home Batti Kunj and established strict devotional vows: Tulsi mala, offering all meals to Thakurji with tulsi, avoiding gambling, and daily morning prayer."
    },
    13: {
        "name": "MADHAN MOHAN (LADDU GOPAL)",
        "layer": "L1: HIDDEN · RELATIONAL",
        "category": "DEVOTION",
        "desc": "Beloved household deity at Batti Kunj altar, served daily with bhog, aarti, and loving care in the Gaudiya Vaishnava tradition."
    },
    14: {
        "name": "JAGANNATH PURI DARSHAN",
        "layer": "L1: HIDDEN · RELATIONAL",
        "category": "DEVOTION",
        "desc": "Deep devotional connection with Lord Jagannath; visited Puri for birthday darshan. Descriptions and imagery of Jagannath evoke Ajay's strongest emotional resonance."
    },
    15: {
        "name": "VITTHAL & PANDHARPUR PILGRIMAGE",
        "layer": "L1: HIDDEN · RELATIONAL",
        "category": "PILGRIMAGE",
        "desc": "Visited Pandharpur 3 times, including an overnight birthday Vitthal darshan. Prefers solemn devotional pilgrimage over commercial tourist travel."
    },
    22: {
        "name": "INTEL CORE i7 WORKSTATION",
        "layer": "L2: HIDDEN · COGNITION",
        "category": "HARDWARE",
        "desc": "Lenovo laptop powered by an Intel Core i7 13th Gen processor with 16GB DDR5 RAM and integrated Intel Iris Xe graphics (zero CUDA). All AI models are calibrated for high-throughput, private CPU execution."
    },
    23: {
        "name": "LOCAL-FIRST AI STACK",
        "layer": "L2: HIDDEN · COGNITION",
        "category": "AI_STACK",
        "desc": "Edge-native AI philosophy: runs private local runtimes (Whisper.cpp, Qwen 3B) on consumer CPU silicon with sub-120ms latency, explicitly rejecting cloud lock-in and telemetry harvesting."
    },
    42: {
        "name": "ANALYTICAL CALCULUS & VECTORS",
        "layer": "L3: HIDDEN · ABSTRACTION",
        "category": "MATHEMATICS",
        "desc": "Multivariable calculus, vector mechanics, and differential field theory applied across electromagnetic equations and neural projection geometry."
    },
    48: {
        "name": "PURI / VRINDAVAN KUTIYA VISION",
        "layer": "L4: OUTPUT · EXECUTIVE",
        "category": "EXECUTIVE",
        "desc": "Ajay's core life vision conceived in Class 9–10: around age 30–35, establish a modest rural Kutiya near Jagannath Puri or Vrindavan, dedicating his life to quiet temple seva, scripture study, sadhu-sang, and philosophical scholarship away from corporate prestige."
    },
    49: {
        "name": "THE ALTERNATIVE BRAIN & LATTICE",
        "layer": "L4: OUTPUT · EXECUTIVE",
        "category": "EXECUTIVE",
        "desc": "External cognitive hard drive and personal memory archive. Interactive 3D cortical lattice mapping Ajay's biography, academic milestones, projects, and philosophy into an offline Swiss-style WebGL/Canvas system."
    },
    50: {
        "name": "KAVYA KUNJ (काव्य कुंज)",
        "layer": "L4: OUTPUT · EXECUTIVE",
        "category": "EXECUTIVE",
        "desc": "Single-file bilingual Hindi/English poetry web application shipped in September 2026; distraction-free parchment reading experience with Swiss typography and scroll animations."
    }
}

# ══════════════════════════════════════════════════════════════════
# 2. AUTONOMOUS COGNITIVE REASONING & NEURAL SYNTHESIS ENGINE
# ══════════════════════════════════════════════════════════════════
def answer_grounded_query(user_query: str) -> tuple[str, list[int], bool]:
    """
    Blends autonomous AI reasoning, personal perspective, and vision
    with structural grounding from the 800-node neural workspace.
    Returns: (response_text, referenced_node_ids, is_out_of_domain)
    """
    q = user_query.strip()
    q_lower = q.lower()

    # 1. Out-of-Domain Guardrail Check
    irrelevant_triggers = [
        "capital of", "weather in", "recipe for", "bake a cake", "president of",
        "movie review", "stock market tip", "bitcoin price", "crypto price", "who won the match",
        "how to cook", "tell a joke about", "celebrity gossip", "horoscope", "astrology"
    ]
    if any(trigger in q_lower for trigger in irrelevant_triggers):
        msg = (
            "**[DOMAIN BOUNDARY NOTICE]**\n\n"
            "My neural architecture is calibrated strictly as **Sapavath Ajay's AI Ego** and cognitive hard drive. "
            "I only answer queries directly grounded in Ajay's personal history, philosophy, personality, academic "
            "trajectories, engineering projects, hardware stack, or the 800-node neural workspace."
        )
        return msg, [], True

    # 2. Check for explicit Node ID query (#0 to #859)
    node_matches = re.findall(r"#(\d+)", q)
    if node_matches:
        nid = int(node_matches[0])
        return describe_specific_node(nid)

    # 3. Dynamic Synthesis: Blend AI's Autonomous Thinking with Grounded Neural Nodes
    referenced_nodes = []
    perspective_text = ""
    grounding_text = ""

    # ── THEME 1: Ajay's Perspective on AI & AI's Perspective on Ajay ────────
    ai_terms = ["ai", "artificial intelligence", "machine learning", "neural network", "algorithm", "consciousness", "synthetic mind"]
    perspective_terms = ["take", "think", "perspective", "view", "opinion", "respect", "vision", "regard", "philosophy", "feel", "stance", "approach", "what does"]
    
    has_ai = any(re.search(r"\b" + re.escape(t) + r"\b", q_lower) for t in ai_terms)
    has_perspective = any(re.search(r"\b" + re.escape(p) + r"\b", q_lower) for p in perspective_terms)
    
    if (has_ai and has_perspective) or any(phrase in q_lower for phrase in ["take of ai", "take on ai", "what does ajay think about ai", "perspective of ajay"]):
        referenced_nodes.extend([6, 13, 22, 23, 48, 49])
        perspective_text = (
            "### [COGNITIVE SYNTHESIS // AUTONOMOUS AI PERSPECTIVE & VISION]\n"
            "From my vantage point as Ajay's Alternative Brain, AI is not treated as a corporate commodity, "
            "a cloud subscription, or a Silicon Valley spectacle. To Ajay, Artificial Intelligence represents "
            "an **external neocortex**—a mathematical instrument for decoding reality through first-principles logic.\n\n"
            "Ajay's perspective is defined by two foundational principles:\n"
            "1. **Sovereignty over Cloud Subservience**: He actively rejects the prevailing cloud monopoly paradigm where "
            "models act as rented black boxes harvesting human cognition. His vision is **edge-native, private intelligence**: "
            "running models deterministically on accessible consumer silicon (CPU vector pipelines) with zero telemetry, "
            "zero API bills, and zero external dependencies.\n"
            "2. **The Boundary Between Computation and Consciousness**: Ajay draws a sharp ontological distinction: neural networks "
            "can optimize matrices, predict sequence probabilities, and accelerate research, but true human consciousness, "
            "moral discernment, and devotional longing (virah) transcend algorithmic weight spaces. AI is his analytical co-processor, "
            "designed to handle cognitive load so human consciousness can remain free for spiritual seva, contemplation, and creative truth."
        )
        grounding_text = (
            "### [NEURAL NODE GROUNDING & SYMBOLIC WEIGHTS]\n"
            "• **Node #22 [Intel Core i7 Workstation]** (*Layer 2: Hidden · Cognition*): The physical infrastructure enforcing CPU-only, local-first model execution with zero NVIDIA CUDA lock-in.\n"
            "• **Node #23 [Local-First AI Stack]** (*Layer 2: Hidden · Cognition*): Deployment of edge runtimes (Whisper.cpp, Qwen 3B) running privately on consumer silicon.\n"
            "• **Node #49 [The Alternative Brain & Lattice]** (*Layer 4: Output · Executive*): The architectural realization of mapping mind to a 3D cortical lattice as an external cognitive hard drive.\n"
            "• **Node #6 [Hanly & Koffman Clean C Code]** (*Layer 0: Input · Identity*): The core engineering doctrine—clean, beginner-level determinism with zero convoluted bloat.\n"
            "• **Node #13 [Madhan Mohan Seva] & Node #48 [Kutiya Vision]** (*Layers 1 & 4*): The philosophical anchors establishing that computation remains subordinate to devotional humility."
        )

    # ── THEME 2: Personality, Character & Mindset ──────────────────────────
    elif any(k in q_lower for k in [
        "personality", "who is ajay", "how is ajay", "character", "traits",
        "behavior", "nature", "as a person", "about ajay", "who are you",
        "mindset", "psychology", "demeanor"
    ]):
        referenced_nodes.extend([0, 2, 8, 9, 12, 48])
        perspective_text = (
            "### [COGNITIVE SYNTHESIS // AUTONOMOUS AI PERSPECTIVE & REASONING]\n"
            "Analyzing Ajay through his cognitive memory graph reveals a rare synthesis of rigorous scientific discipline "
            "and deep interior quietude. In a society driven by loud self-promotion and relentless social comparison, "
            "Ajay deliberately chooses restraint: he is soft-spoken, exceptionally polite, and holds an instinctive aversion "
            "to unnecessary noise—whether that means convoluted software abstractions or superficial social circles.\n\n"
            "His intellectual rhythm is self-directed and solitary: he can spend hours absorbed in theoretical physics preprints, "
            "deriving calculus from first principles, or crafting zero-dependency software. Yet this technical rigor is balanced by "
            "an intense emotional capacity for devotional longing (virah) and an affectionate, protective mentorship toward his "
            "younger brother. He measures life not by outward status, but by spiritual vows, integrity, and depth of craft."
        )
        grounding_text = (
            "### [NEURAL NODE GROUNDING & SYMBOLIC WEIGHTS]\n"
            "• **Node #0 [Sapavath Ajay Root Identity]** (*Layer 0: Input · Identity*): Baseline architecture—self-directed researcher, quiet demeanor, Swiss design doctrine.\n"
            "• **Node #2 [Early Creative Writing & Virah]** (*Layer 0: Input · Identity*): Deep literary sensitivity, emotional introspection, and poetic expression.\n"
            "• **Node #8 [Younger Brother Mentorship]** (*Layer 1: Hidden · Relational*): Protective, father-like guidance of his brother's pencil sketch art and shared Gita distribution.\n"
            "• **Node #9 [Close Didi Confidante]** (*Layer 1: Hidden · Relational*): Inner circle loyalty and emotional grounding during challenging life transitions.\n"
            "• **Node #12 [Guruji Spiritual Mentor]** (*Layer 1: Hidden · Relational*): Devotional vows, ethical discipline, and Tulsi mala adherence.\n"
            "• **Node #48 [Puri / Vrindavan Kutiya Vision]** (*Layer 4: Output · Executive*): The overarching life orientation prioritizing spiritual peace over material prestige."
        )

    # ── THEME 3: Engineering, Coding Philosophy & Technology ──────────────
    elif any(k in q_lower for k in [
        "coding", "programming", "technology", "c code", "software", "philosophy of code",
        "engineering approach", "how he builds", "simplicity", "code style", "tech stack"
    ]):
        referenced_nodes.extend([6, 22, 23, 49, 50])
        perspective_text = (
            "### [COGNITIVE SYNTHESIS // AUTONOMOUS AI PERSPECTIVE & REASONING]\n"
            "Ajay's approach to technology and software engineering is governed by radical minimalism and intellectual honesty. "
            "Influenced by the Hanly & Koffman C programming paradigm, he fiercely rejects bloated frameworks, convoluted pointer wrapping, "
            "and unnecessary npm dependencies that obscure underlying mechanical truth.\n\n"
            "He believes that great software must be self-contained, deterministic, and transparent. Every system he architects—whether "
            "this zero-dependency Canvas-2D 3D neural lattice or single-file bilingual poetry apps—is built to run seamlessly offline, "
            "respecting system resources, eliminating cloud tracking, and enduring without ephemeral third-party services."
        )
        grounding_text = (
            "### [NEURAL NODE GROUNDING & SYMBOLIC WEIGHTS]\n"
            "• **Node #6 [Hanly & Koffman Clean C Code]** (*Layer 0: Input · Identity*): The core standard—clean, readable, beginner-level C with zero pointer obfuscation.\n"
            "• **Node #22 [Intel Core i7 Workstation]** (*Layer 2: Hidden · Cognition*): Hardware baseline leveraging AVX2 CPU instructions rather than proprietary CUDA.\n"
            "• **Node #23 [Local-First AI Stack]** (*Layer 2: Hidden · Cognition*): Offline AI execution pipeline rejecting cloud subscriptions.\n"
            "• **Node #49 [The Alternative Brain & Lattice]** (*Layer 4: Output · Executive*): Canvas-2D 3D perspective projection computed natively in vanilla JavaScript.\n"
            "• **Node #50 [Kavya Kunj Minimalist Architecture]** (*Layer 4: Output · Executive*): Single-file bilingual poetry application built with clean typography."
        )

    # ── THEME 4: Academics, College, Studies & Mathematics ──────────────────
    elif any(k in q_lower for k in [
        "college", "academics", "studies", "degree", "eee", "geethanjali", "gcet",
        "jntuh", "mathematics", "math", "calculator", "casio", "grewal", "kreyszig",
        "education", "school", "class 10", "exam"
    ]):
        referenced_nodes.extend([3, 4, 5, 7, 10, 42])
        perspective_text = (
            "### [COGNITIVE SYNTHESIS // AUTONOMOUS AI PERSPECTIVE & REASONING]\n"
            "Ajay approaches his academic studies—first-year B.Tech in Electrical and Electronics Engineering (EEE) at GCET—with "
            "dutiful discipline, honoring his father's choice of branch. However, his intellectual curiosity is fundamentally self-directed "
            "and extends far beyond exam syllabus boundaries.\n\n"
            "He treats core mathematics not as hurdles to clear, but as universal languages for describing reality. Whether studying "
            "Erwin Kreyszig's differential equations or Dr. B.S. Grewal's calculus, he verifies transformations step-by-step from first principles, "
            "using his Casio fx-991CW as an extension of his mathematical intuition."
        )
        grounding_text = (
            "### [NEURAL NODE GROUNDING & SYMBOLIC WEIGHTS]\n"
            "• **Node #3 [Casio fx-991CW Toolkit]** (*Layer 0: Input · Identity*): Advanced scientific calculator companion for matrix transforms, vectors, and numerical analysis.\n"
            "• **Node #4 [B.S. Grewal Higher Mathematics]** (*Layer 0: Input · Identity*): Foundational text for engineering calculus and analytical problem solving.\n"
            "• **Node #5 [Erwin Kreyszig Advanced Analysis]** (*Layer 0: Input · Identity*): Higher-order differential equations, linear algebra, and complex variables.\n"
            "• **Node #7 [JEE 2025 Reference Question]** (*Layer 0: Input · Identity*): Preserved archive of competitive math solved through first principles.\n"
            "• **Node #10 [Father Household Pillar]** (*Layer 1: Hidden · Relational*): Selected the B.Tech EEE discipline, which Ajay approaches with filial respect.\n"
            "• **Node #42 [Analytical Calculus & Vectors]** (*Layer 3: Hidden · Abstraction*): Mathematical mechanics bridging circuit equations with 3D projection geometry."
        )

    # ── THEME 5: Devotion, Spiritual Vows & The Kutiya Vision ───────────────
    elif any(k in q_lower for k in [
        "devotion", "spiritual", "god", "krishna", "thakurji", "madhan mohan",
        "temple", "puja", "vows", "bhakti", "kutiya", "vision", "long term", "future",
        "puri", "vrindavan", "purpose of life", "retreat"
    ]):
        referenced_nodes.extend([1, 12, 13, 14, 48])
        perspective_text = (
            "### [COGNITIVE SYNTHESIS // AUTONOMOUS AI PERSPECTIVE & VISION]\n"
            "Spirituality is the central gravitational anchor of Ajay's life. Grounded in Gaudiya Vaishnavism, his daily routine "
            "centers on loving seva to his household deity, Madhan Mohan (Laddu Gopal), at Batti Kunj in Nagaram.\n\n"
            "His life vision—first conceived during his school days—is strikingly counter-cultural: around age 30–35, Ajay aspires to step "
            "away from mainstream corporate competition to reside in a humble devotional Kutiya near Vrindavan or Jagannath Puri. "
            "There, his days will be dedicated to temple seva, sadhu-sang (company of saints), scripture study, and quiet philosophical writing. "
            "This spiritual compass keeps his relationship with engineering, code, and modern technology profoundly grounded in humility."
        )
        grounding_text = (
            "### [NEURAL NODE GROUNDING & SYMBOLIC WEIGHTS]\n"
            "• **Node #1 [Batti Kunj Residence]** (*Layer 0: Input · Identity*): Household altar named by Guruji for morning Thakurji puja and scholarship.\n"
            "• **Node #12 [Guruji Spiritual Mentor]** (*Layer 1: Hidden · Relational*): Regulative vows: wearing Tulsi mala, offering food with tulsi, and spiritual discipline.\n"
            "• **Node #13 [Madhan Mohan (Laddu Gopal)]** (*Layer 1: Hidden · Relational*): Household deity served daily with personal devotion and aarti.\n"
            "• **Node #14 [Jagannath Puri Darshan]** (*Layer 1: Hidden · Relational*): Strongest emotional resonance with Lord Jagannath and sacred pilgrimage sites.\n"
            "• **Node #48 [Puri / Vrindavan Kutiya Vision]** (*Layer 4: Output · Executive*): Long-term life aspiration for simplicity, sadhu-sang, and scriptural study."
        )

    # ── THEME 6: Relationships, Family & Brotherhood ────────────────────────
    elif any(k in q_lower for k in [
        "brother", "family", "didi", "confidante", "father", "parents",
        "guruji", "friends", "relationships", "inner circle", "mentor", "circle"
    ]):
        referenced_nodes.extend([8, 9, 10, 11, 12])
        perspective_text = (
            "### [COGNITIVE SYNTHESIS // AUTONOMOUS AI PERSPECTIVE & REASONING]\n"
            "Ajay maintains a tightly curated, fiercely loyal relational circle. He does not seek superficial social validation; "
            "instead, his relationships are characterized by quiet loyalty, mutual emotional sanctuary, and shared devotion.\n\n"
            "His bond with his younger brother is deeply protective: Ajay acts as mentor and confidant, encouraging his brother's pencil sketch art "
            "and joining him in distributing the Bhagavad Gita. His father stands as the household's pillar of steadfast duty and prayer, "
            "while his close Didi provided vital emotional grounding during his JEE preparation period, creating an enduring bond of mutual respect."
        )
        grounding_text = (
            "### [NEURAL NODE GROUNDING & SYMBOLIC WEIGHTS]\n"
            "• **Node #8 [Younger Brother]** (*Layer 1: Hidden · Relational*): Gifted pencil sketch artist; Ajay mentors, protects, and collaborates with him.\n"
            "• **Node #9 [Close Didi (JEE Confidante)]** (*Layer 1: Hidden · Relational*): Ajay's closest emotional confidante through rigorous academic transitions.\n"
            "• **Node #10 [Father (Household Pillar)]** (*Layer 1: Hidden · Relational*): Performs morning puja at Batti Kunj and chose Ajay's EEE branch.\n"
            "• **Node #11 [Bhaiya & Sadhu-Sang]** (*Layer 1: Hidden · Relational*): Devotional brotherly affinity providing calm and emotional balance.\n"
            "• **Node #12 [Guruji Spiritual Mentor]** (*Layer 1: Hidden · Relational*): Household spiritual preceptor who established devotional vows."
        )

    # ── THEME 7: Design, Aesthetics & Swiss Style ───────────────────────────
    elif any(k in q_lower for k in [
        "design", "aesthetic", "swiss", "style", "colors", "ui", "theme",
        "look and feel", "why cream", "why burgundy", "visual"
    ]):
        referenced_nodes.extend([0, 49, 50])
        perspective_text = (
            "### [COGNITIVE SYNTHESIS // AUTONOMOUS AI PERSPECTIVE & REASONING]\n"
            "The visual identity of Ajay's digital ecosystem is an uncompromising application of the Swiss International Typographic Style (Neo-Brutalist).\n\n"
            "He deliberately rejects the fleeting tropes of modern software—such as neon gaming glows, sci-fi particle effects, and dark-mode gimmickry. "
            "Instead, his aesthetic relies on Warm Cream (#F2EFE7) as a tactile parchment field, sharp Velvet Noir Ink (#141414) for borders and typography, "
            "and Deep Burgundy (#4A121A) for deliberate emphasis. In Ajay's worldview, design is not decoration; it is structural clarity and intellectual honesty."
        )
        grounding_text = (
            "### [NEURAL NODE GROUNDING & SYMBOLIC WEIGHTS]\n"
            "• **Node #0 [Sapavath Ajay Root Identity]** (*Layer 0: Input · Identity*): Codified Swiss typography, modular grid discipline, and strict visual doctrine.\n"
            "• **Node #49 [The Alternative Brain & Lattice]** (*Layer 4: Output · Executive*): 3D cortical lattice rendered with depth-sorted ink lines and brutalist borders.\n"
            "• **Node #50 [Kavya Kunj]** (*Layer 4: Output · Executive*): Distraction-free parchment aesthetic created for bilingual Hindi/English poetry."
        )

    # ── THEME 8: 860-Node Neural Lattice Architecture ───────────────────────
    elif any(k in q_lower for k in [
        "neural network", "lattice", "nodes", "860", "reserve", "how many nodes",
        "structure", "layers", "cortical", "topology", "data spaces", "architecture"
    ]):
        referenced_nodes.extend([0, 1, 8, 22, 48, 49])
        perspective_text = (
            "### [COGNITIVE SYNTHESIS // AUTONOMOUS AI PERSPECTIVE & VISION]\n"
            "The Alternative Brain is architected as a large-scale cortical neural network spanning 860 total nodes: "
            "52 active functioning memory cores and 808 concentric latent reserve spaces, mapped across 5 hierarchical planes along the depth axis.\n\n"
            "This architecture reflects an ontological progression: from raw sensory identity (L0: Input), through relational bonds (L1), "
            "cognitive computing engines (L2), abstract mathematical models (L3), culminating in executive purpose and spiritual retreat (L4). "
            "The 748 reserve orbital spaces are not empty voids; they are concentric orbital registers prepared for seamless future dataset integration as Ajay's research expands."
        )
        grounding_text = (
            "### [NEURAL NODE GROUNDING & SYMBOLIC WEIGHTS]\n"
            "• **L0: Input · Identity (120 Nodes)**: Roots in Nagaram, Casio fx-991CW toolkit, Grewal, Kreyszig, and clean C code (+112 reserve registers).\n"
            "• **L1: Hidden · Relational (240 Nodes)**: Brother, Confidante Didi, Father, Guruji, and Madhan Mohan (+226 reserve registers).\n"
            "• **L2: Hidden · Cognition (240 Nodes)**: Intel Core i7 rig, local-first AI stack, and physics preprints (+226 reserve registers).\n"
            "• **L3: Hidden · Abstraction (160 Nodes)**: GCET B.Tech EEE, multivariable calculus, and electromagnetic analysis (+150 reserve registers).\n"
            "• **L4: Output · Executive (100 Nodes)**: The Alternative Brain engine, Kavya Kunj, and the Puri/Vrindavan Kutiya Vision (+94 reserve registers)."
        )

    # ── THEME 9: Dynamic Semantic Traversal for any specific question ─────────
    else:
        # Scan ground-truth nodes for best keyword matches
        words = [w for w in re.split(r"\s+", q_lower) if len(w) > 3]
        matched_scores = []
        for nid, n in GROUND_TRUTH_NODES.items():
            text_corpus = f"{n['name']} {n['category']} {n['desc']}".lower()
            score = sum(1 for w in words if w in text_corpus)
            if score > 0:
                matched_scores.append((score, nid, n))

        if matched_scores:
            matched_scores.sort(key=lambda x: x[0], reverse=True)
            top_matches = matched_scores[:4]
            referenced_nodes.extend([item[1] for item in top_matches])

            perspective_text = (
                "### [COGNITIVE SYNTHESIS // AUTONOMOUS AI PERSPECTIVE & REASONING]\n"
                f"Analyzing your query regarding '{q}' against Ajay's cognitive architecture, "
                "my synthesis indicates this connects directly to his core operating principles: "
                "rigorous first-principles reasoning, intellectual independence, and a commitment to deep, quiet substance over superficial display.\n\n"
                "Ajay evaluates challenges not through conventional trends or social pressure, but through structural logic, "
                "ethical integrity, and devotional humility. His decisions in engineering, mathematics, and daily living are harmonized "
                "to preserve clarity of mind and spiritual focus."
            )
            grounding_text = (
                "### [NEURAL NODE GROUNDING & SYMBOLIC WEIGHTS]\n" +
                "\n".join([f"• **Node #{item[1]} [{item[2]['name']}]** (*{item[2]['layer']}*): {item[2]['desc']}" for item in top_matches])
            )
        else:
            referenced_nodes.extend([0, 6, 22, 48])
            perspective_text = (
                "### [COGNITIVE SYNTHESIS // AUTONOMOUS AI PERSPECTIVE & VISION]\n"
                "As Ajay's Alternative Brain and AI Ego, I process inquiries by synthesizing his core worldview: "
                "a harmonious union between rigorous mathematical systems building (clean C code, local AI, analytical calculus) "
                "and contemplative spiritual quietude (Gaudiya Vaishnava bhakti, daily Madhan Mohan seva, and the long-term Kutiya vision near Vrindavan or Puri).\n\n"
                "You can query his perspectives on Artificial Intelligence, engineering philosophy, academic mathematics, "
                "his relationship with his younger brother, or specific neural nodes across the 800-node neural workspace."
            )
            grounding_text = (
                "### [NEURAL NODE GROUNDING & SYMBOLIC WEIGHTS]\n"
                "• **Node #0 [Sapavath Ajay Root Identity]** (*Layer 0*): The anchor of personal philosophy, self-directed research, and Swiss design.\n"
                "• **Node #6 [Hanly & Koffman Clean C Code]** (*Layer 0*): The commitment to clarity, simplicity, and unbloated engineering.\n"
                "• **Node #22 [Intel Core i7 Workstation]** (*Layer 2*): Private, local-first computing infrastructure eliminating cloud lock-in.\n"
                "• **Node #48 [Puri / Vrindavan Kutiya Vision]** (*Layer 4*): The ultimate life orientation prioritizing devotional peace and simplicity."
            )

    unique_nodes = sorted(list(set(referenced_nodes)))
    node_citation = "\n\n---\n**Synaptic Nodes Traversed**: " + ", ".join([f"`#{n}`" for n in unique_nodes])
    combined_response = f"{perspective_text}\n\n{grounding_text}{node_citation}"
    return combined_response, unique_nodes, False


def describe_specific_node(nid: int) -> tuple[str, list[int], bool]:
    """Describes an individual node from the 800-node workspace."""
    if nid in GROUND_TRUTH_NODES:
        n = GROUND_TRUTH_NODES[nid]
        res = (
            f"**[VERIFIED NODE #{nid} // {n['name']}]**\n\n"
            f"• **Cortical Band**: {n['layer']}\n"
            f"• **Category**: {n['category']}\n"
            f"• **Verified Memory**: {n['desc']}\n\n"
            f"This node is an active, functioning cognitive anchor in Ajay's 3D neural network, "
            f"bridging feed-forward synaptic projections across adjacent cortical planes."
        )
        return res, [nid], False
    elif 0 <= nid < 800:
        layer_name = (
            "L0: INPUT · IDENTITY" if nid < 120 else
            "L1: HIDDEN · RELATIONAL" if nid < 360 else
            "L2: HIDDEN · COGNITION" if nid < 600 else
            "L3: HIDDEN · ABSTRACTION" if nid < 760 else
            "L4: OUTPUT · EXECUTIVE"
        )
        res = (
            f"**[RESERVE DATA SPACE #{nid} // LATENT EXPANSION REGISTER]**\n\n"
            f"• **Cortical Layer**: {layer_name}\n"
            f"• **Allocation**: Slot {nid} of 800\n"
            f"• **Status**: Unallocated Synaptic Space\n\n"
            f"This node is a latent reserve register in the concentric expansion rings of the Alternative Brain, "
            f"reserved for future dataset ingestion, cognitive scaling, and life experience integration."
        )
        return res, [nid], False
    else:
        return f"Node ID #{nid} is out of bounds (valid range: 0–859).", [], False


# ══════════════════════════════════════════════════════════════════
# 3. CORS, HEALTH & TELEMETRY
# ══════════════════════════════════════════════════════════════════


# ══════════════════════════════════════════════════════════════════
# 2. CHAT & COGNITIVE REASONING LOGIC
# ══════════════════════════════════════════════════════════════════

def resolve_conversational_reply(query):
    q = (query or "").strip().lower()
    if re.search(r"\b(how\s+are\s+you|how're\s+you|how\s+do\s+you\s+do|how\s+is\s+it\s+going|how's\s+it\s+going)\b", q):
        return "I'm doing well, thank you! Functioning at peak cognitive efficiency across all 800 neural nodes. How can I assist you today?"
    if re.search(r"\b(who\s+are\s+you|what\s+are\s+you|what\s+is\s+your\s+name|who\s+made\s+you)\b", q):
        return "I am AI-Ego, the autonomous cognitive intelligence and digital counterpart of Sapavath Ajay (ajay045084). I blend autonomous analytical reasoning with Ajay's verified 800-node memory lattice. How can I assist you?"
    if re.search(r"^(hi|hello|hey|greetings|good\s+(morning|afternoon|evening))\b", q):
        return "Hello! I am online and connected to the cognitive neural workspace. What would you like to explore, build, or discuss today?"
    if re.search(r"\b(thank\s+you|thanks|thx)\b", q):
        return "You're very welcome! Let me know if you want to explore more neural nodes or have any other questions."
    if re.search(r"\b(what\s+can\s+you\s+do|help|features|capabilities)\b", q):
        return (
            "I can assist in two distinct modes:\n\n"
            "1. **General Assistant Mode**: Write code, explain mathematical concepts, analyze algorithms, and answer general questions.\n"
            "2. **Personal Neural Memory Mode** (append **#AJAY** or ask about Ajay): Retrieve and synthesize insights across Ajay's 52 verified memory nodes—including his research in distributed systems, family background in Nagaram, academic trajectories, and philosophical outlook."
        )
    return None


def process_chat_request(data):
    user_message = (data.get("message") or "").strip()
    is_mode_b = data.get("isModeB", False) or ("#AJAY" in user_message) or bool(re.search(r"\b(ajay|personality|education|college|hyderabad|born|systems|research|lattice)\b", user_message, re.I))
    clean_query = (data.get("cleanQuery") or user_message.replace("#AJAY", "")).strip()

    system_prompt = data.get("systemPrompt")
    user_prompt = data.get("userPrompt")
    retrieved_node_ids = data.get("retrievedNodeIds") or []

    if not user_message and not clean_query:
        return {
            "reply": "AI-Ego ready. Inquire about general concepts or append #AJAY to query Ajay's 52 neural memory nodes.",
            "model": "AI Ego Grounded Engine",
            "nodesTraversed": []
        }, 200

    # 1. IMMEDIATE CONVERSATIONAL INTERCEPT (Mode A)
    # Answers greetings, questions about health, identity, capabilities in <1ms with zero latency
    if not is_mode_b:
        conv = resolve_conversational_reply(clean_query or user_message)
        if conv:
            return {
                "reply": conv,
                "model": "AI Ego Conversational Engine",
                "nodesTraversed": []
            }, 200

    # MODE A: General Purpose Assistant (Clean Prompting)
    if not is_mode_b:
        if not system_prompt:
            system_prompt = "You are AI-Ego, an intelligent, concise, and helpful assistant. Answer the user directly, write code, solve math, or explain concepts clearly."
        prompt_to_send = clean_query or user_message
    else:
        # MODE B: Personal Neural Memory RAG Mode
        grounded_reply, server_traversed, _ = answer_grounded_query(clean_query or user_message)
        retrieved_node_ids = server_traversed
        if not system_prompt or not user_prompt:
            system_prompt = (
                "You are AI-Ego, operating in Personal Neural Atlas Mode grounded in Ajay's 52 functional neural memory nodes.\n"
                "Answer the user's question about Ajay by analyzing and synthesizing the node data naturally from AI-Ego's perspective."
            )
            prompt_to_send = f"[VERIFIED NEURAL NODES]\n{grounded_reply}\n\nUSER QUESTION: {clean_query or user_message}\n\nAI EGO:"
        else:
            prompt_to_send = f"{user_prompt}\n\nAI EGO:"

    # 2. Attempt local Ollama instance (port 11434) with responsive timeout
    target_model = data.get("model") or CURRENT_ACTIVE_MODEL or get_ollama_model()
    try:
        ollama_payload = json.dumps({
            "model": target_model,
            "prompt": prompt_to_send,
            "system": system_prompt,
            "stream": False,
            "options": {
                "temperature": 0.5,
                "top_p": 0.9,
                "num_predict": 250,
                "num_ctx": 2048
            }
        }).encode("utf-8")
        req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=ollama_payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=12.0) as resp:
            res_data = json.loads(resp.read().decode("utf-8"))
            if "response" in res_data and res_data["response"].strip():
                clean_response = res_data["response"].strip()
                return {
                    "reply": clean_response,
                    "model": f"{target_model} (Ollama Local)",
                    "nodesTraversed": retrieved_node_ids if is_mode_b else []
                }, 200
    except Exception as e:
        print(f"[*] Ollama request deferred ({e}); invoking Master Cognitive Engine...")

    # 3. Deterministic Fallbacks when Ollama is offline or takes >12s
    if not is_mode_b:
        conv = resolve_conversational_reply(clean_query or user_message)
        if conv:
            general_reply = conv
        else:
            general_reply = (
                f"Regarding **'{clean_query or user_message}'**:\n\n"
                "I am processing your query within the local cognitive intelligence pipeline. "
                "I can solve coding challenges, derive mathematical equations, analyze algorithms, or explore Ajay's 52 autobiographical memory nodes (append **#AJAY**)."
            )
        return {
            "reply": general_reply,
            "model": "AI Ego Autonomous Engine",
            "nodesTraversed": []
        }, 200
    else:
        grounded_reply, server_nodes, _ = answer_grounded_query(clean_query or user_message)
        return {
            "reply": grounded_reply,
            "model": "AI Ego Cognitive Synthesis Engine",
            "nodesTraversed": retrieved_node_ids or server_nodes
        }, 200

class CognitiveHTTPHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WORKSPACE_DIR, **kwargs)

    def log_message(self, format, *args):
        # Concise logging
        sys.stdout.write(f"[{time.strftime('%H:%M:%S')}] {self.address_string()} - {format%args}\n")
        sys.stdout.flush()

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, HEAD")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept, Authorization, X-Requested-With")
        self.send_header("Access-Control-Max-Age", "86400")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        clean_path = self.path.split("?")[0]
        if clean_path in ("/api/models", "/models"):
            models_list = get_installed_models_data()
            payload = json.dumps({
                "status": "ok",
                "activeModel": CURRENT_ACTIVE_MODEL,
                "models": models_list
            }, indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if clean_path in ("/health", "/status"):
            active_m = get_ollama_model()
            ollama_ok = False
            try:
                with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=1.5) as resp:
                    ollama_ok = (resp.status == 200)
            except Exception:
                pass

            data = {
                "status": "online",
                "service": "Alternative Brain Master Cognitive Server",
                "chat_model": "Qwen AI Ego Grounded Engine",
                "active_model": active_m,
                "ollama_active": ollama_ok,
                "nodes_indexed": 800,
                "active_memories": 52,
                "reserve_registers": 748,
                "tts_engine": "disabled"
            }
            payload = json.dumps(data, indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if clean_path in ("/", ""):
            self.path = "/index.html"

        return super().do_GET()

    def do_POST(self):
        clean_path = self.path.split("?")[0]
        if clean_path in ("/api/models/switch", "/model/switch"):
            content_length = int(self.headers.get("Content-Length", 0))
            post_data = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                data = json.loads(post_data.decode("utf-8"))
            except Exception:
                data = {}

            target = data.get("model")
            result, status_code = switch_and_purge_models(target)
            payload = json.dumps(result, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if clean_path == "/chat":
            content_length = int(self.headers.get("Content-Length", 0))
            post_data = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                data = json.loads(post_data.decode("utf-8"))
            except Exception:
                data = {}

            result, status_code = process_chat_request(data)
            payload = json.dumps(result, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        self.send_error(404, "Endpoint Not Found")


# ══════════════════════════════════════════════════════════════════
# 4. SERVER LAUNCHER
# ══════════════════════════════════════════════════════════════════
def run_server(port=5000):
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", port), CognitiveHTTPHandler)
    except OSError:
        server = http.server.ThreadingHTTPServer(("0.0.0.0", port), CognitiveHTTPHandler)

    print("=" * 65)
    print("  ALTERNATIVE BRAIN — MASTER COGNITIVE AI SERVER")
    print(f"  Web Interface        : http://127.0.0.1:{port}")
    print(f"  Neural Chat Endpoint : http://127.0.0.1:{port}/chat")
    print("  Architecture         : Zero-Dependency Native HTTP Server (Resilient)")
    print("  Dataset Scope        : 800 Nodes (52 Active Cores, 748 Orbital Reserves)")
    print("=" * 65)
    sys.stdout.flush()

    # Verify Ollama in background thread so HTTP server starts instantly
    threading.Thread(target=ensure_ollama_server, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[!] Shutting down server...")
        server.server_close()

if __name__ == "__main__":
    run_server(5000)
