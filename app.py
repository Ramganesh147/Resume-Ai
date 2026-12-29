import os, re, uuid
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
import fitz
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = "uploads"
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
ALLOWED = {"pdf"}

SKILLS = [
    "python", "java", "javascript", "typescript", "c", "c++", "c#", "sql",
    "mysql", "postgresql", "mongodb", "flask", "django", "fastapi", "react",
    "html", "css", "machine learning", "deep learning", "artificial intelligence",
    "data analysis", "data science", "pandas", "numpy", "scikit-learn",
    "tensorflow", "pytorch", "nlp", "natural language processing", "power bi",
    "tableau", "excel", "aws", "azure", "gcp", "docker", "kubernetes",
    "git", "github", "rest api", "api", "data structures", "algorithms",
    "linux", "communication", "leadership", "problem solving", "testing",
    "cybersecurity", "html5", "bootstrap", "node.js", "express"
]

def extract_pdf_text(path):
    doc = fitz.open(path)
    text = "\n".join(page.get_text("text") for page in doc)
    doc.close()
    return text.strip()

def find_skills(text):
    t = text.lower()
    found = []
    for skill in SKILLS:
        pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"
        if re.search(pattern, t):
            found.append(skill)
    return sorted(set(found))

def section_presence(text):
    t = text.lower()
    sections = {
        "Experience": ["experience", "employment", "internship", "work history"],
        "Education": ["education", "qualification", "academic"],
        "Projects": ["projects", "project experience"],
        "Skills": ["skills", "technical skills", "technologies"]
    }
    return {name: any(word in t for word in words) for name, words in sections.items()}

def analyze(resume_text, jd_text):
    resume_skills = find_skills(resume_text)
    jd_skills = find_skills(jd_text)
    matched = [s for s in jd_skills if s in resume_skills]
    missing = [s for s in jd_skills if s not in resume_skills]
    skill_score = (len(matched) / len(jd_skills) * 100) if jd_skills else 0

    # Lightweight transparent heuristic, not a hiring probability.
    sections = section_presence(resume_text)
    section_score = sum(sections.values()) / len(sections) * 100
    resume_words = set(re.findall(r"[a-zA-Z][a-zA-Z+#.]{2,}", resume_text.lower()))
    jd_words = set(re.findall(r"[a-zA-Z][a-zA-Z+#.]{2,}", jd_text.lower()))
    stop = {"the","and","for","with","you","are","will","this","that","from","your","our","have","has","job","role","work","who","all","can","their","they","into","about","what","which","using"}
    jd_terms = jd_words - stop
    term_score = len(resume_words & jd_terms) / max(1, len(jd_terms)) * 100
    score = round(0.70 * skill_score + 0.15 * section_score + 0.15 * min(term_score, 100))
    suggestions = []
    if missing:
        suggestions.append("Review these job-description skills: " + ", ".join(missing) + ". Add them only if you genuinely have the experience.")
    if not sections["Projects"]:
        suggestions.append("Add a Projects section with 2–3 relevant projects, your contribution, tools used, and measurable outcomes.")
    if not sections["Experience"]:
        suggestions.append("Add relevant internship, volunteering, freelance, or practical experience. If you have none, emphasize substantial projects.")
    if not sections["Skills"]:
        suggestions.append("Add a clearly organized Technical Skills section using accurate terms from your actual experience.")
    if not sections["Education"]:
        suggestions.append("Make your Education section easy to find and include degree, institution, and expected/actual graduation date.")
    suggestions.append("Rewrite experience and project bullets to show action, tools, and measurable impact. Do not add claims you cannot support.")
    if not jd_skills:
        suggestions.append("The job description did not contain skills recognized by this starter skill list. Review the description and expand the skills vocabulary.")
    return {
        "score": score,
        "matched": matched,
        "missing": missing,
        "resume_skills": resume_skills,
        "jd_skills": jd_skills,
        "skill_score": round(skill_score),
        "section_score": round(section_score),
        "keyword_score": round(min(term_score, 100)),
        "sections": sections,
        "suggestions": suggestions,
        "disclaimer": "This is an indicative resume-to-job match score, not the probability of being shortlisted. Employers consider many factors beyond a resume."
    }

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze_route():
    if "resume" not in request.files:
        return jsonify(error="Please upload a PDF resume."), 400
    file = request.files["resume"]
    jd = request.form.get("job_description", "").strip()
    if not file.filename:
        return jsonify(error="Choose a PDF resume first."), 400
    if not file.filename.lower().endswith(".pdf"):
        return jsonify(error="Only PDF files are supported."), 400
    if len(jd) < 40:
        return jsonify(error="Please enter a more complete job description (at least 40 characters)."), 400

    filename = secure_filename(file.filename)
    path = os.path.join(app.config["UPLOAD_FOLDER"], f"{uuid.uuid4().hex}_{filename}")
    try:
        file.save(path)
        resume_text = extract_pdf_text(path)
        if not resume_text:
            return jsonify(error="No selectable text was found. This may be a scanned PDF; use an OCR-enabled version."), 422
        result = analyze(resume_text, jd)
        result["resume_name"] = filename
        return jsonify(result)
    except Exception as exc:
        app.logger.exception("Resume analysis failed")
        return jsonify(error="Could not process this PDF. Make sure it is a valid, readable PDF."), 400
    finally:
        if os.path.exists(path):
            os.remove(path)

if __name__ == "__main__":
    app.run(debug=True)
