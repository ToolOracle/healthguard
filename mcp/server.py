#!/usr/bin/env python3
"""
HealthGuard — Healthcare Compliance & Regulatory MCP Server v1.0.0
Port 12401 | Part of ToolOracle Whitelabel MCP Platform

12 Tools:
  ── Medical Device Regulation ──
  1.  mdr_compliance_check  — EU MDR 2017/745 compliance assessment
  2.  ivdr_check            — EU IVDR 2017/746 in-vitro diagnostics check
  3.  device_classification — MDR Annex VIII device risk classification
  4.  udi_validate          — UDI (Unique Device Identification) format check

  ── Clinical & Pharma ──
  5.  drug_interaction      — Drug-drug interaction risk check (basic)
  6.  icd10_lookup          — ICD-10 code lookup and search
  7.  adverse_event_report  — Pharmacovigilance adverse event template (MedDRA)

  ── Healthcare Operations ──
  8.  gdpr_health_check     — GDPR Art.9 health data processing assessment
  9.  hipaa_vs_gdpr         — Cross-jurisdiction compliance comparison
 10.  clinical_trial_phases — Clinical trial phase requirements (EU CTR)
 11.  gmp_checklist         — Good Manufacturing Practice audit checklist
 12.  medical_calendar_eu   — EU healthcare regulatory deadlines

NO external APIs — regulatory knowledge engine.
"""
import os, sys, json, logging
from datetime import datetime, timezone, date

sys.path.insert(0, "/root/whitelabel")
from shared.utils.mcp_base import WhitelabelMCPServer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [HealthGuard] %(levelname)s: %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("/root/whitelabel/logs/healthguard.log", mode="a")])
logger = logging.getLogger("HealthGuard")

PRODUCT_NAME = "HealthGuard"
VERSION = "1.0.0"
PORT_MCP = 12401
PORT_HEALTH = 12402

def ts(): return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

# ═══════════════════════════════════════════════════════════════
# MDR / IVDR
# ═══════════════════════════════════════════════════════════════
async def handle_mdr_compliance(args: dict) -> dict:
    """EU MDR 2017/745 compliance assessment."""
    device_name = args.get("device_name", "")
    device_class = args.get("device_class", "").upper()  # I, IIa, IIb, III
    has_ce_mark = args.get("has_ce_mark", False)
    has_notified_body = args.get("has_notified_body", False)
    has_clinical_eval = args.get("clinical_evaluation", False)
    has_pms = args.get("post_market_surveillance", False)
    has_udi = args.get("udi_assigned", False)
    has_qms = args.get("quality_management_system", False)
    eudamed_registered = args.get("eudamed_registered", False)

    valid_classes = {"I", "IIA", "IIB", "III", "IA", "IB", "IS", "IM"}
    if device_class not in valid_classes:
        device_class = "UNKNOWN"

    requirements = []
    met = []
    missing = []

    checks = [
        ("CE Marking", has_ce_mark, "Art. 20 MDR", True),
        ("Notified Body Assessment", has_notified_body, "Art. 52 MDR", device_class not in {"I", "IA", "IB"}),
        ("Clinical Evaluation", has_clinical_eval, "Art. 61 MDR / Annex XIV", True),
        ("Post-Market Surveillance (PMS)", has_pms, "Art. 83-86 MDR", True),
        ("Unique Device Identification (UDI)", has_udi, "Art. 27 MDR", True),
        ("Quality Management System (ISO 13485)", has_qms, "Art. 10(9) MDR", True),
        ("EUDAMED Registration", eudamed_registered, "Art. 29-33 MDR", True),
    ]

    for name, status, article, required in checks:
        entry = {"requirement": name, "article": article, "required": required}
        if not required:
            entry["status"] = "NOT_REQUIRED"
            met.append(entry)
        elif status:
            entry["status"] = "MET"
            met.append(entry)
        else:
            entry["status"] = "MISSING"
            missing.append(entry)

    score = len(met) / max(len(met) + len(missing), 1) * 100

    class_requirements = {
        "I": "Self-declaration (Annex IV), no Notified Body needed (except Is, Im)",
        "IIA": "Annex IX (Chapter I + III) or Annex XI (Part A)",
        "IIB": "Annex IX (Chapter I + II) or Annex X + XI (Part A)",
        "III": "Annex IX (Chapter I + II) — mandatory Notified Body + clinical investigation",
    }

    return {
        "device": device_name, "class": device_class,
        "compliance_score": round(score),
        "status": "COMPLIANT" if not missing else "NON-COMPLIANT",
        "requirements_met": met, "requirements_missing": missing,
        "class_specific": class_requirements.get(device_class[:3] if len(device_class) <= 3 else device_class[:2], "Check classification"),
        "transition_deadline": "2027-12-31 (extended deadline for legacy MDD devices under Art. 120(3c))",
        "key_obligations": [
            "Person Responsible for Regulatory Compliance (PRRC) — Art. 15 MDR",
            "Technical Documentation — Annexes II + III",
            "Declaration of Conformity — Art. 19, Annex IV",
            "Periodic Safety Update Report (PSUR) — Art. 86 (Class IIa+)",
            "Implant Card — Art. 18 (implantable devices)",
        ],
        "legal_basis": "Regulation (EU) 2017/745 (Medical Device Regulation)",
        "retrieved_at": ts(),
    }


