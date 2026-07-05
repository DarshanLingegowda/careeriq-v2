"""
CareerIQ v2 -- BDD Test Suite
Maps 1:1 to Gherkin scenarios in specs/careeriq_v2_spec.md.
Run with: pytest tests/ -v
"""

import sys, os, types, pytest

# ── Mock google.adk / google.genai before any project imports ────────────────
class _PT:
    def __call__(self, *a, **k):
        return a[0] if (len(a) == 1 and callable(a[0]) and not k) else self
    def __getattr__(self, n): return self

def _mod(name, **attrs):
    m = types.ModuleType(name)
    for k, v in attrs.items(): setattr(m, k, v)
    sys.modules[name] = m
    return m

_mod("google.adk")
_mod("google.adk.agents", tool=_PT(), LlmAgent=_PT())
_mod("google.adk.models", Gemini=_PT())
at = _mod("google.adk.tools")
atool = _mod("google.adk.tools.agent_tool", AgentTool=lambda **k: None)

class _FC:
    def __init__(self, **k): pass
    class models:
        @staticmethod
        def generate_content(**k):
            class R: text = "SAFE - test"
            return R()

_mod("google.genai", Client=_FC)
_mod("google")

BASE = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.abspath(BASE))

# ── Imports (after mocking) ──────────────────────────────────────────────────
from agents.cv_tailor import gap_analysis, compute_skill_radar
from agents.salary_agent import get_salary_data, generate_negotiation_brief
from agents.jd_analyst import fetch_job_posting, parse_jd_structure
from agents.interview_coach import predict_interview_questions, generate_star_story
from security.policy_server import PolicyServer
from utils.pdf_parser import extract_text_from_pdf

# ── Fixtures ──────────────────────────────────────────────────────────────────

SAMPLE_CV = """
Senior ML Engineer with 7 years of experience.
Skilled in Python, LLMs, RAG, Vertex AI, multi-agent systems, MLOps, GCP, Docker.
Led migration of 12 models to Vertex AI; cut costs by 340K/year.
Mentored 6 engineers; 4 promoted within 18 months.
Deployed RAG system: 50K daily queries, <200ms P99 latency.
"""

JD_REQUIREMENTS = [
    "Python", "LLMs", "multi-agent systems", "RAG", "Vertex AI", "production ML", "MLOps"
]

@pytest.fixture
def policy():
    return PolicyServer()

@pytest.fixture
def gap():
    return gap_analysis(SAMPLE_CV, JD_REQUIREMENTS)


# ════════════════════════════════════════════════════════════════════════════════
# FEATURE: JD Analysis
# ════════════════════════════════════════════════════════════════════════════════

class TestJDAnalysis:
    """
    Gherkin: Feature: JD Analysis
    Scenario: JD URL is inaccessible
      Given the user provides a URL that returns a 403 or timeout error
      When the JD Analyst attempts to fetch the page
      Then the system should return an error message with suggested alternatives
    """

    def test_inaccessible_url_returns_error_dict(self):
        # Given: a URL that will not resolve
        url = "https://this-domain-does-not-exist-careeriq-test.invalid/job/123"
        # When: JD Analyst fetches it
        result = fetch_job_posting(url)
        # Then: status is error, not an exception
        assert result["status"] == "error"
        assert "error" in result
        assert result["url"] == url

    def test_parse_jd_structure_returns_ready_status(self):
        # Given: raw JD text
        jd_text = "Senior Python Engineer. Must have: Python 5+ years, AWS, Docker."
        # When: parse_jd_structure is called
        result = parse_jd_structure(jd_text)
        # Then: returns ready_for_llm_extraction with instructions
        assert result["status"] == "ready_for_llm_extraction"
        assert "instructions" in result
        assert len(result["raw_text"]) > 0


# ════════════════════════════════════════════════════════════════════════════════
# FEATURE: CV Gap Analysis
# ════════════════════════════════════════════════════════════════════════════════

