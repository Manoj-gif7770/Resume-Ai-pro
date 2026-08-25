from flask import Flask, render_template, request, session, redirect, send_file, send_from_directory
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
import re
import mysql.connector
import os
from reportlab.pdfgen import canvas

# AI Libraries
from docx import Document
from PyPDF2 import PdfReader

app = Flask(__name__)

# ---------------- SECRET KEY ----------------

app.secret_key = "resumeai_secret"

# ---------------- UPLOAD FOLDER ----------------

UPLOAD_FOLDER = os.path.join(os.getcwd(), "uploads")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# ---------------- MYSQL CONNECTION ----------------

db = mysql.connector.connect(
    host=os.getenv("MYSQLHOST"),
    user=os.getenv("MYSQLUSER"),
    password=os.getenv("MYSQLPASSWORD"),
    database=os.getenv("MYSQLDATABASE"),
    port=int(os.getenv("MYSQLPORT", "3306"))
)

cursor = db.cursor()

# ---------------- READ RESUME ----------------

def extract_resume_text(filepath):

    text = ""

    if filepath.endswith(".docx"):

        document = Document(filepath)

        for paragraph in document.paragraphs:
            text += paragraph.text + "\n"

    elif filepath.endswith(".pdf"):

        pdf = PdfReader(filepath)

        for page in pdf.pages:

            page_text = page.extract_text()

            if page_text:
                text += page_text + "\n"

    return text


# ---------------- EXTRACT SKILLS ----------------

def extract_skills(text):

    skills_database = [

        "Python",
        "Java",
        "C",
        "C++",
        "SQL",
        "MySQL",
        "HTML",
        "CSS",
        "JavaScript",
        "React",
        "Node.js",
        "Flask",
        "Django",
        "Machine Learning",
        "Deep Learning",
        "Data Science",
        "Pandas",
        "NumPy",
        "Excel",
        "Power BI",
        "Git",
        "GitHub",
        "MongoDB",
        "Tailwind CSS",
        "Bootstrap",
        "APIs"

    ]

    found_skills = []

    for skill in skills_database:

        pattern = r'\b' + re.escape(skill) + r'\b'

        if re.search(pattern, text, re.IGNORECASE):

            found_skills.append(skill)

    return found_skills

# ---------------- ATS SCORE ----------------

def calculate_ats_score(skills):

    score = 0

    score += len(skills) * 8

    if "Python" in skills:
        score += 10

    if "SQL" in skills:
        score += 10

    if "Machine Learning" in skills:
        score += 15

    if "HTML" in skills:
        score += 5

    if "CSS" in skills:
        score += 5

    if "JavaScript" in skills:
        score += 5

    if score > 100:
        score = 100

    return score

# ---------------- ATS SUGGESTIONS ----------------

def get_resume_suggestions(text):

    suggestions = []

    resume = text.lower()

    if "linkedin" not in resume:
        suggestions.append("Add your LinkedIn profile.")

    if "github" not in resume:
        suggestions.append("Add your GitHub profile.")

    if "certification" not in resume and "certifications" not in resume:
        suggestions.append("Add Certifications section.")

    if "experience" not in resume:
        suggestions.append("Add Work Experience section.")

    if "internship" not in resume:
        suggestions.append("Mention internships if you have any.")

    if "project" not in resume:
        suggestions.append("Add Projects section.")

    if "objective" not in resume:
        suggestions.append("Add a Career Objective.")

    return suggestions

# ---------------- JOB ROLE PREDICTION ----------------

def predict_job_roles(skills):

    roles = []

    if "Python" in skills:
        roles.append("Python Developer")

    if "Machine Learning" in skills:
        roles.append("Machine Learning Engineer")

    if "HTML" in skills and "CSS" in skills and "JavaScript" in skills:
        roles.append("Front-End Developer")

    if "React" in skills:
        roles.append("React Developer")

    if "Flask" in skills:
        roles.append("Python Flask Developer")

    if "SQL" in skills:
        roles.append("Database Developer")

    if "Data Science" in skills:
        roles.append("Data Scientist")

    if "MongoDB" in skills:
        roles.append("Full Stack Developer")

    if len(roles) == 0:
        roles.append("Software Engineer")

    return roles