async def handle_ivdr_check(args: dict) -> dict:
    """EU IVDR 2017/746 check."""
    device_name = args.get("device_name", "")
    risk_class = args.get("risk_class", "").upper()  # A, B, C, D

    class_info = {
        "A": {"nb_required": False, "examples": "Lab reagents, specimen receptacles",
              "conformity": "Self-assessment (Annex IV)"},
        "B": {"nb_required": True, "examples": "Clinical chemistry, blood typing (non-critical)",
              "conformity": "Annex IX Chapters I+III or Annex XI Part A"},
        "C": {"nb_required": True, "examples": "Blood screening, cancer biomarkers, companion diagnostics",
              "conformity": "Annex IX Chapters I+II or Annex X + XI Part A"},
        "D": {"nb_required": True, "examples": "HIV/Hepatitis screening, blood grouping for transfusion",
              "conformity": "Annex IX Chapters I+II — strictest requirements"},
    }

    info = class_info.get(risk_class, {"nb_required": "UNKNOWN", "examples": "Classify first"})

    return {
        "device": device_name, "risk_class": risk_class,
        "notified_body_required": info.get("nb_required"),
        "examples": info.get("examples"),
        "conformity_path": info.get("conformity", "Unknown — classify device first"),
        "key_differences_from_mdr": [
            "Classification based on intended purpose, not invasiveness",
            "Performance studies instead of clinical investigations",
            "Common Specifications (CS) replace harmonised standards",
            "EU Reference Laboratories for Class D devices",
        ],
        "deadlines": {
            "class_d": "26 May 2025 (fully applicable)",
            "class_c": "26 May 2026",
            "class_b_sterile": "26 May 2027",
            "class_a_sterile_b": "26 May 2028",
        },
        "legal_basis": "Regulation (EU) 2017/746 (In Vitro Diagnostic Regulation)",
        "retrieved_at": ts(),
    }


async def handle_device_classification(args: dict) -> dict:
    """MDR Annex VIII device risk classification."""
    invasive = args.get("invasive", False)
    implantable = args.get("implantable", False)
    active = args.get("active", False)
    duration = args.get("duration", "transient")  # transient (<60min), short_term (<30d), long_term (>30d)
    body_orifice = args.get("body_orifice", False)
    surgical = args.get("surgical", False)
    measuring = args.get("measuring", False)
    software = args.get("software_only", False)
    nanomaterial = args.get("nanomaterial", False)

    # Simplified classification logic per Annex VIII
    if implantable:
        classification = "III" if duration == "long_term" else "IIb"
        rule = "Rule 8 (implantable)"
    elif active and software:
        if args.get("diagnostic_decision", False) or args.get("therapy_control", False):
            classification = "IIa"
        else:
            classification = "I"
        rule = "Rule 11 (active software)"
    elif invasive and surgical:
        if duration == "long_term":
            classification = "IIb"
        elif duration == "short_term":
            classification = "IIa"
        else:
            classification = "IIa" if surgical else "I"
        rule = "Rule 6-8 (invasive surgical)"
    elif invasive and body_orifice:
        if duration == "long_term":
            classification = "IIb"
        elif duration == "short_term":
            classification = "IIa"
        else:
            classification = "I"
        rule = "Rule 5 (body orifice)"
    elif nanomaterial:
        classification = "III"
        rule = "Rule 19 (nanomaterial)"
    elif measuring:
        classification = "IIa"
        rule = "Rule 15 (measuring function)"
    elif active:
        classification = "IIa" if args.get("energy_transfer", False) else "I"
        rule = "Rule 9-13 (active device)"
    else:
        classification = "I"
        rule = "Rule 1-4 (non-invasive)"

    return {
        "classification": classification,
        "rule_applied": rule,
        "input_factors": {
            "invasive": invasive, "implantable": implantable, "active": active,
            "duration": duration, "software_only": software, "nanomaterial": nanomaterial,
        },
        "note": "Simplified classification — final classification requires full Annex VIII Rule-by-Rule assessment by qualified personnel",
        "notified_body_required": classification != "I",
        "legal_basis": "MDR Annex VIII, Rules 1-22",
        "retrieved_at": ts(),
    }


