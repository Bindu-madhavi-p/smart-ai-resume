import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()
GROQ_API_KEY = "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"
GROQ_MODEL = "llama-3.3-70b-versatile"


def analyze_resume_and_job(resume_text, job_text):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}

    prompt = f"""
You are a resume-matching AI.

Given:

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_text}

Return a JSON object with:
- match_score (0–100)
- extracted_skills (list)
- job_required_skills (list)
- missing_skills (list)
- summary (2 sentences)
"""

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": "You respond ONLY using valid JSON."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1
    }

    response = requests.post(url, json=payload, headers=headers)
    return response.json()["choices"][0]["message"]["content"]