# ---------------- COMPANY MATCH ----------------

def match_companies(skills):

    companies = []

    if "Python" in skills:
        companies.extend([
            "TCS",
            "Infosys",
            "Cognizant"
        ])

    if "Machine Learning" in skills:
        companies.extend([
            "Google",
            "Microsoft",
            "Amazon"
        ])

    if "HTML" in skills and "CSS" in skills and "JavaScript" in skills:
        companies.extend([
            "Accenture",
            "Capgemini"
        ])

    if "SQL" in skills:
        companies.append("Oracle")

    if "React" in skills:
        companies.append("Adobe")

    # Remove duplicate companies
    companies = list(dict.fromkeys(companies))

    if len(companies) == 0:
        companies.append("Any Software Company")

    return companies


# ---------------- JOB DESCRIPTION MATCH ----------------

def analyze_job_description(job_description, skills):

    jd = job_description.lower()

    matched_skills = []
    missing_skills = []

    skill_mapping = {
    "python": "Python",
    "html": "HTML",
    "css": "CSS",
    "javascript": "JavaScript",
    "sql": "SQL",
    "react": "React",
    "flask": "Flask",
    "machine learning": "Machine Learning",
    "mongodb": "MongoDB",
    "data science": "Data Science"
}

    resume_skills = [s.lower() for s in skills]
    for skill, display_name in skill_mapping.items():

        if skill in jd:

            if skill in resume_skills:
                matched_skills.append(display_name)
            else:
                missing_skills.append(display_name)

    if len(matched_skills) + len(missing_skills) == 0:
        match_score = 0
    else:
        match_score = int(
            len(matched_skills) /
            (len(matched_skills) + len(missing_skills))
            * 100
        )

    return match_score, matched_skills, missing_skills

ROLE_SKILLS = {

    "Python Developer": [
        "Python",
        "SQL",
        "Flask",
        "Django",
        "Git",
        "REST API"
    ],

    "Frontend Developer": [
        "HTML",
        "CSS",
        "JavaScript",
        "React",
        "Bootstrap",
        "Git"
    ],

    "Machine Learning Engineer": [
        "Python",
        "NumPy",
        "Pandas",
        "Scikit-learn",
        "TensorFlow",
        "SQL"
    ],

    "Data Analyst": [
        "Python",
        "SQL",
        "Excel",
        "Power BI",
        "Pandas"
    ]
}

def analyze_skill_gap(target_role, resume_skills):

    required = ROLE_SKILLS.get(target_role, [])

    current = []
    missing = []

    for skill in required:

        found = False

        for user_skill in resume_skills:

            if skill.lower() == user_skill.lower():

                found = True
                break

        if found:
            current.append(skill)
        else:
            missing.append(skill)

    if len(required) == 0:
        readiness = 0
    else:
        readiness = int(len(current) / len(required) * 100)

    return current, missing, readiness

def generate_learning_roadmap(target_role):

    roadmap = {

        "Python Developer": {
            "Week 1": ["Python Basics", "SQL", "Git"],
            "Week 2": ["Flask", "REST API"],
            "Week 3": ["Django", "Authentication"],
            "Week 4": ["Build Portfolio Project", "Deploy on Render"]
        },

        "Machine Learning Engineer": {
            "Week 1": ["Python", "SQL", "Git"],
            "Week 2": ["NumPy", "Pandas"],
            "Week 3": ["Scikit-learn", "Machine Learning Algorithms"],
            "Week 4": ["TensorFlow", "Build ML Project", "Deploy on GitHub"]
        },

        "Frontend Developer": {
            "Week 1": ["HTML", "CSS"],
            "Week 2": ["JavaScript", "Bootstrap"],
            "Week 3": ["React"],
            "Week 4": ["Build Portfolio Website", "Deploy Project"]
        },

        "Data Analyst": {
            "Week 1": ["Excel", "SQL"],
            "Week 2": ["Python", "Pandas"],
            "Week 3": ["Power BI"],
            "Week 4": ["Data Visualization", "Dashboard Project"]
        }

    }

    return roadmap.get(target_role, {})

