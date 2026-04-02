"""
CVAdapterService — rewrites the candidate's CV to emphasise keywords from the job description.
"""
import logging

import ollama

from autohunt.config import settings

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
You are an expert technical resume writer specialising in ATS optimisation.
Your task is to rewrite the candidate's CV to maximise compatibility with a specific job description.

Rules:
1. Keep all facts true to the original CV — do NOT invent experience.
2. Naturally incorporate the most important keywords from the job description.
3. Prioritise and expand sections most relevant to this job.
4. Use strong action verbs and quantify results where present in the original.
5. Output the full rewritten CV text ONLY — no comments, no markdown markers.
"""


class CVAdapterService:
    def adapt(self, job_title: str, job_description: str, cv_text: str) -> str:
        prompt = f"""
JOB TITLE: {job_title}

JOB DESCRIPTION (extract the key skills and requirements):
{job_description[:3000]}

ORIGINAL CV:
{cv_text[:4000]}

Rewrite the CV to be highly compatible with this job.
"""
        try:
            response = ollama.chat(
                model=settings.ollama_model,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                options={"temperature": 0.3},
            )
            adapted = response["message"]["content"].strip()
            if not adapted:
                raise RuntimeError("LLM returned empty CV")
            return adapted
        except Exception as e:
            logger.error("CVAdapter LLM error: %s", e)
            raise RuntimeError("LLM service unavailable") from e


cv_adapter_service = CVAdapterService()
