"""
Configuration for India AI Company Scraper
"""

# -- Gemini AI Config ---------------------------------------------------------
from pipeline.env_loader import (
    get_gemini_key,
    get_gemini_model,
    get_nim_coldmail_model,
    get_nim_discovery_model,
    get_nim_enrich_model,
    get_nim_india_model,
    get_nvidia_api_key,
    get_nvidia_base_url,
)

GEMINI_API_KEY = get_gemini_key()
GEMINI_MODEL   = get_gemini_model()

# -- NVIDIA NIM Config ---------------------------------------------------------
NIM_API_KEY    = get_nvidia_api_key()
NIM_BASE_URL   = get_nvidia_base_url()

# NIM models — free tier preferred for volume work, paid only for mail gen
#   discovery: meta/llama-3.1-405b-instruct (FREE)
#   enrich:    meta/llama-3.1-405b-instruct (FREE)
#   coldmail:  meta/llama-3.3-70b-instruct (FREE, enough for mail)
#   india:     sarvamai/sarvam-m (FREE)
# Override any via env vars (NIM_DISCOVERY_MODEL, NIM_ENRICH_MODEL, etc.)
NIM_DISCOVERY_MODEL  = get_nim_discovery_model()
NIM_ENRICH_MODEL     = get_nim_enrich_model()
NIM_COLDMAIL_MODEL   = get_nim_coldmail_model()
NIM_INDIA_MODEL      = get_nim_india_model()

# Search queries to try across sources
SEARCH_QUERIES = [
    "AI company India",
    "artificial intelligence startup India",
    "machine learning company India",
    "deep learning startup India",
    "generative AI company India",
    "NLP company India",
    "computer vision startup India",
    "data science company India",
    "AI SaaS startup India",
    "AI fintech India",
    "AI healthtech India",
    "AI startup Hyderabad",
    "AI startup Pune",
    "AI startup Mumbai",
    "AI startup Delhi NCR",
    "AI startup Chennai",
    "AI startup Gurgaon",
]