def generate_cover_letter(name, target_role, skills):

    if target_role == "Python Developer":

        skill_text = "Python, Flask, SQL, REST APIs and Git"

        role_description = ("I have experience in developing backend applications, "
        "building REST APIs, and creating efficient software using Python."
    )
        project_description = ("One of my key projects is ResumeAI Pro, a Python and Flask-based web application that analyses resumes, calculates ATS scores, predicts job roles, and provides AI-powered career recommendations."
    )

    elif target_role == "Machine Learning Engineer":

        skill_text = "Python, NumPy, Pandas, Scikit-learn, TensorFlow and Machine Learning"

        role_description = ("I enjoy analysing data, building predictive models, "
        "and developing intelligent AI applications using modern machine learning tools."
    )
        project_description = ("One of my key projects is ResumeAI Pro, an AI-powered application that performs resume analysis, skill extraction, job role prediction, and personalised learning recommendations using machine learning concepts."
    )

    elif target_role == "Frontend Developer":

        skill_text = "HTML, CSS, JavaScript, React and Tailwind CSS"

        role_description = ("I enjoy designing responsive and user-friendly web interfaces "
        "using modern frontend technologies."
    )
        project_description = ("One of my key projects is ResumeAI Pro, featuring a responsive and interactive user interface built with HTML, CSS, and JavaScript to provide an excellent user experience."
    )

    elif target_role == "Data Analyst":

        skill_text = "SQL, Excel, Python, Pandas and Power BI"

        role_description = ("I enjoy analysing data, creating dashboards, "
        "and transforming raw data into meaningful business insights."
    )
        project_description = ("One of my key projects is ResumeAI Pro, where resume data is analysed to generate ATS scores, skill gap analysis, and meaningful career insights."
    )

    else:

        skill_text = ", ".join(skills[:6])

        role_description = ("I enjoy solving real-world problems using technology "
        "and continuously improving my technical skills."
    )
        project_description = ("One of my key projects is ResumeAI Pro, an AI-powered resume analysis platform that helps users improve their resumes and prepare for job applications."
    )

    cover_letter = f"""
Dear Hiring Manager,

I am excited to apply for the {target_role} position.

My technical expertise includes {skill_text}.

{role_description}

Through my academic learning and hands-on projects, I have developed practical experience in designing and building software solutions that solve real-world problems.

{project_description}

I enjoy learning new technologies, writing clean and efficient code, and building user-friendly applications. I am confident that my technical skills, problem-solving ability, and enthusiasm for continuous learning will allow me to contribute effectively to your organisation.

I would welcome the opportunity to discuss how my skills and passion for technology can benefit your team.

Thank you for your time and consideration. I look forward to hearing from you.

Sincerely,

{name}
"""

    return cover_letter

@app.route("/download_cover_letter", methods=["POST"])
def download_cover_letter():

    cover_letter = request.form.get("cover_letter", "")

    filename = "AI_Cover_Letter.txt"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(cover_letter)

    return send_file(
        filename,
        as_attachment=True,
        download_name="AI_Cover_Letter.txt"
    )

import re

def extract_name(resume_text):

    lines = resume_text.split("\n")

    for line in lines:

        line = line.strip()

        if len(line) == 0:
            continue

        # Ignore common headings
        if any(word in line.lower() for word in [
            "email",
            "phone",
            "contact",
            "skills",
            "education",
            "projects",
            "experience",
            "linkedin",
            "github"
        ]):
            continue

        # Match names like "Hemanth Yadav"
        if re.match(r"^[A-Za-z ]{3,40}$", line):
            return line

    return "Candidate"

# ---------------- MOCK INTERVIEW QUESTIONS ----------------

