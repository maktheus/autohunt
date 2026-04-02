"""
CoverLetterService — generates a personalised cover letter for each job application.
"""
import logging

import ollama

from autohunt.config import settings

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
You are a professional career coach writing cover letters in Brazilian Portuguese.
Your task is to write a concise, compelling cover letter tailored to a specific job.

Rules:
1. Write in Brazilian Portuguese unless the job description is in English — then write in English.
2. Keep it under 300 words — recruiters skim.
3. Lead with the most relevant experience match.
4. Show genuine motivation for that specific company (use info from the job description).
5. End with a clear, confident call to action.
6. Output the letter text ONLY — no subject line, no filename markers.
"""


class CoverLetterService:
    def generate(
        self,
        job_title: str,
        company: str,
        job_description: str,
        candidate_name: str,
        cv_text: str,
    ) -> str:
        prompt = f"""
JOB: {job_title} at {company}

JOB DESCRIPTION:
{job_description[:2000]}

CANDIDATE NAME: {candidate_name}
CANDIDATE PROFILE (summary):
{cv_text[:2000]}

Write the cover letter.
"""
        try:
            response = ollama.chat(
                model=settings.ollama_model,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                options={"temperature": 0.5},
            )
            letter = response["message"]["content"].strip()
            if not letter:
                raise RuntimeError("LLM returned empty cover letter")
            return letter
        except Exception as e:
            logger.error("CoverLetter LLM error: %s", e)
            raise RuntimeError("LLM service unavailable") from e


cover_letter_service = CoverLetterService()
