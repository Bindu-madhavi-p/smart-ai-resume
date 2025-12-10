from flask import Flask, render_template, request, session
from tools.llm_tools import analyze_resume_and_job
from tools.file_parser import extract_text_from_file
import json
import requests
import re
from flask import Flask, render_template, request, send_file
from docx import Document
import io
from tools.md_to_docx import md_to_docx
from werkzeug.utils import secure_filename
import os
app = Flask(__name__)
UPLOAD_FOLDER = 'uploads/'
ALLOWED_EXTENSIONS = {'pdf','doc','docx'}
app.secret_key = "supersecretkey"  # needed for sessions


GROQ_API_KEY = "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"
GROQ_MODEL = "llama-3.3-70b-versatile"
url = "https://api.groq.com/openai/v1/chat/completions"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

def allowed_file(name):
    return "." in name and name.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        job_text = request.form.get("job_description")

        resume_file = request.files.get("resume_file")
        if not resume_file:
            return "Upload a resume file!"

        if not allowed_file(resume_file.filename):
            return "Unsupported file type!"

        # Save uploaded file
        filename = secure_filename(resume_file.filename)
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        resume_file.save(filepath)

        # Convert resume file → text
        resume_text = extract_text_from_file(filepath)

        # Send both to Groq LLM
        llm_output = analyze_resume_and_job(resume_text, job_text)

        try:
            analysis = json.loads(llm_output)  # LLM returns JSON
        except:
            analysis = {"error": "Invalid JSON from model", "raw": llm_output}

        return render_template("result.html",
                                job_text=job_text,
                                resume_text=resume_text,
                                analysis=analysis)

    return render_template("index.html")

@app.route("/analyze_job", methods=["POST"])
def analyze_job():
    job_text = request.form.get("job_text")
    if not job_text:
        return "No Job Description provided", 400

    # Send to Grok
    prompt = f"""
    You are an AI assistant for analyzing job descriptions. Extract the following info as JSON:
    skills, keywords, responsibilities, tools, experience.
    
    Job Description: {job_text}
    """

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": "You respond ONLY using valid JSON."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1
    }

    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    response = requests.post(url, json=payload, headers=headers)
    grok_data = response.json()
     # assume Grok returns JSON

    # Parse JSON safely
    try:
        content_str = grok_data['choices'][0]['message']['content']
        cleaned = re.sub(r"^```|```$", "", content_str.strip()) 
        data = json.loads(cleaned) # parse JSON string returned by Grok
    except (KeyError, IndexError, json.JSONDecodeError):
        data = {}
    print(data)
    return render_template("job_analysis.html", job_data=data)




@app.route("/analyze_resume", methods=["POST"])
def analyze_resume():
    job_text = request.form.get("job_text", "")
    resume_file = request.files.get("resume_file")

    if not resume_file or resume_file.filename == "":
        return "No resume uploaded", 400

    # Save uploaded resume temporarily
    print(job_text)
    filename = secure_filename(resume_file.filename)
    upload_dir = "temp_uploads"
    os.makedirs(upload_dir, exist_ok=True)
    filepath = os.path.join(upload_dir, filename)
    resume_file.save(filepath)

    # Extract text from resume
    try:
        resume_text = extract_text_from_file(filepath)
    except Exception as e:
        resume_text = f"Error extracting text: {e}"

    # Send to Grok
    prompt = f"""
    You are an expert resume writer and ATS optimization specialist.

    Your task:
    Rewrite the user's resume so that it is **precisely tailored to the job description** below.
    The goal is to *maximize ATS score and recruiter readability*.

    STRICT REQUIREMENTS:
    - Output MUST be in **Markdown format**.
    - Include proper **sections**, headings, and formatting (## Heading, **bold**, lists).
    - Keep it clean, professional, and ATS-friendly.
    - update and modify any skills,keywords,tools,responsiblities,experience according to what required for job
    - Add missing relevant skills, responsibilities, and achievements that match the job description.
    - Improve weak bullet points using strong action verbs and measurable impact.
    - Do NOT hallucinate degrees, job titles, or companies.
    - You may rephrase, reorder, and optimize content.
    - do not add any notes in return
    - Maintain truthfulness while enhancing clarity and impact.

    Job Description:
    {job_text}

    Current Resume:
    {resume_text}

    Now produce a fully rewritten, ATS-optimized resume in Markdown, ready for conversion to PDF.
    """
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": "You respond ONLY using valid JSON."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1
    }

    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    response = requests.post(url, json=payload, headers=headers)
    grok_data = response.json()
    
    try:
        content_str = grok_data["choices"][0]["message"]["content"].strip()

        # Remove fenced code blocks if they appear
        if content_str.startswith("```"):
            content_str = content_str.split("\n", 1)[1]
        if content_str.endswith("```"):
            content_str = content_str[:-3]

        updated_resume_md = content_str

    except Exception as e:
        updated_resume_md = f"Error parsing LLM output: {e}"
    print("LLM Output:*********888****************************", updated_resume_md)
    output_dir = "generated_md"
    os.makedirs(output_dir, exist_ok=True)
    md_filename = os.path.join(output_dir, "Updated_Resume.md")
    with open(md_filename, "w", encoding="utf-8") as f:
        f.write(updated_resume_md)
    # Render Markdown on webpage
    return render_template(
        "resume_markdown.html",
        updated_resume_md=updated_resume_md
    )



@app.route("/download_resume", methods=["POST"])
def download_resume():
    md_text = request.form.get("updated_resume_md", "")
    output_file = f"generated_resumes/resume.docx"
    md_to_docx(md_text, output_file)
    return send_file(output_file, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)