def get_mock_questions(skills):

    questions = {}

    if "Python" in skills:
        questions["Python"] = [
            "What is the difference between List and Tuple?",
            "Explain Python decorators.",
            "What are generators?"
        ]

    if "HTML" in skills:
        questions["HTML"] = [
            "What is HTML5?",
            "What are semantic tags?",
            "Difference between div and span?"
        ]

    if "CSS" in skills:
        questions["CSS"] = [
            "What is Flexbox?",
            "Explain CSS Grid.",
            "Difference between margin and padding?"
        ]

    if "JavaScript" in skills:
        questions["JavaScript"] = [
            "Difference between var, let and const?",
            "What are closures?",
            "Explain promises."
        ]

    if "Machine Learning" in skills:
        questions["Machine Learning"] = [
            "What is overfitting?",
            "Difference between supervised and unsupervised learning?",
            "Explain bias and variance."
        ]

    if "SQL" in skills:
        questions["SQL"] = [
            "What is a JOIN?",
            "Difference between WHERE and HAVING?",
            "Explain Primary Key and Foreign Key."
        ]

    return questions

def analyse_mock_answer(answer):
    answer = answer.lower()

    score = 0
    feedback = []

    # Length
    words = len(answer.split())
    if words >= 20:
        score += 3
    elif words >= 10:
        score += 2
    elif words >= 5:
        score += 1
    else:
        feedback.append("Write a more detailed answer.")

    # Technical keywords
    keywords = [
        "python", "object", "class", "function",
        "loop", "data", "algorithm",
        "list", "dictionary", "programming"
    ]

    found = sum(1 for word in keywords if word in answer)
    score += min(found, 4)

    # Example bonus
    if "example" in answer or "for example" in answer:
        score += 2

    # Final feedback
    if score >= 8:
        feedback.insert(0, "🎉 Excellent answer!")
    elif score >= 5:
        feedback.insert(0, "👍 Good answer.")
    else:
        feedback.insert(0, "⚠ Your answer needs improvement.")

    feedback.append(f"⭐ Confidence Score: {min(score, 10)}/10")

    return feedback

# ---------------- HOME ----------------

@app.route('/')
def home():
    return render_template("index.html")


# ---------------- LOGIN ----------------

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == "POST":

        email = request.form['email']
        password = request.form['password']

        sql = """
        SELECT * FROM users
        WHERE email=%s AND password=%s
        """

        cursor.execute(sql, (email, password))
        user = cursor.fetchone()

        if user:

            session['email'] = email

            return redirect("/dashboard")

        else:

            return "<h1>❌ Invalid Email or Password</h1>"

    return render_template("login.html")


# ---------------- REGISTER ----------------

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == "POST":

        fullname = request.form['fullname']
        email = request.form['email']
        password = request.form['password']

        sql = """
        INSERT INTO users(fullname,email,password)
        VALUES(%s,%s,%s)
        """

        cursor.execute(sql, (fullname, email, password))
        db.commit()

        return redirect("/login")

    return render_template("register.html")