async def handle_udi_validate(args: dict) -> dict:
    """UDI format validation."""
    udi = args.get("udi", "").strip()
    if not udi:
        return {"error": "Provide 'udi' string to validate"}

    issuing_agency = "Unknown"
    format_valid = False
    if udi.startswith("(01)"):
        issuing_agency = "GS1 (GTIN)"
        format_valid = len(udi) >= 18
    elif udi.startswith("+"):
        issuing_agency = "HIBCC"
        format_valid = True
    elif udi.startswith("=/"):
        issuing_agency = "ICCBBA (ISBT 128)"
        format_valid = True

    return {
        "udi": udi, "format_valid": format_valid, "issuing_agency": issuing_agency,
        "components": {
            "UDI-DI": "Device Identifier — identifies device model",
            "UDI-PI": "Production Identifier — lot, serial, expiry, manufacturing date",
        },
        "requirements": [
            "UDI carrier on label (Art. 27(4) MDR)",
            "UDI-DI in EUDAMED (Art. 29 MDR)",
            "Implantable devices: UDI on Implant Card (Art. 18 MDR)",
        ],
        "eudamed_note": "All UDI-DIs must be registered in EUDAMED before placing on market",
        "legal_basis": "Art. 27-29 MDR, Commission Implementing Regulation (EU) 2021/2078",
        "retrieved_at": ts(),
    }


async def handle_drug_interaction(args: dict) -> dict:
    """Basic drug-drug interaction risk assessment."""
    drugs = args.get("drugs", [])
    if isinstance(drugs, str):
        drugs = [d.strip() for d in drugs.split(",")]
    if len(drugs) < 2:
        return {"error": "Provide at least 2 drug names in 'drugs' list"}

    # Known high-risk combinations (non-exhaustive educational database)
    HIGH_RISK = {
        frozenset(["warfarin", "aspirin"]): {"risk": "HIGH", "effect": "Increased bleeding risk", "mechanism": "Dual anticoagulant/antiplatelet effect"},
        frozenset(["metformin", "contrast dye"]): {"risk": "HIGH", "effect": "Lactic acidosis risk", "mechanism": "Renal impairment from contrast can accumulate metformin"},
        frozenset(["ssri", "maoi"]): {"risk": "CRITICAL", "effect": "Serotonin syndrome", "mechanism": "Excessive serotonin accumulation"},
        frozenset(["ace inhibitor", "potassium"]): {"risk": "HIGH", "effect": "Hyperkalemia", "mechanism": "ACE inhibitors reduce potassium excretion"},
        frozenset(["statin", "fibrate"]): {"risk": "MODERATE", "effect": "Rhabdomyolysis risk", "mechanism": "Overlapping myotoxicity pathways"},
        frozenset(["nsaid", "anticoagulant"]): {"risk": "HIGH", "effect": "GI bleeding", "mechanism": "GI mucosal damage + reduced clotting"},
    }

    interactions = []
    drugs_lower = [d.lower() for d in drugs]
    for i in range(len(drugs_lower)):
        for j in range(i+1, len(drugs_lower)):
            pair = frozenset([drugs_lower[i], drugs_lower[j]])
            if pair in HIGH_RISK:
                info = HIGH_RISK[pair]
                interactions.append({
                    "drug_a": drugs[i], "drug_b": drugs[j],
                    "risk_level": info["risk"], "effect": info["effect"],
                    "mechanism": info["mechanism"],
                })

    return {
        "drugs_checked": drugs, "pair_count": len(drugs) * (len(drugs)-1) // 2,
        "interactions_found": len(interactions), "interactions": interactions,
        "disclaimer": "EDUCATIONAL ONLY — not a clinical decision tool. Always consult a qualified pharmacist or physician. This does not replace professional drug interaction databases (e.g., Lexicomp, Micromedex).",
        "recommended_databases": ["EMA EudraVigilance", "BfArM PharmNet", "FDA FAERS", "Lexicomp", "Micromedex"],
        "retrieved_at": ts(),
    }