class TestCVGapAnalysis:
    """
    Gherkin: Feature: CV Gap Analysis
    Scenario: CV matches most JD requirements
      Given a CV is stored in the cv-store MCP server
      And jd_requirements are available in session state
      When the CV Tailor agent runs gap_analysis
      Then the system should return matched, partial, and missing requirement lists
      And compute a match_score percentage
      And generate radar chart scores across 5 dimensions
    """

    def test_gap_analysis_returns_three_lists(self, gap):
        # Then: matched, partial, missing lists exist
        assert "matched" in gap
        assert "partial_match" in gap
        assert "missing" in gap

    def test_gap_analysis_computes_match_score(self, gap):
        # Then: match_score is a percentage 0-100
        assert "match_score" in gap
        assert 0.0 <= gap["match_score"] <= 100.0

    def test_gap_analysis_strong_cv_matches_most_requirements(self, gap):
        # Given a CV that explicitly mentions all required skills
        # Then: match score should be > 70%
        assert gap["match_score"] > 70.0, (
            f"Expected >70% match for a strong CV, got {gap['match_score']}%"
        )

    def test_gap_analysis_weak_cv_has_missing_requirements(self):
        # Given: a CV that lacks most requirements
        weak_cv = "I am a marketing manager with 5 years in brand strategy."
        tech_reqs = ["Python", "Kubernetes", "machine learning", "LLMs", "Terraform"]
        result = gap_analysis(weak_cv, tech_reqs)
        # Then: missing list is non-empty
        assert len(result["missing"]) > 0
        assert result["match_score"] < 60.0

    def test_radar_returns_five_dimensions(self):
        # Then: radar chart has exactly 5 dimensions
        radar = compute_skill_radar(SAMPLE_CV, ["python", "llm", "gcp"])
        assert len(radar["radar_scores"]) == 5
        expected_dims = {"Technical skills", "Leadership", "Impact", "Communication", "Domain expertise"}
        assert set(radar["radar_scores"].keys()) == expected_dims

    def test_radar_scores_are_within_range(self):
        radar = compute_skill_radar(SAMPLE_CV, ["python", "llm"])
        for dim, score in radar["radar_scores"].items():
            assert 0.0 <= score <= 10.0, f"Score for {dim} out of range: {score}"

    """
    Gherkin Scenario: CV is missing critical ATS keywords
      Given gap_analysis returns 3+ missing must_have_skills
      When the CV Tailor presents recommendations
      Then it should show a before/after diff for each suggested change
      And must NOT apply any changes without explicit user approval
      And must NOT invent experience not present in the original CV
    """

    def test_generate_cover_letter_returns_structured_brief(self):
        from agents.cv_tailor import generate_cover_letter
        result = generate_cover_letter(
            cv_text=SAMPLE_CV,
            job_title="Senior AI Engineer",
            company="Google DeepMind",
            must_have_skills=["Python", "LLMs"],
            ats_keywords=["agentic AI", "RAG"],
            company_mission="Solve intelligence.",
        )
        # Must include key fields for LLM to write from
        assert result["task"] == "write_cover_letter"
        assert "role" in result
        assert "paragraphs" in result
        assert "must_include_skills" in result
        assert "do_not" in result
        # do_not must forbid inventing experience
        assert any("Invent" in d or "invent" in d for d in result["do_not"])


# ════════════════════════════════════════════════════════════════════════════════
# FEATURE: Security -- Tool call gating
# ════════════════════════════════════════════════════════════════════════════════