# ---------------- DASHBOARD ----------------

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():

    if 'email' not in session:
        return redirect("/login")

    user_email = session['email']

    sql = """
    SELECT id, resume_name, upload_date
    FROM resumes
    WHERE user_email=%s
    ORDER BY upload_date DESC
    """

    cursor.execute(sql, (user_email,))
    resumes = cursor.fetchall()

    skills = []
    ats_score = 0
    suggestions = []
    job_roles = []
    companies = []
    mock_questions = {}
    resume_summary = ""

    feedback = None
    user_answer = ""
    job_description = ""
    match_score = None
    matched_skills = []
    missing_skills = []

    target_role = ""
    current_skills = []
    gap_skills = []
    readiness = None

    learning_roadmap = {}

    cover_letter = ""



    if resumes:

        latest_resume = resumes[0][1]

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            latest_resume
        )

        if os.path.exists(filepath):

           resume_text = extract_resume_text(filepath)

           skills = extract_skills(resume_text)

           ats_score = calculate_ats_score(skills)

           suggestions = get_resume_suggestions(resume_text)

           job_roles = predict_job_roles(skills)

           companies = match_companies(skills)

           mock_questions = get_mock_questions(skills)

           resume_summary = generate_resume_summary(
               skills,
               ats_score,
               job_roles
           )
    if request.method == "POST":

    # AI Interview Feedback
        if "answer" in request.form:

            user_answer = request.form.get("answer", "")

            print("User Answer:", user_answer)

            feedback = "<br>".join(analyse_mock_answer(user_answer))

            print("Feedback sent to HTML:", feedback)

    # Job Description Match
        elif "job_description" in request.form:

            job_description = request.form.get("job_description", "")

            match_score, matched_skills, missing_skills = analyze_job_description(
                job_description,
                skills
            )

                # Skill Gap Analyzer
        elif "target_role" in request.form:

            target_role = request.form.get("target_role")

            current_skills, gap_skills, readiness = analyze_skill_gap(
                target_role,
                skills
            )
            learning_roadmap = generate_learning_roadmap(target_role)
            user_name = extract_name(resume_text)
            cover_letter = generate_cover_letter(
                user_name,
                target_role,
                skills
            )

    if ats_score is None:
        strength = "Upload Resume"
        colour = "#64748b"

    elif ats_score >= 80:
        strength = "Excellent"
        colour = "#16a34a"

    elif ats_score >= 60:
        strength = "Good"
        colour = "#ca8a04"

    else:
        strength = "Needs Improvement"
        colour = "#dc2626"
        

    return render_template(
        "dashboard.html",
        resumes=resumes,
        skills=skills,
        ats_score=ats_score,
        suggestions=suggestions,
        job_roles=job_roles,
        companies=companies,
        mock_questions=mock_questions,
        resume_summary=resume_summary,


        total_skills=len(skills),
        total_roles=len(job_roles),
        total_companies=len(companies),

        feedback=feedback,
        user_answer=user_answer,

        job_description=job_description,
        match_score=match_score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,

        strength=strength,
        colour=colour,

        target_role=target_role,
        current_skills=current_skills,
        gap_skills=gap_skills,
        readiness=readiness,

        learning_roadmap=learning_roadmap,
        cover_letter=cover_letter
        )


# ---------------- UPLOAD RESUME ----------------

@app.route('/upload_resume', methods=['GET', 'POST'])
def upload_resume():

    if 'email' not in session:
        return redirect("/login")

    if request.method == "POST":

        if 'resume' not in request.files:
            return "<h2>No file selected.</h2>"

        resume = request.files['resume']

        if resume.filename == "":
            return "<h2>No file selected.</h2>"

        filename = os.path.basename(resume.filename)

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            filename
        )

        resume.save(filepath)

        user_email = session['email']

        sql = """
        INSERT INTO resumes(user_email,resume_name)
        VALUES(%s,%s)
        """

        cursor.execute(sql, (user_email, filename))
        db.commit()

        return redirect("/dashboard")

    return render_template("upload_resume.html")


# ---------------- DOWNLOAD RESUME ----------------

@app.route('/download_resume/<path:filename>')
def download_resume(filename):

    if 'email' not in session:
        return redirect("/login")

    filename = os.path.basename(filename)

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    if not os.path.exists(filepath):
        return "<h1>❌ File not found.</h1>"

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename,
        as_attachment=True
    )


# ---------------- DELETE RESUME ----------------

@app.route('/delete_resume/<int:resume_id>')
def delete_resume(resume_id):

    cursor.execute(
        "SELECT resume_name FROM resumes WHERE id=%s",
        (resume_id,)
    )

    result = cursor.fetchone()

    if result:

        filename = result[0]

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            filename
        )

        if os.path.exists(filepath):
            os.remove(filepath)

        cursor.execute(
            "DELETE FROM resumes WHERE id=%s",
            (resume_id,)
        )

        db.commit()

    return redirect("/dashboard")


# ---------------- LOGOUT ----------------

@app.route('/logout')
def logout():

    session.clear()

    return redirect("/login")

# ---------------- AI RESUME SUMMARY ----------------