async def handle_icd10_lookup(args: dict) -> dict:
    """ICD-10 code lookup."""
    code = args.get("code", "").strip().upper()
    search = args.get("search", "").strip().lower()

    ICD10_DB = {
        "A00-B99": "Bestimmte infektiöse und parasitäre Krankheiten",
        "C00-D48": "Neubildungen",
        "D50-D90": "Krankheiten des Blutes und der blutbildenden Organe",
        "E00-E90": "Endokrine, Ernährungs- und Stoffwechselkrankheiten",
        "F00-F99": "Psychische und Verhaltensstörungen",
        "G00-G99": "Krankheiten des Nervensystems",
        "H00-H59": "Krankheiten des Auges",
        "H60-H95": "Krankheiten des Ohres",
        "I00-I99": "Krankheiten des Kreislaufsystems",
        "J00-J99": "Krankheiten des Atmungssystems",
        "K00-K93": "Krankheiten des Verdauungssystems",
        "L00-L99": "Krankheiten der Haut",
        "M00-M99": "Krankheiten des Muskel-Skelett-Systems",
        "N00-N99": "Krankheiten des Urogenitalsystems",
        "O00-O99": "Schwangerschaft, Geburt und Wochenbett",
        "P00-P96": "Bestimmte Zustände mit Ursprung in der Perinatalperiode",
        "Q00-Q99": "Angeborene Fehlbildungen",
        "R00-R99": "Symptome und abnorme klinische Befunde",
        "S00-T98": "Verletzungen, Vergiftungen",
        "V01-Y98": "Äußere Ursachen von Morbidität und Mortalität",
        "Z00-Z99": "Faktoren, die den Gesundheitszustand beeinflussen",
    }

    COMMON_CODES = {
        "J06.9": "Akute Infektion der oberen Atemwege, nicht näher bezeichnet",
        "M54.5": "Kreuzschmerz (Lumbago)",
        "I10": "Essentielle (primäre) Hypertonie",
        "E11": "Diabetes mellitus Typ 2",
        "F32": "Depressive Episode",
        "F41.0": "Panikstörung",
        "K29": "Gastritis und Duodenitis",
        "J45": "Asthma bronchiale",
        "N39.0": "Harnwegsinfektion",
        "R51": "Kopfschmerz",
    }

    results = []
    if code:
        if code in COMMON_CODES:
            results.append({"code": code, "description": COMMON_CODES[code]})
        else:
            for range_key, desc in ICD10_DB.items():
                start, end = range_key.split("-")
                if code[:1] == start[0]:
                    results.append({"code": code, "chapter": range_key, "chapter_name": desc,
                                   "note": "Exact code description requires full ICD-10-GM database"})
                    break

    if search:
        for c, d in COMMON_CODES.items():
            if search in d.lower():
                results.append({"code": c, "description": d})
        for r, d in ICD10_DB.items():
            if search in d.lower():
                results.append({"chapter": r, "description": d})

    return {
        "query": code or search, "results": results[:20], "result_count": len(results),
        "system": "ICD-10-GM (German Modification) / ICD-10-WHO",
        "note": "Subset of common codes — full ICD-10-GM contains >13,000 codes",
        "official_source": "https://www.bfarm.de/DE/Kodiersysteme/Klassifikationen/ICD/ICD-10-GM/",
        "retrieved_at": ts(),
    }