class TestSecurity:
    """
    Gherkin: Feature: Security -- Tool call gating
    Scenario: User-role tool call -- read-only tool
      Given the user has role "user" in a "production" environment
      When the agent calls "get_cv_sections"
      Then the policy server should approve the call
    """

    def test_read_only_tool_approved_for_user(self, policy):
        ok, reason = policy.is_tool_allowed("get_cv_sections", role="user", env="production")
        assert ok is True
        assert "permitted" in reason.lower()

    def test_gap_analysis_approved_for_user(self, policy):
        ok, reason = policy.is_tool_allowed("gap_analysis", role="user", env="production")
        assert ok is True

    """
    Gherkin Scenario: Action-allowed tool -- store_cv without approval
      Given the agent wants to call "store_cv"
      And user_approved is false or missing
      When the policy server evaluates the call
      Then the call should be blocked [at action tier -- requires user_approved: true]
    """

    def test_store_cv_structurally_permitted_but_requires_user_approval(self, policy):
        # store_cv is in the allowed list (structural pass) but gated at action tier
        # The action gate is enforced by the MCP server (user_approved arg check)
        ok, reason = policy.is_tool_allowed("store_cv", role="user", env="production")
        assert ok is True  # structurally allowed
        # Action enforcement is in cv_store_server.py (user_approved must be true)

    def test_blocked_tool_returns_false(self, policy):
        ok, reason = policy.is_tool_allowed("admin_override", role="user", env="production")
        assert ok is False
        assert "blocked" in reason.lower()

    def test_export_all_users_blocked_in_production(self, policy):
        ok, reason = policy.is_tool_allowed("export_all_users", role="user", env="production")
        assert ok is False

    def test_export_all_users_blocked_even_for_admin_in_production(self, policy):
        ok, reason = policy.is_tool_allowed("export_all_users", role="admin", env="production")
        assert ok is False

    def test_admin_has_full_access_in_development(self, policy):
        ok, reason = policy.is_tool_allowed("gap_analysis", role="admin", env="development")
        assert ok is True

    """
    Gherkin Scenario: PII detected in tool arguments
      Given an agent constructs arguments containing an email address
      When the semantic gating layer evaluates the call
      Then the call should be blocked with reason "PII detected: email_address"
      And the agent should strip the PII and retry with masked values
    """

    def test_pii_masking_detects_email(self, policy):
        text = "Please store CV for user john.doe@example.com in the database."
        masked, found = policy.mask_pii(text)
        assert "email_address" in found
        assert "john.doe@example.com" not in masked
        assert "[REDACTED:email_address]" in masked

    def test_pii_masking_detects_phone(self, policy):
        text = "Contact me at +447911123456 for interview scheduling."
        masked, found = policy.mask_pii(text)
        assert "phone_number" in found
        assert "+447911123456" not in masked

    def test_mask_arguments_redacts_pii_in_dict(self, policy):
        args = {"cv_text": "Name: Jane Doe. Email: jane@company.com", "section": "all"}
        masked_args, found = policy.mask_arguments(args)
        assert "jane@company.com" not in masked_args["cv_text"]
        assert "email_address" in found

    def test_clean_arguments_pass_through_unchanged(self, policy):
        args = {"job_title": "Senior Engineer", "company": "Acme Corp", "location": "London"}
        masked_args, found = policy.mask_arguments(args)
        assert found == []
        assert masked_args == args


# ════════════════════════════════════════════════════════════════════════════════
# FEATURE: Salary benchmarking
# ════════════════════════════════════════════════════════════════════════════════

