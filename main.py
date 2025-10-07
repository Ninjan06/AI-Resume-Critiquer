import streamlit as st
import PyPDF2
import os
import io
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

st.set_page_config(page_title="AI Resume Critiquer", page_icon=":page_with_curl:", layout="centered")
st.title("AI Resume Critiquer")

st.markdown("Upload your resume to get AI-powered feedback")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

uploaded_file = st.file_uploader("Upload your resume (PDF)", type="pdf")
job_role = st.text_input("Paste the full job description here (optional)")
analyze = st.button("Analyze Resume")

def extract_text_from_pdf(file):
    pdf_reader = PyPDF2.PdfReader(file)
    text = ""
    for page in pdf_reader.pages:
        text += page.extract_text() + "\n"
    return text
def extract_text_from_file(file):
    if file.type == "application/pdf":
        return extract_text_from_pdf(io.BytesIO(file.read()))
    else:
        return file.read().decode("utf-8")

def extract_keywords_from_description(description):
    prompt = f"""
    You are an ATS (Applicant Tracking System) assistant.
    Analyze the following job description and extract 15 of the most important keywords, skills, tools,
    and technologies that an ATS would look for in a resume.
    Return only a comma-separated list of keywords.
    Make sure to include keywords that are commonly used in resumes and that are relevant to the job role.
    Job description: {description}
    """

    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=300,
    )
    return [kw.strip() for kw in response.choices[0].message.content.split(",")]

def calculate_ATS_score(resume_text, keywords):
    resume_lowercase = resume_text.lower()
    matched_keywords = [kw for kw in keywords if kw.lower() in resume_lowercase]
    score = round((len(matched_keywords) / len(keywords)) * 100, 2) if keywords else 0
    missing_keywords = list(set(keywords) - set(matched_keywords))
    return score, matched_keywords, missing_keywords

if analyze and uploaded_file:
    st.write("Analyzing your resume...")
    try:
        file_content = extract_text_from_file(uploaded_file)
        if not file_content:
            st.error("No text content found in the uploaded file")
            st.stop()
        
        prompt = f"""
        Please analyze this resume and provide constructive feedback.
        Focus on the following:
        1. Content clarity and impact
        2. Skills presentation
        3. Experience descriptions
        4. Specific improvements for {job_role if job_role else 'general job applications'}

        Resume content: 
        {file_content}
        Provide you feedback in a clear, structured format with specific recommendations.
        """
        client = OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[          
                {"role": "system", "content": "You are a resume screener. Provide clear, structured feedback to help the candidate improve their resume."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000,
        )
        st.markdown("### Analysis Result:")
        st.markdown(response.choices[0].message.content)
    
        if job_role.strip():
            st.markdown("### ATS Score:")
            keywords = extract_keywords_from_description(job_role)
            score, matched_keywords, missing_keywords = calculate_ATS_score(file_content, keywords)
            st.metric(label="ATS Score", value=f"{score} / 100")
            st.progress(score / 100)

            st.subheader("Matched Keywords:")
            if matched_keywords:
                st.markdown(", ".join(matched_keywords))
            else:
                st.markdown("No keywords matched")

            st.subheader("Missing Keywords:")
            if missing_keywords:
                st.markdown(", ".join(missing_keywords))
            else:
                st.markdown("No keywords missing")
            st.markdown("Incorporate these keywords into your resume to improve your ATS score.")

    except Exception as e:
        st.error(f"Error analyzing resume: {e}")
        st.stop()