async def handle_adverse_event(args: dict) -> dict:
    """Pharmacovigilance adverse event report template."""
    drug_name = args.get("drug_name", "")
    event_description = args.get("event_description", "")
    severity = args.get("severity", "moderate")  # mild, moderate, severe, life_threatening, fatal
    reporter_type = args.get("reporter_type", "healthcare_professional")

    return {
        "report_template": {
            "primary_source": {"reporter_type": reporter_type, "qualification": "MD/Nurse/Pharmacist/Patient"},
            "suspect_drug": {"drug_name": drug_name, "indication": args.get("indication", ""),
                            "dose": args.get("dose", ""), "route": args.get("route", "oral")},
            "adverse_event": {"description": event_description, "meddra_term": "TO BE CODED",
                             "severity": severity, "serious": severity in ["severe", "life_threatening", "fatal"],
                             "outcome": args.get("outcome", "recovering")},
            "seriousness_criteria": {
                "death": severity == "fatal",
                "life_threatening": severity == "life_threatening",
                "hospitalization": args.get("hospitalized", False),
                "disability": args.get("disability", False),
                "congenital_anomaly": False,
                "medically_important": severity in ["severe", "life_threatening"],
            },
        },
        "reporting_obligations": {
            "EU_EudraVigilance": {"deadline": "15 days (serious), 90 days (non-serious)", "authority": "EMA"},
            "DE_BfArM": {"deadline": "15 Tage (schwerwiegend)", "authority": "BfArM / PEI"},
            "US_FDA_MedWatch": {"deadline": "15 days (serious), periodic (non-serious)", "authority": "FDA"},
        },
        "meddra_coding": {
            "note": "Adverse events must be coded using MedDRA (Medical Dictionary for Regulatory Activities)",
            "levels": ["SOC (System Organ Class)", "HLGT", "HLT", "PT (Preferred Term)", "LLT (Lowest Level Term)"],
        },
        "legal_basis": "Regulation (EU) 1235/2010, Directive 2001/83/EC, §63b-63j AMG (DE)",
        "retrieved_at": ts(),
    }


async def handle_gdpr_health(args: dict) -> dict:
    """GDPR Art.9 health data processing assessment."""
    processing_purpose = args.get("purpose", "")
    data_types = args.get("data_types", [])
    legal_basis = args.get("legal_basis", "")
    cross_border = args.get("cross_border_transfer", False)

    if isinstance(data_types, str):
        data_types = [d.strip() for d in data_types.split(",")]

    health_data = any(d.lower() in ["diagnosis", "treatment", "medication", "lab results", "genetic",
                                     "biometric", "mental health", "disability", "allergy"] for d in data_types)

    art9_bases = [
        {"basis": "Art. 9(2)(a)", "name": "Explicit consent", "note": "Freely given, specific, informed, unambiguous"},
        {"basis": "Art. 9(2)(b)", "name": "Employment/social law", "note": "Occupational medicine, employee fitness"},
        {"basis": "Art. 9(2)(c)", "name": "Vital interests", "note": "Life-threatening emergencies only"},
        {"basis": "Art. 9(2)(h)", "name": "Healthcare provision", "note": "Preventive/occupational medicine, medical diagnosis, treatment"},
        {"basis": "Art. 9(2)(i)", "name": "Public health", "note": "Cross-border health threats, quality/safety of medicinal products"},
        {"basis": "Art. 9(2)(j)", "name": "Scientific research", "note": "With appropriate safeguards (Art. 89(1))"},
    ]

    requirements = [
        {"requirement": "Data Protection Impact Assessment (DPIA)", "article": "Art. 35 GDPR", "mandatory": health_data},
        {"requirement": "Records of Processing (ROPA)", "article": "Art. 30 GDPR", "mandatory": True},
        {"requirement": "Data Protection Officer (DPO)", "article": "Art. 37 GDPR", "mandatory": health_data},
        {"requirement": "Pseudonymisation / Encryption", "article": "Art. 32 GDPR", "mandatory": True},
        {"requirement": "Patient rights information", "article": "Art. 13/14 GDPR", "mandatory": True},
        {"requirement": "Data breach notification (72h)", "article": "Art. 33/34 GDPR", "mandatory": True},
        {"requirement": "Transfer Impact Assessment", "article": "Art. 44-49 GDPR", "mandatory": cross_border},
    ]

    return {
        "special_category_data": health_data,
        "article_9_applicable": health_data,
        "legal_bases_art9": art9_bases,
        "requirements": requirements,
        "retention_guidelines": {
            "patient_records_DE": "10 Jahre nach Behandlungsende (§630f BGB)",
            "hospital_records_DE": "30 Jahre (Krankenhausgesetze Länder)",
            "clinical_trial_data": "25 Jahre (ICH E6 GCP)",
            "employee_health": "Nach Ende der Aufbewahrungspflicht löschen",
        },
        "penalties": {
            "max_fine": "€20M or 4% of global annual turnover (whichever is higher)",
            "health_data_breaches": "Typically at the higher end of the fine spectrum",
        },
        "legal_basis": "GDPR Art. 9, Art. 35, Recitals 51-56; BDSG §22 (DE specific)",
        "retrieved_at": ts(),
    }


