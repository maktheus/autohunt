"""
JobMatcherService — scores a job 0-100 against the user profile using the local LLM.
"""
import json
import logging
from dataclasses import dataclass

import ollama

from autohunt.config import settings

logger = logging.getLogger(__name__)


@dataclass
class MatchResult:
    score: int
    pros: list[str]
    cons: list[str]
    reasoning: str
    keywords_matched: list[str]
    keywords_missing: list[str]


_SYSTEM_PROMPT = """\
You are a senior technical recruiter and career advisor.
Your task is to evaluate how well a candidate's profile matches a job description.
Reply ONLY with a valid JSON object — no markdown, no extra text.

JSON schema:
{
  "score": <int 0-100>,
  "pros": [<list of strengths>],
  "cons": [<list of gaps or weaknesses>],
  "reasoning": "<one paragraph explanation>",
  "keywords_matched": [<tech/skill keywords from job that appear in CV>],
  "keywords_missing": [<tech/skill keywords from job NOT in CV>]
}
"""


def _build_user_prompt(job_title: str, job_description: str, cv_text: str,
                       must_haves: list[str], deal_breakers: list[str]) -> str:
    must = ", ".join(must_haves) if must_haves else "none"
    deals = ", ".join(deal_breakers) if deal_breakers else "none"
    return f"""
JOB TITLE: {job_title}

JOB DESCRIPTION:
{job_description[:3000]}

CANDIDATE CV:
{cv_text[:3000]}

CANDIDATE PREFERENCES:
- Must-haves: {must}
- Deal-breakers: {deals}

Evaluate the match.
"""


class JobMatcherService:
    def score(
        self,
        job_title: str,
        job_description: str,
        cv_text: str,
        must_haves: list[str] | None = None,
        deal_breakers: list[str] | None = None,
    ) -> MatchResult:
        prompt = _build_user_prompt(
            job_title, job_description, cv_text,
            must_haves or [], deal_breakers or []
        )
        try:
            response = ollama.chat(
                model=settings.ollama_model,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                options={"temperature": 0.2},
            )
            raw = response["message"]["content"].strip()
            data = json.loads(raw)
            return MatchResult(
                score=int(data.get("score", 0)),
                pros=data.get("pros", []),
                cons=data.get("cons", []),
                reasoning=data.get("reasoning", ""),
                keywords_matched=data.get("keywords_matched", []),
                keywords_missing=data.get("keywords_missing", []),
            )
        except (json.JSONDecodeError, KeyError) as e:
            logger.error("LLM matcher parse error: %s", e)
            raise RuntimeError("LLM returned unparseable response") from e
        except Exception as e:
            logger.error("Ollama call failed: %s", e)
            raise RuntimeError("LLM service unavailable") from e


matcher_service = JobMatcherService()
