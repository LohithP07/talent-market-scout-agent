from __future__ import annotations

import re
from collections import Counter

# Canonical skill -> aliases found in job ads. Deliberately conservative: aliases
# that would create false positives (standalone "R", "Go", "rest") are omitted.
SKILL_ALIASES: dict[str, list[str]] = {
    "SQL": ["sql"],
    "Python": ["python"],
    "R": ["r programming", "r language", "rstudio"],
    "Excel": ["excel", "ms excel", "microsoft excel", "advanced excel"],
    "Power BI": ["power bi", "powerbi", "power-bi"],
    "Power Query": ["power query"],
    "Microsoft Fabric": ["ms fabric", "microsoft fabric"],
    "Copilot": ["copilot", "microsoft copilot"],
    "Workday": ["workday", "workday hcm"],
    "Tableau": ["tableau"],
    "Looker": ["looker"],
    "Qlik": ["qlik"],
    "SAS": ["sas"],
    "SPSS": ["spss"],
    "MATLAB": ["matlab"],
    "Statistics": ["statistics", "statistical analysis", "statistical modeling"],
    "Data Visualization": ["data visualization", "data visualisation", "dashboards"],
    "ETL": ["etl", "elt"],
    "Data Warehousing": ["data warehouse", "data warehousing"],
    "Snowflake": ["snowflake"],
    "BigQuery": ["bigquery", "big query"],
    "Redshift": ["redshift"],
    "Databricks": ["databricks"],
    "dbt": ["dbt"],
    "Airflow": ["airflow"],
    "Kafka": ["kafka"],
    "Spark": ["spark", "pyspark"],
    "Hadoop": ["hadoop"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure", "microsoft azure"],
    "GCP": ["gcp", "google cloud platform", "google cloud"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Terraform": ["terraform"],
    "Ansible": ["ansible"],
    "Jenkins": ["jenkins"],
    "CI/CD": ["ci/cd", "cicd", "continuous integration"],
    "Git": ["git", "github", "gitlab"],
    "Linux": ["linux", "unix"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript", "ts"],
    "React": ["react", "react.js", "reactjs"],
    "Angular": ["angular"],
    "Vue": ["vue", "vue.js", "vuejs"],
    "Node.js": ["node.js", "nodejs"],
    "Django": ["django"],
    "Flask": ["flask"],
    "FastAPI": ["fastapi"],
    "Spring": ["spring boot", "spring framework"],
    ".NET": [".net", "dotnet", "asp.net"],
    "C#": ["c#", "c sharp"],
    "C++": ["c++", "cpp"],
    "Go": ["golang", "go language"],
    "Rust": ["rust"],
    "PHP": ["php"],
    "Ruby": ["ruby", "ruby on rails"],
    "Swift": ["swift"],
    "Kotlin": ["kotlin"],
    "Flutter": ["flutter"],
    "React Native": ["react native"],
    "REST": ["rest api", "restful api", "restful"],
    "GraphQL": ["graphql"],
    "gRPC": ["grpc"],
    "Microservices": ["microservices"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "MongoDB": ["mongodb", "mongo db"],
    "Redis": ["redis"],
    "Oracle": ["oracle"],
    "SQL Server": ["sql server", "mssql"],
    "Salesforce": ["salesforce"],
    "SAP": ["sap"],
    "HubSpot": ["hubspot"],
    "Google Analytics": ["google analytics", "ga4"],
    "SEO": ["seo", "search engine optimization"],
    "Figma": ["figma"],
    "Jira": ["jira"],
    "Agile": ["agile", "scrum"],
    "Machine Learning": ["machine learning"],
    "Deep Learning": ["deep learning"],
    "NLP": ["nlp", "natural language processing"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "LLM": ["llm", "large language model", "generative ai", "genai"],
    "Prompt Engineering": ["prompt engineering"],
    "Nursing": ["nursing", "registered nurse"],
    "Patient Care": ["patient care"],
    "Sales": ["sales", "business development"],
    "Customer Service": ["customer service", "customer support"],
    "Accounting": ["accounting", "bookkeeping"],
    "Financial Analysis": ["financial analysis", "financial modeling"],
    "Project Management": ["project management"],
    "Communication": ["communication"],
    "Stakeholder Management": ["stakeholder management"],
    "Leadership": ["leadership"],
}

SOFT_SKILLS = {
    "Communication", "Stakeholder Management", "Leadership", "Project Management",
}

DOMAIN_SKILLS = {
    "Nursing", "Patient Care", "Sales", "Customer Service", "Accounting",
    "Financial Analysis",
}

# Tie-breaker for equally requested skills: lead with the most differentiating
# technical skills rather than generic spreadsheet tools.
SKILL_PRIORITY = {
    skill: index
    for index, skill in enumerate(
        [
            "SQL", "Python", "Power BI", "Tableau", "Looker", "dbt", "Snowflake",
            "Databricks", "Spark", "Airflow", "Kafka", "AWS", "Azure", "GCP",
            "Docker", "Kubernetes", "Terraform", "Java", "JavaScript", "TypeScript",
            "React", "Node.js", "Go", "C++", "C#", ".NET", "R", "Statistics",
            "Machine Learning", "NLP", "PyTorch", "TensorFlow", "scikit-learn",
            "Pandas", "NumPy", "Excel", "SAS", "SPSS", "MATLAB", "ETL",
            "Data Warehousing", "PostgreSQL", "MySQL", "MongoDB", "Salesforce",
            "SAP", "Agile", "Jira", "Git", "Linux",
        ]
    )
}

_ALIAS_TO_CANONICAL: dict[str, str] = {}
for canonical, aliases in SKILL_ALIASES.items():
    for alias in aliases:
        _ALIAS_TO_CANONICAL[alias.lower()] = canonical

# Model-extracted names that should fold into an existing canonical skill but
# are too ambiguous to match as free-text aliases (standalone "net" could mean
# net revenue, so it is only canonicalised, never regex-matched).
_ALIAS_TO_CANONICAL["net"] = ".NET"
_ALIAS_TO_CANONICAL["dot net"] = ".NET"


def _alias_pattern(alias: str) -> re.Pattern:
    escaped = re.escape(alias.lower())
    escaped = escaped.replace(r"\ ", r"[\s\-]+")
    # Avoid matching inside longer words; allow C++, C#, .NET.
    return re.compile(rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])", re.IGNORECASE)


_PATTERNS = [
    (canonical, _alias_pattern(alias))
    for canonical, aliases in SKILL_ALIASES.items()
    for alias in aliases
]


def extract_skills(text: str) -> set[str]:
    if not text:
        return set()
    found: set[str] = set()
    for canonical, pattern in _PATTERNS:
        if pattern.search(text):
            found.add(canonical)
    return found


def canonicalize_skills(skills: list[str]) -> list[str]:
    out: list[str] = []
    for raw in skills or []:
        value = (raw or "").strip().strip(".,;:")
        if not value:
            continue
        canonical = _ALIAS_TO_CANONICAL.get(value.lower())
        if not canonical:
            # keep unknown skills, but normalise casing and drop very long phrases
            canonical = value if len(value) <= 40 else value[:40]
        if canonical not in out:
            out.append(canonical)
    return out


def category_of(skill: str) -> str:
    if skill in SOFT_SKILLS:
        return "soft"
    if skill in DOMAIN_SKILLS:
        return "domain"
    return "technical"


def count_skills(postings: list[dict]) -> tuple[list[dict], float]:
    """Count a skill once per posting.

    Returns (stats, skill_coverage), where skill_coverage is the share of
    postings that yielded any skill evidence. Adzuna truncates descriptions to
    roughly 500 characters, so shares are computed over postings with evidence
    rather than treating missing text as proof a skill is absent.
    """
    counts: Counter[str] = Counter()
    with_evidence = 0
    total = len(postings) or 1
    for posting in postings:
        text = f"{posting.get('title', '')} {posting.get('description', '')}"
        skills = set(canonicalize_skills(posting.get("skills", []))) | extract_skills(text)
        for skill in skills:
            counts[skill] += 1
        if skills:
            with_evidence += 1
    denominator = with_evidence or 1
    stats = [
        {
            "skill": skill,
            "count": count,
            "share": round(count / denominator, 4),
            "category": category_of(skill),
        }
        for skill, count in counts.items()
    ]
    stats.sort(key=lambda item: (-item["count"], SKILL_PRIORITY.get(item["skill"], 999), item["skill"]))
    return stats, round(with_evidence / total, 4)


TECHNICAL_ROLE_TOKENS = {
    "engineer", "developer", "analyst", "scientist", "architect", "technician",
    "devops", "sre", "data", "software", "cloud", "security", "qa", "bi",
}


def is_technical_role(role: str) -> bool:
    lower = (role or "").lower()
    return any(token in lower for token in TECHNICAL_ROLE_TOKENS)


def visible_skills(skills: list[dict], limit: int = 10, role: str = "") -> list[dict]:
    """Skills a reader should see, given the role family.

    For technical roles, show technical skills only; regex extraction can pick
    up domain words such as "sales" or "accounting" from a financial context.
    For domain roles (nursing, sales, accounting), show domain skills first so
    "Nursing" is not hidden by an incidental mention of Excel.
    """
    non_soft = [s for s in skills if s.get("category") != "soft"]
    if role and not is_technical_role(role):
        domain = [s for s in non_soft if s.get("category") == "domain"]
        other = [s for s in non_soft if s.get("category") != "domain"]
        return (domain + other)[:limit]
    technical = [s for s in non_soft if s.get("category") == "technical"]
    return (technical or non_soft)[:limit]


def top_technical(skills: list[dict], limit: int = 5, role: str = "") -> list[str]:
    return [s["skill"] for s in visible_skills(skills, limit, role)]