async def handle_hipaa_vs_gdpr(args: dict) -> dict:
    """HIPAA vs GDPR comparison."""
    return {
        "comparison": [
            {"aspect": "Scope", "GDPR": "All personal data of EU residents", "HIPAA": "Protected Health Information (PHI) by covered entities"},
            {"aspect": "Consent", "GDPR": "Explicit opt-in for health data (Art.9)", "HIPAA": "Implied for treatment/payment/operations (TPO)"},
            {"aspect": "Data subject rights", "GDPR": "Access, rectification, erasure, portability", "HIPAA": "Access, amendment (no erasure right)"},
            {"aspect": "Breach notification", "GDPR": "72 hours to DPA", "HIPAA": "60 days to HHS (>500 affected: media)"},
            {"aspect": "Penalties", "GDPR": "Up to €20M / 4% turnover", "HIPAA": "$100-$50,000 per violation, max $1.5M/year"},
            {"aspect": "DPO/Privacy Officer", "GDPR": "Mandatory for health processors", "HIPAA": "Privacy Officer required"},
            {"aspect": "Encryption", "GDPR": "Required (Art.32)", "HIPAA": "Addressable (recommended, safe harbor)"},
            {"aspect": "International transfers", "GDPR": "Strict (adequacy, SCCs, BCRs)", "HIPAA": "BAA required, no specific transfer rules"},
        ],
        "dual_compliance_tips": [
            "Apply the stricter standard (usually GDPR) when both apply",
            "Implement encryption as mandatory (GDPR requirement covers HIPAA addressable)",
            "72h breach notification (GDPR) is stricter than HIPAA's 60 days",
            "Right to erasure (GDPR) may conflict with HIPAA retention requirements — document exceptions",
        ],
        "retrieved_at": ts(),
    }


async def handle_clinical_trial(args: dict) -> dict:
    """Clinical trial phase requirements (EU CTR)."""
    phase = args.get("phase", "").upper()
    return {
        "phases": {
            "PRECLINICAL": {"subjects": "Animal models / in-vitro", "purpose": "Safety, toxicology, pharmacokinetics",
                           "duration": "1-6 years", "success_rate": "~70% proceed to Phase I"},
            "PHASE_I": {"subjects": "20-100 healthy volunteers", "purpose": "Safety, dosage, side effects",
                       "duration": "Several months", "success_rate": "~70%"},
            "PHASE_II": {"subjects": "100-300 patients", "purpose": "Efficacy, side effects, optimal dosing",
                        "duration": "Several months to 2 years", "success_rate": "~33%"},
            "PHASE_III": {"subjects": "1,000-3,000 patients", "purpose": "Confirm efficacy, monitor adverse reactions",
                         "duration": "1-4 years", "success_rate": "~25-30%"},
            "PHASE_IV": {"subjects": "Post-market population", "purpose": "Long-term safety surveillance",
                        "duration": "Ongoing", "success_rate": "Ongoing monitoring"},
        },
        "eu_ctr_requirements": {
            "regulation": "Regulation (EU) No 536/2014 (Clinical Trials Regulation)",
            "ctis": "Clinical Trials Information System (CTIS) — mandatory since 31.01.2023",
            "ethics_committee": "Approval required before trial start",
            "informed_consent": "Written, specific, voluntary — ICH GCP E6(R2)",
            "insurance": "Mandatory trial insurance (€500K-€1M typical)",
        },
        "german_specifics": {
            "authority": "BfArM (drugs) / PEI (biologicals, vaccines)",
            "ethics": "Landes-Ethikkommission + Bundesoberbehörde",
            "amg": "§40-42 AMG (Arzneimittelgesetz)",
        },
        "legal_basis": "Regulation (EU) 536/2014, ICH GCP E6(R2), §40-42 AMG",
        "retrieved_at": ts(),
    }