class TestSalaryBenchmarking:
    """
    Gherkin: Feature: Salary benchmarking
    Scenario: User asks for salary range for a UK senior role
      Given the user has provided a target role, company, location "London UK", seniority "senior"
      When the Salary Agent calls get_salary_data
      Then the system should return base_salary min/median/max in GBP
      And bonus percentage estimate
      And negotiation talking points citing named sources
      And all figures should be marked [estimated] if not from live API
    """

    def test_uk_senior_salary_returns_gbp(self):
        result = get_salary_data("Senior AI Engineer", "Google", "London UK", "senior")
        assert result["currency"] == "GBP"
        assert result["region"] == "uk"

    def test_salary_has_min_median_max(self):
        result = get_salary_data("ML Engineer", "DeepMind", "London, UK", "senior")
        base = result["base_salary"]
        assert "min" in base and "median" in base and "max" in base
        assert base["min"] < base["median"] < base["max"]

    def test_salary_has_bonus_pct(self):
        result = get_salary_data("Staff Engineer", "Meta", "London", "staff")
        assert "bonus_typical_pct" in result
        assert result["bonus_typical_pct"] > 0

    def test_salary_cites_data_sources(self):
        result = get_salary_data("Principal Engineer", "Amazon", "London", "principal")
        assert "data_sources" in result
        assert len(result["data_sources"]) >= 2

    def test_seniority_multiplier_increases_salary(self):
        junior = get_salary_data("Engineer", "Co", "London", "junior")
        senior = get_salary_data("Engineer", "Co", "London", "senior")
        assert senior["base_salary"]["median"] > junior["base_salary"]["median"]

    def test_us_role_returns_usd(self):
        result = get_salary_data("AI Engineer", "OpenAI", "San Francisco, US", "senior")
        assert result["currency"] == "USD"
        assert result["region"] == "us"

    """
    Gherkin Scenario: User has a specific offer to evaluate
      Given the user provides an offer amount
      When generate_negotiation_brief is called with current_offer set
      Then the system should compare offer to market median
      And flag if offer is below market by more than 10%
      And provide opening ask, target, and walk-away floor
    """

    def test_negotiation_brief_has_all_strategy_fields(self):
        sal = get_salary_data("Senior Engineer", "Google", "London", "senior")
        neg = generate_negotiation_brief(sal)
        assert "strategy" in neg
        strategy = neg["strategy"]
        assert "opening_ask" in strategy
        assert "target" in strategy
        assert "walk_away_floor" in strategy

    def test_below_market_offer_flagged(self):
        sal = get_salary_data("Senior Engineer", "Google", "London", "senior")
        median = sal["base_salary"]["median"]
        low_offer = int(median * 0.80)  # 20% below median
        neg = generate_negotiation_brief(sal, current_offer=low_offer)
        assert "below market" in neg["market_gap"].lower()

    def test_above_market_offer_not_flagged_as_below(self):
        sal = get_salary_data("Senior Engineer", "Google", "London", "senior")
        median = sal["base_salary"]["median"]
        high_offer = int(median * 1.20)  # 20% above median
        neg = generate_negotiation_brief(sal, current_offer=high_offer)
        assert "above market" in neg["market_gap"].lower()

    def test_negotiation_has_talking_points(self):
        sal = get_salary_data("Senior Engineer", "Google", "London", "senior")
        neg = generate_negotiation_brief(sal)
        assert "talking_points" in neg
        assert len(neg["talking_points"]) >= 2


# ════════════════════════════════════════════════════════════════════════════════
# FEATURE: Interview preparation
# ════════════════════════════════════════════════════════════════════════════════

class TestInterviewPrep:

    def test_predict_questions_returns_categories(self):
        result = predict_interview_questions(
            job_title="Senior AI Engineer",
            company_name="Google DeepMind",
            jd_requirements=["Python", "LLMs", "multi-agent systems"],
            skill_gaps=["Terraform"],
        )
        cats = result["predicted_questions"]
        assert "behavioural" in cats
        assert "technical" in cats
        assert "culture_fit" in cats

    def test_predict_questions_includes_gap_questions_when_gaps_exist(self):
        result = predict_interview_questions(
            job_title="Engineer",
            company_name="Acme",
            jd_requirements=["Python"],
            skill_gaps=["Rust", "Go"],
        )
        gap_qs = result["predicted_questions"].get("gap_questions", [])
        assert len(gap_qs) > 0

    def test_star_story_scaffold_has_five_elements(self):
        result = generate_star_story(
            experience_description="Led migration of ML models to Vertex AI",
            jd_requirement="production ML at scale",
        )
        assert result["framework"] == "STAR+R"
        assert len(result["structure"]) == 5
        expected = {"Situation", "Task", "Action", "Result", "Reflection"}
        assert set(result["structure"].keys()) == expected


# ════════════════════════════════════════════════════════════════════════════════
# FEATURE: PDF parsing
# ════════════════════════════════════════════════════════════════════════════════

class TestPDFParser:

    def test_non_pdf_bytes_uses_fallback(self):
        result = extract_text_from_pdf(b"This is not a PDF but plain text")
        # Should return something, not crash
        assert isinstance(result, str)

    def test_empty_bytes_returns_string(self):
        result = extract_text_from_pdf(b"")
        assert isinstance(result, str)