# Known curated list of AI companies/startups in Bangalore
KNOWN_AI_COMPANIES_BANGALORE = [
    {"name": "Mindtree", "website": "https://www.mindtree.com", "linkedin": "https://www.linkedin.com/company/mindtree", "description": "IT services & AI solutions company headquartered in Bangalore", "type": "Enterprise"},
    {"name": "Fractal Analytics", "website": "https://fractal.ai", "linkedin": "https://www.linkedin.com/company/fractal-analytics", "description": "AI and analytics company", "type": "Startup/Scale-up"},
    {"name": "Uniphore", "website": "https://www.uniphore.com", "linkedin": "https://www.linkedin.com/company/uniphore", "description": "Conversational AI and automation platform", "type": "Unicorn"},
    {"name": "Darwinbox", "website": "https://darwinbox.com", "linkedin": "https://www.linkedin.com/company/darwinbox", "description": "AI-powered HR technology platform", "type": "Unicorn"},
    {"name": "Suki AI", "website": "https://www.suki.ai", "linkedin": "https://www.linkedin.com/company/suki-ai", "description": "AI voice assistant for healthcare", "type": "Startup"},
    {"name": "Niramai", "website": "https://www.niramai.com", "linkedin": "https://www.linkedin.com/company/niramai", "description": "AI-based breast cancer screening startup", "type": "Healthtech"},
    {"name": "Sigmoid", "website": "https://www.sigmoid.com", "linkedin": "https://www.linkedin.com/company/sigmoid", "description": "Data engineering and AI solutions", "type": "Scale-up"},
    {"name": "Postman", "website": "https://www.postman.com", "linkedin": "https://www.linkedin.com/company/postman-platform", "description": "API platform with AI features, Bangalore HQ", "type": "Unicorn"},
    {"name": "Haptik", "website": "https://www.haptik.ai", "linkedin": "https://www.linkedin.com/company/haptik", "description": "Conversational AI platform (Reliance-backed)", "type": "Scale-up"},
    {"name": "Ola Krutrim", "website": "https://www.krutrim.com", "linkedin": "https://www.linkedin.com/company/krutrim", "description": "India's AI unicorn building LLMs", "type": "Unicorn"},
    {"name": "Sarvam AI", "website": "https://www.sarvam.ai", "linkedin": "https://www.linkedin.com/company/sarvam-ai", "description": "Indian language AI models startup", "type": "Startup"},
    {"name": "Yellow.ai", "website": "https://yellow.ai", "linkedin": "https://www.linkedin.com/company/yellowmessenger", "description": "Enterprise conversational AI platform", "type": "Unicorn"},
    {"name": "Simplilearn", "website": "https://www.simplilearn.com", "linkedin": "https://www.linkedin.com/company/simplilearn", "description": "AI-powered ed-tech platform", "type": "Scale-up"},
    {"name": "Capillary Technologies", "website": "https://capillarytech.com", "linkedin": "https://www.linkedin.com/company/capillary-technologies", "description": "AI-powered loyalty & customer engagement", "type": "Scale-up"},
    {"name": "Mad Street Den (Vue.ai)", "website": "https://vue.ai", "linkedin": "https://www.linkedin.com/company/mad-street-den", "description": "Retail AI platform", "type": "Startup"},
    {"name": "Bangalore.ai / BLR.ai", "website": "https://blr.ai", "linkedin": "", "description": "AI community and companies network in Bangalore", "type": "Community"},
    {"name": "TalentGeek", "website": "https://talentgeek.ai", "linkedin": "", "description": "AI recruitment startup Bangalore", "type": "Startup"},
    {"name": "Leena AI", "website": "https://leena.ai", "linkedin": "https://www.linkedin.com/company/leena-ai", "description": "Autonomous HR agent platform", "type": "Startup"},
    {"name": "HealthPlix", "website": "https://www.healthplix.com", "linkedin": "https://www.linkedin.com/company/healthplix", "description": "AI-powered EMR platform for doctors", "type": "Healthtech"},
    {"name": "Ati Motors", "website": "https://www.atimotors.com", "linkedin": "https://www.linkedin.com/company/ati-motors", "description": "AI-powered autonomous ground vehicles", "type": "Robotics"},
    {"name": "Intain", "website": "https://www.intainft.com", "linkedin": "https://www.linkedin.com/company/intain", "description": "AI for structured finance / blockchain", "type": "Fintech"},
    {"name": "Quantiphi", "website": "https://quantiphi.com", "linkedin": "https://www.linkedin.com/company/quantiphi", "description": "AI-first digital engineering company", "type": "Scale-up"},
    {"name": "Myelin Foundry", "website": "https://www.myelinfoundry.com", "linkedin": "https://www.linkedin.com/company/myelin-foundry", "description": "AI on edge / model optimization startup", "type": "Startup"},
    {"name": "Detect Technologies", "website": "https://www.detect.com", "linkedin": "https://www.linkedin.com/company/detect-technologies", "description": "Industrial AI safety inspection", "type": "Startup"},
    {"name": "Arya.ai", "website": "https://arya.ai", "linkedin": "https://www.linkedin.com/company/arya-ai", "description": "AI platform for BFSI sector", "type": "Startup"},
    {"name": "Rephrase.ai", "website": "https://www.rephrase.ai", "linkedin": "https://www.linkedin.com/company/rephrase-ai", "description": "AI synthetic video generation (acquired by Adobe)", "type": "Startup"},
    {"name": "Observe.AI", "website": "https://www.observe.ai", "linkedin": "https://www.linkedin.com/company/observe-ai", "description": "AI for contact center intelligence", "type": "Scale-up"},
    {"name": "Sprinklr", "website": "https://www.sprinklr.com", "linkedin": "https://www.linkedin.com/company/sprinklr", "description": "Unified CXM platform with AI", "type": "Enterprise"},
    {"name": "CleverTap", "website": "https://clevertap.com", "linkedin": "https://www.linkedin.com/company/clevertap", "description": "AI-driven customer engagement platform", "type": "Scale-up"},
    {"name": "MoEngage", "website": "https://www.moengage.com", "linkedin": "https://www.linkedin.com/company/moengage", "description": "AI-powered insights-led engagement platform", "type": "Scale-up"},
    {"name": "Locus.sh", "website": "https://locus.sh", "linkedin": "https://www.linkedin.com/company/locus-sh", "description": "AI-driven supply chain & logistics optimization", "type": "Startup"},
    {"name": "Pixis", "website": "https://pixis.ai", "linkedin": "https://www.linkedin.com/company/pixis", "description": "Codeless AI for marketing", "type": "Startup"},
    {"name": "Entropik Tech", "website": "https://entropik.io", "linkedin": "https://www.linkedin.com/company/entropik", "description": "Human intelligence platform using AI & emotion AI", "type": "Startup"},
    {"name": "Solutionreach / Pansophic", "website": "https://pansophic.ai", "linkedin": "", "description": "AI research startup Bangalore", "type": "Startup"},
    {"name": "Scienaptic AI", "website": "https://scienaptic.ai", "linkedin": "https://www.linkedin.com/company/scienaptic-systems", "description": "AI-powered credit decisioning", "type": "Fintech"},
    {"name": "Crayon Data", "website": "https://www.crayondata.com", "linkedin": "https://www.linkedin.com/company/crayondata", "description": "AI-powered personalization platform", "type": "Startup"},
    {"name": "TensorIoT", "website": "https://www.tensoriot.com", "linkedin": "https://www.linkedin.com/company/tensoriot", "description": "IoT and AI consulting", "type": "Startup"},
    {"name": "Peel-Works", "website": "https://peel-works.com", "linkedin": "https://www.linkedin.com/company/peel-works", "description": "AI for traditional retail / kirana stores", "type": "Startup"},
    {"name": "Sievert Larsen Analytics", "website": "", "linkedin": "", "description": "Data science and AI startup Bangalore", "type": "Startup"},
    {"name": "BRIDGEi2i Analytics", "website": "https://bridgei2i.com", "linkedin": "https://www.linkedin.com/company/bridgei2i-analytics-solutions", "description": "Business AI solutions", "type": "Scale-up"},
    {"name": "Flutura Decision Sciences", "website": "https://flutura.com", "linkedin": "https://www.linkedin.com/company/flutura-decision-sciences-analytics", "description": "Industrial AI for manufacturing & oil/gas", "type": "Startup"},
    {"name": "Zoomcar (AI features)", "website": "https://www.zoomcar.com", "linkedin": "https://www.linkedin.com/company/zoomcar", "description": "Car sharing with AI-powered features", "type": "Scale-up"},
    {"name": "Uncanny Vision", "website": "https://www.uncannyvision.com", "linkedin": "https://www.linkedin.com/company/uncanny-vision", "description": "Computer vision startup for security", "type": "Startup"},
    {"name": "Ambee", "website": "https://www.getambee.com", "linkedin": "https://www.linkedin.com/company/getambee", "description": "Environmental intelligence using AI", "type": "Startup"},
    {"name": "AgNext Technologies", "website": "https://agnext.com", "linkedin": "https://www.linkedin.com/company/agnext-technologies", "description": "AI for food quality assessment", "type": "Agritech"},
    {"name": "Planful (AI features)", "website": "https://planful.com", "linkedin": "https://www.linkedin.com/company/planful", "description": "AI-driven financial planning platform", "type": "Fintech"},
    {"name": "ASAPP", "website": "https://www.asapp.com", "linkedin": "https://www.linkedin.com/company/asapp-inc", "description": "AI for enterprise customer service", "type": "Scale-up"},
    {"name": "Manthan Systems", "website": "https://www.manthan.com", "linkedin": "https://www.linkedin.com/company/manthan", "description": "AI analytics for CPG/retail", "type": "Scale-up"},
    {"name": "Netradyne", "website": "https://www.netradyne.com", "linkedin": "https://www.linkedin.com/company/netradyne", "description": "Computer vision + AI for fleet safety", "type": "Scale-up"},
    {"name": "Eka Software", "website": "https://www.ekaplus.com", "linkedin": "https://www.linkedin.com/company/eka-software-solutions", "description": "AI commodity management", "type": "Enterprise"},
    {"name": "Gramener", "website": "https://gramener.com", "linkedin": "https://www.linkedin.com/company/gramener", "description": "Data storytelling and AI visual analytics", "type": "Startup"},
    {"name": "Tricog Health", "website": "https://tricog.com", "linkedin": "https://www.linkedin.com/company/tricog-health", "description": "AI for cardiac diagnostics", "type": "Healthtech"},
    {"name": "Nightingale HQ", "website": "", "linkedin": "", "description": "AI startup ecosystem in Bangalore", "type": "Startup"},
    {"name": "ThirdEye Data", "website": "https://thirdeye.ai", "linkedin": "https://www.linkedin.com/company/thirdeyedata", "description": "AI/ML data engineering and solutions", "type": "Startup"},
    {"name": "BodhiTree Systems", "website": "", "linkedin": "", "description": "AI for learning and assessment", "type": "EdTech"},
    {"name": "Murf AI", "website": "https://murf.ai", "linkedin": "https://www.linkedin.com/company/murf-ai", "description": "AI voice generator and text-to-speech", "type": "GenAI Startup"},
    {"name": "CropIn Technology", "website": "https://www.cropin.com", "linkedin": "https://www.linkedin.com/company/cropin", "description": "AI for agriculture and farm management", "type": "Agritech"},
    {"name": "iMerit", "website": "https://imerit.net", "linkedin": "https://www.linkedin.com/company/imerit", "description": "AI data labeling and annotation services", "type": "Scale-up"},
    {"name": "Scale AI India (office)", "website": "https://scale.com", "linkedin": "https://www.linkedin.com/company/scaleai", "description": "Data platform for AI (US company with Bangalore office)", "type": "MNC Satellite"},
    {"name": "DataWeave", "website": "https://dataweave.com", "linkedin": "https://www.linkedin.com/company/dataweave", "description": "AI-powered competitive intelligence for retail", "type": "Startup"},
    {"name": "Tonbo Imaging", "website": "https://www.tonboimaging.com", "linkedin": "https://www.linkedin.com/company/tonbo-imaging", "description": "AI-powered imaging for defense/security", "type": "Defense Tech"},
    {"name": "Zensar Technologies", "website": "https://www.zensar.com", "linkedin": "https://www.linkedin.com/company/zensar-technologies", "description": "IT services with AI focus, Bangalore office", "type": "Enterprise"},
    {"name": "Ideaforge (AI drones)", "website": "https://ideaforgetech.com", "linkedin": "https://www.linkedin.com/company/ideaforge", "description": "AI-powered drones for surveillance", "type": "Startup"},
    {"name": "SurveySparrow", "website": "https://surveysparrow.com", "linkedin": "https://www.linkedin.com/company/surveysparrow", "description": "AI-powered survey and feedback platform", "type": "Startup"},
    {"name": "Kula (AI recruitment)", "website": "https://kula.ai", "linkedin": "https://www.linkedin.com/company/kula-ai", "description": "AI-driven outbound recruitment platform", "type": "Startup"},
    {"name": "Mihup Communication", "website": "https://www.mihup.com", "linkedin": "https://www.linkedin.com/company/mihup", "description": "Conversational AI and voice AI", "type": "Startup"},
    {"name": "Razorpay (AI fraud detection)", "website": "https://razorpay.com", "linkedin": "https://www.linkedin.com/company/razorpay", "description": "Fintech unicorn with AI payment intelligence", "type": "Unicorn"},
    {"name": "ClearTax (AI features)", "website": "https://cleartax.in", "linkedin": "https://www.linkedin.com/company/cleartax", "description": "Fintech with AI-powered tax filing", "type": "Scale-up"},
]

# Excel column configuration
EXCEL_COLUMNS = [
    "Company Name",
    "Type",
    "Description",
    "Website",
    "LinkedIn URL",
    "Location",
    "AI Domain / Tags",
    "Email (if found)",
    "Internship / Jobs Link",
    "Notes / Cold Mail Status",
    "Source",
]

# Rate limiting (seconds between requests)
REQUEST_DELAY_MIN = 2
REQUEST_DELAY_MAX = 5

# Output file
OUTPUT_FILE = "india_ai_companies.xlsx"