async def handle_gmp_checklist(args: dict) -> dict:
    """GMP audit checklist."""
    facility_type = args.get("facility_type", "manufacturing")
    return {
        "standard": "EU GMP (EudraLex Vol.4) / FDA 21 CFR Parts 210-211",
        "checklist": {
            "quality_management": [
                "Quality Policy documented and signed by management",
                "Quality Management System (QMS) with defined procedures",
                "Change control process established",
                "CAPA (Corrective and Preventive Action) system",
                "Annual Product Quality Review (APQR)",
                "Deviation management process",
            ],
            "personnel": [
                "Qualified Person (QP) appointed — Art. 48-51 Directive 2001/83/EC",
                "Training records maintained for all personnel",
                "Hygiene programme documented",
                "Organizational chart with clear responsibilities",
            ],
            "premises_equipment": [
                "Clean room classification (ISO 14644 / EU GMP Annex 1)",
                "Environmental monitoring programme",
                "Equipment qualification (IQ/OQ/PQ)",
                "Calibration programme for measuring instruments",
                "Preventive maintenance schedules",
            ],
            "documentation": [
                "Batch Manufacturing Records (BMR)",
                "Standard Operating Procedures (SOPs)",
                "Specifications for raw materials and finished products",
                "Stability testing programme (ICH Q1A-Q1E)",
                "Validation Master Plan (VMP)",
            ],
            "production": [
                "Process validation completed",
                "In-process controls defined",
                "Cleaning validation",
                "Cross-contamination prevention measures",
            ],
            "quality_control": [
                "Analytical method validation",
                "Out-of-Specification (OOS) investigation procedure",
                "Reference standards programme",
                "Retained samples management",
            ],
        },
        "inspection_authorities": {
            "DE": "Landesbehörden (ZLG koordiniert)",
            "EU": "EMA (centralized procedure products)",
            "US": "FDA (21 CFR 210/211)",
        },
        "legal_basis": "EudraLex Vol.4, Directive 2003/94/EC, PIC/S Guide",
        "retrieved_at": ts(),
    }


async def handle_medical_calendar(args: dict) -> dict:
    """EU healthcare regulatory deadlines."""
    year = int(args.get("year", 2026))
    return {
        "year": year,
        "deadlines": [
            {"date": "2026-05-26", "event": "EU IVDR Class C transition deadline",
             "regulation": "IVDR 2017/746 Art. 110(3c)", "impact": "HIGH"},
            {"date": "2026-12-31", "event": "MDR legacy device transition (extended)",
             "regulation": "MDR 2017/745 Art. 120(3c)", "impact": "CRITICAL"},
            {"date": "2026-06-30", "event": "EUDAMED Actor Registration deadline",
             "regulation": "MDR Art. 29", "impact": "HIGH"},
            {"date": "2026-01-01", "event": "EU AI Act: Prohibited AI systems enforcement",
             "regulation": "Regulation (EU) 2024/1689 Art. 5", "impact": "HIGH"},
            {"date": "2026-08-02", "event": "EU AI Act: High-risk AI (medical devices) obligations",
             "regulation": "AI Act Art. 6 + Annex I (MDR/IVDR devices)", "impact": "CRITICAL"},
            {"date": "2026-03-31", "event": "Annual PSUR submission (Class IIa+ devices)",
             "regulation": "MDR Art. 86", "impact": "MEDIUM"},
            {"date": "2026-12-31", "event": "NIS2 Directive transposition deadline for healthcare",
             "regulation": "Directive (EU) 2022/2555", "impact": "HIGH"},
        ],
        "ongoing": [
            "Pharmacovigilance: 15-day serious ADR reporting (ongoing)",
            "Device vigilance: 15-day serious incident reporting (ongoing)",
            "Annual safety reports for medicinal products",
        ],
        "legal_basis": "MDR, IVDR, AI Act, NIS2, Pharmacovigilance legislation",
        "retrieved_at": ts(),
    }