def generate_resume_summary(skills, ats_score, job_roles):

    if len(skills) == 0:
        return "No resume summary available."

    skills_text = ", ".join(skills)

    roles_text = ", ".join(job_roles)

    summary = (
        f"You have demonstrated knowledge of {skills_text}. "
        f"Based on your resume, you are suitable for roles such as "
        f"{roles_text}. "
        f"Your current ATS score is {ats_score}/100."
    )

    return summary

# ---------------- DOWNLOAD AI REPORT ----------------

@app.route('/download_report')
def download_report():

    if 'email' not in session:
        return redirect("/login")

    user_email = session['email']
    user_name = user_email.split("@")[0]

    sql = """
    SELECT resume_name
    FROM resumes
    WHERE user_email=%s
    ORDER BY upload_date DESC
    LIMIT 1
    """

    cursor.execute(sql, (user_email,))
    resume = cursor.fetchone()

    if not resume:
        return "No resume found."

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        resume[0]
    )

    resume_text = extract_resume_text(filepath)
    

    skills = extract_skills(resume_text)

    ats_score = calculate_ats_score(skills)

    suggestions = get_resume_suggestions(resume_text)

    job_roles = predict_job_roles(skills)

    companies = match_companies(skills)
    resume_summary = generate_resume_summary(
        skills,
        ats_score,
        job_roles
    )

    pdf_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        "ResumeAI_Report.pdf"
    )

    c = canvas.Canvas(pdf_path)

# ===== HEADER =====
    c.setTitle("ResumeAI Pro AI Report")

    c.setFont("Helvetica-Bold", 22)
    c.drawString(50, 800, "ResumeAI Pro")

    c.setFont("Helvetica", 14)
    c.drawString(50, 780, "AI Resume Analysis Report")

    c.line(50, 770, 550, 770)

    y = 740
    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, y, "User Information")

    y -= 25

    c.setFont("Helvetica", 12)
    c.drawString(60, y, f"Name : {user_name}")

    y -= 20

    c.drawString(60, y, f"Email : {user_email}")

    y -= 35
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Resume Analysis")

    y -= 25

# Resume Strength
    if ats_score >= 80:
        strength = "Excellent"
    elif ats_score >= 60:
        strength = "Good"
    else:
        strength = "Needs Improvement"

# Job Readiness (default if not available)
    readiness = 0

    c.setFont("Helvetica", 12)

    c.drawString(60, y, f"ATS Score : {ats_score}%")

    y -= 20

    c.drawString(60, y, f"Resume Strength : {strength}")

    y -= 20

    c.drawString(60, y, f"Job Readiness : {readiness}%")

    y -= 35

    # ---------- Resume Summary ----------

    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "AI Resume Summary")

    y -= 25

    c.setFont("Helvetica", 11)

    summary = resume_summary[:250]  # limit length so it fits nicely

    words = summary.split()

    line = ""

    for word in words:
        test_line = line + word + " "

        if len(test_line) < 75:
            line = test_line
        else:
            c.drawString(60, y, line)
            y -= 18
            line = word + " "

    if line:
        c.drawString(60, y, line)
        y -= 30

    c.setFont("Helvetica-Bold", 13)
    c.drawString(50,y,"Skills:")

    y -= 20

    for skill in skills:
        c.drawString(70,y,"• "+skill)
        y -= 20

    y -= 10

    c.drawString(50,y,"Suggestions:")

    y -= 20

    for item in suggestions:
        c.drawString(70,y,"• "+item)
        y -= 20

    y -= 10

    c.drawString(50,y,"Recommended Job Roles:")

    y -= 20

    for role in job_roles:
        c.drawString(70,y,"• "+role)
        y -= 20

    y -= 10

    c.drawString(50,y,"Matching Companies:")

    y -= 20

    for company in companies:
        c.drawString(70,y,"• "+company)
        y -= 20

    c.save()

    return send_file(
    pdf_path,
    as_attachment=True,
    download_name="ResumeAI_Report.pdf"
)

@app.route("/reset_analysis", methods=["POST"])
def reset_analysis():

    return redirect("/upload_resume")

# ---------------- RUN ----------------

if __name__ == "__main__":

    app.run(debug=True)