def main():
    server = WhitelabelMCPServer(product_name=PRODUCT_NAME, product_slug="healthguard",
                                 version=VERSION, port_mcp=PORT_MCP, port_health=PORT_HEALTH)

    server.register_tool("mdr_compliance_check", "EU MDR 2017/745 compliance assessment for medical devices. Checks CE marking, Notified Body, Clinical Evaluation, PMS, UDI, QMS, EUDAMED. Returns compliance score.",
        {"device_name":{"type":"string","description":"Device name"},"device_class":{"type":"string","description":"I, IIa, IIb, or III"},"has_ce_mark":{"type":"boolean"},"has_notified_body":{"type":"boolean"},"clinical_evaluation":{"type":"boolean"},"post_market_surveillance":{"type":"boolean"},"udi_assigned":{"type":"boolean"},"quality_management_system":{"type":"boolean"},"eudamed_registered":{"type":"boolean"}}, handle_mdr_compliance, credits=2)

    server.register_tool("ivdr_check", "EU IVDR 2017/746 in-vitro diagnostic device compliance. Risk class A-D, Notified Body requirements, transition deadlines.",
        {"device_name":{"type":"string"},"risk_class":{"type":"string","description":"A, B, C, or D"}}, handle_ivdr_check, credits=2)

    server.register_tool("device_classification", "MDR Annex VIII medical device risk classification. Determines Class I/IIa/IIb/III based on device characteristics.",
        {"invasive":{"type":"boolean"},"implantable":{"type":"boolean"},"active":{"type":"boolean"},"duration":{"type":"string","description":"transient | short_term | long_term"},"body_orifice":{"type":"boolean"},"surgical":{"type":"boolean"},"software_only":{"type":"boolean"},"nanomaterial":{"type":"boolean"},"measuring":{"type":"boolean"}}, handle_device_classification, credits=1)

    server.register_tool("udi_validate", "Validate UDI (Unique Device Identification) format per MDR Art. 27. Identifies issuing agency (GS1/HIBCC/ICCBBA).",
        {"udi":{"type":"string","description":"UDI string to validate"}}, handle_udi_validate, credits=1)

    server.register_tool("drug_interaction", "Basic drug-drug interaction risk check. Educational tool — not a clinical decision system. Checks known high-risk combinations.",
        {"drugs":{"type":"string","description":"Comma-separated drug names (min 2)"}}, handle_drug_interaction, credits=2)

    server.register_tool("icd10_lookup", "ICD-10 code lookup and search. Covers common codes and chapter overview. Uses ICD-10-GM (German Modification).",
        {"code":{"type":"string","description":"ICD-10 code e.g. J06.9"},"search":{"type":"string","description":"Search term e.g. diabetes"}}, handle_icd10_lookup, credits=1)

    server.register_tool("adverse_event_report", "Generate pharmacovigilance adverse event report template (MedDRA). Includes EU/DE/US reporting obligations and deadlines.",
        {"drug_name":{"type":"string"},"event_description":{"type":"string"},"severity":{"type":"string","description":"mild|moderate|severe|life_threatening|fatal"},"reporter_type":{"type":"string","description":"healthcare_professional|patient|other"}}, handle_adverse_event, credits=2)

    server.register_tool("gdpr_health_check", "GDPR Art.9 health data processing compliance assessment. Returns required legal basis, DPIA requirements, retention periods.",
        {"purpose":{"type":"string","description":"Processing purpose"},"data_types":{"type":"string","description":"Comma-separated data types"},"cross_border_transfer":{"type":"boolean"}}, handle_gdpr_health, credits=2)

    server.register_tool("hipaa_vs_gdpr", "HIPAA vs GDPR comparison for healthcare organizations. Side-by-side analysis with dual-compliance tips.",
        {}, handle_hipaa_vs_gdpr, credits=1)

    server.register_tool("clinical_trial_phases", "Clinical trial phase requirements under EU CTR 536/2014. Phase I-IV details, CTIS requirements, German specifics.",
        {"phase":{"type":"string","description":"PRECLINICAL, PHASE_I, PHASE_II, PHASE_III, PHASE_IV"}}, handle_clinical_trial, credits=1)

    server.register_tool("gmp_checklist", "Good Manufacturing Practice (GMP) audit checklist per EU EudraLex Vol.4. QMS, personnel, premises, documentation, production, QC.",
        {"facility_type":{"type":"string","description":"manufacturing | packaging | testing | storage"}}, handle_gmp_checklist, credits=2)

    server.register_tool("medical_calendar_eu", "EU healthcare regulatory deadlines. MDR/IVDR transitions, AI Act obligations, NIS2, PSUR deadlines.",
        {"year":{"type":"integer","description":"Year (default: 2026)"}}, handle_medical_calendar, credits=1)

    logger.info(f"🚀 {PRODUCT_NAME} v{VERSION} starting on port {PORT_MCP}")
    server.run()

if __name__ == "__main__":
    main()
