"""
AI Resume Shortlisting - Web Interface using Streamlit
Beautiful, interactive dashboard for resume screening and ranking
"""
# cd ai-resume-shortlistingg
# .\.venv\Scripts\activate
# streamlit run app.py

import streamlit as st
import pandas as pd
import json
import os
from pathlib import Path
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

# Import your backend logic
from resume_parser import ResumeParser
from job_resume_matcher import CandidateRanker, JobDescriptionParser


# -------------------- SAFE RERUN (OLD + NEW STREAMLIT) --------------------
def safe_rerun():
    if hasattr(st, "rerun"):
        st.rerun()
    elif hasattr(st, "experimental_rerun"):
        st.experimental_rerun()


# -------------------- PAGE CONFIGURATION --------------------
st.set_page_config(
    page_title="AI Resume Shortlisting System",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- CUSTOM STYLING --------------------
st.markdown(
    """
    <style>
    .main { padding: 0rem 1rem; background: #f3f4f6; }
    .stAlert { margin-top: 1rem; }
    .candidate-card {
        padding: 1.5rem;
        border-radius: 0.75rem;
        border: 1px solid #e5e7eb;
        margin-bottom: 1rem;
        background-color: #ffffff;
        box-shadow: 0 10px 25px rgba(15, 23, 42, 0.06);
    }
    .metric-card {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #ec4899 100%);
        padding: 1rem;
        border-radius: 0.75rem;
        color: white;
        text-align: center;
    }
    .score-excellent { color: #16a34a; font-weight: 700; }
    .score-good { color: #eab308; font-weight: 700; }
    .score-moderate { color: #dc2626; font-weight: 700; }
    h1 { color: #111827; }
    h2, h3 { color: #1f2933; }
    .tag {
        display: inline-block;
        padding: 0.15rem 0.55rem;
        margin: 0.1rem;
        border-radius: 999px;
        background-color: #eef2ff;
        color: #3730a3;
        font-size: 0.75rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# -------------------- MAIN APPLICATION --------------------
class ResumeShortlistingApp:
    """Main application class for AI Resume Shortlisting"""

    def __init__(self):
        self.parser = ResumeParser()
        self.ranker = CandidateRanker()
        self.job_parser = JobDescriptionParser()

        defaults = {
            "parsed_resumes": [],
            "ranked_candidates": [],
            "job_description": "",
            "current_page": "Upload Resumes",
            "scores_scaled": False,
        }
        for key, default in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = default

    # -------------------- MAIN RUN --------------------
    def run(self):
        st.title("🎯 AI Resume Shortlisting System")
        st.markdown("**Intelligent Resume Screening & Job Matching powered by NLP & ML**")
        st.markdown("---")

        self.render_sidebar()
        page = st.session_state["current_page"]

        if page == "Upload Resumes":
            self.page_upload_resumes()
        elif page == "Job Description":
            self.page_job_description()
        elif page == "Rankings":
            self.page_rankings()
        elif page == "Analytics":
            self.page_analytics()

    # -------------------- SIDEBAR --------------------
    def render_sidebar(self):
        with st.sidebar:
            st.image(
                "https://via.placeholder.com/260x90/4f46e5/ffffff?text=AI+Recruiter+Studio",
                use_container_width=True,
            )
            st.markdown("---")

            st.header("📋 Navigation")
            choice = st.radio(
                "Go to:",
                ["Upload Resumes", "Job Description", "Rankings", "Analytics"],
                key="sidebar_nav",
            )
            st.session_state["current_page"] = choice

            st.markdown("---")
            st.header("📊 Snapshot")

            total_resumes = len(st.session_state.parsed_resumes)
            total_ranked = len(st.session_state.ranked_candidates)

            col_a, col_b = st.columns(2)
            col_a.metric("Resumes Parsed", total_resumes)
            col_b.metric("Ranked Candidates", total_ranked)

            if st.session_state.ranked_candidates:
                excellent = sum(
                    1
                    for c in st.session_state.ranked_candidates
                    if c.get("overall_score", 0) >= 80
                )
                st.metric("Excellent Matches (80%+)", excellent)

            st.markdown("---")
            st.caption(
                "✅ Tip: Upload only resume PDFs/DOCX/TXT. Non-resume files are auto-ignored."
            )

            st.markdown("---")
            if st.button("🗑️ Clear All Data", use_container_width=True):
                st.session_state.parsed_resumes = []
                st.session_state.ranked_candidates = []
                st.session_state.job_description = ""
                st.session_state.scores_scaled = False
                st.success("All data cleared successfully!")
                safe_rerun()

    # -------------------- PAGE: UPLOAD --------------------
    def page_upload_resumes(self):
        st.header("📤 Upload & Parse Resumes")
        col1, col2 = st.columns([2.2, 1])

        with col1:
            st.markdown("### Upload Resume Files (PDF / DOCX / TXT)")
            uploaded_files = st.file_uploader(
                "Choose resume files",
                type=["pdf", "docx", "txt"],
                accept_multiple_files=True,
                help="Upload one or more resume files. Non-resume documents will be skipped automatically.",
            )

            parse_col1, parse_col2 = st.columns([1, 1])
            with parse_col1:
                auto_clean = st.checkbox(
                    "Skip non-resume documents automatically",
                    value=True,
                    help="Files without typical resume patterns (skills, education, contact) will be ignored.",
                )
            with parse_col2:
                max_files = st.number_input(
                    "Max files to parse in one batch",
                    min_value=1,
                    max_value=100,
                    value=50,
                    step=1,
                )

            if uploaded_files and st.button("🔍 Parse All Resumes", type="primary"):
                files_to_parse = uploaded_files[:max_files]
                self.parse_uploaded_files(files_to_parse, auto_clean=auto_clean)

        with col2:
            st.markdown("### Quick Stats")
            total = len(st.session_state.parsed_resumes)
            st.info(f"**Total Parsed Resumes:** {total}")
            if total:
                avg_exp = (
                    sum(
                        r.get("total_experience_years", 0.0)
                        for r in st.session_state.parsed_resumes
                    )
                    / max(total, 1)
                )
                st.info(f"**Average Experience:** {avg_exp:.1f} years")

                distinct_skills = set()
                for r in st.session_state.parsed_resumes:
                    for group in r.get("skills", {}).values():
                        distinct_skills.update(group or [])
                st.info(f"**Unique Skills:** {len(distinct_skills)}")

        if st.session_state.parsed_resumes:
            st.markdown("---")
            st.subheader("📋 Parsed Resumes Overview")
            view_tab1, view_tab2 = st.tabs(["Cards View", "Table View"])

            with view_tab1:
                self.display_parsed_resumes()

            with view_tab2:
                self.display_parsed_resumes_table()

    def parse_uploaded_files(self, uploaded_files, auto_clean: bool = True):
        progress = st.progress(0)
        status = st.empty()
        parsed_count = 0
        skipped_non_resume = 0

        for i, file in enumerate(uploaded_files):
            status.text(f"Parsing: {file.name}")
            temp_path = f"temp_{file.name.replace(' ', '_')}"
            try:
                with open(temp_path, "wb") as f:
                    f.write(file.getbuffer())

                data = self.parser.parse_resume(temp_path) or {}

                # Heuristic: skip random PDFs/TXT that don't look like resumes
                if auto_clean and not self.is_valid_resume(data):
                    skipped_non_resume += 1
                    st.warning(
                        f"⏭️ Skipped `{file.name}` – does not look like a resume "
                        "(missing contact or skill/education information)."
                    )
                else:
                    data["filename"] = file.name
                    st.session_state.parsed_resumes.append(data)
                    parsed_count += 1
            except Exception as e:
                st.error(f"❌ Failed to parse {file.name}: {e}")
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)

            progress.progress(int((i + 1) / len(uploaded_files) * 100))

        status.empty()
        progress.empty()

        msg = f"✅ Parsed {parsed_count}/{len(uploaded_files)} files as resumes."
        if skipped_non_resume:
            msg += f" Skipped {skipped_non_resume} non-resume file(s)."
        st.success(msg)

        if parsed_count:
            st.info("Next: Go to **Job Description** tab and run matching.")
        safe_rerun()

    def is_valid_resume(self, data: dict) -> bool:
        """Simple heuristic to avoid treating arbitrary PDFs/TXT as resumes."""
        if not isinstance(data, dict):
            return False

        contact = data.get("contact", {}) or {}
        skills = data.get("skills", {}) or {}
        education = data.get("education", []) or []

        has_email_or_phone = bool(contact.get("email") or contact.get("phone"))

        skill_count = 0
        if isinstance(skills, dict):
            for group in skills.values():
                if isinstance(group, (list, tuple, set)):
                    skill_count += len(group)

        has_education = bool(education)
        long_text = len(json.dumps(data)) > 400  # structure is not too tiny

        score = 0
        if has_email_or_phone:
            score += 1
        if skill_count >= 5:
            score += 1
        if has_education:
            score += 1
        if long_text:
            score += 1

        # At least 2 signals should be present to treat as resume
        return score >= 2

    def display_parsed_resumes(self):
        for i, resume in enumerate(st.session_state.parsed_resumes):
            contact = resume.get("contact", {}) or {}
            name = contact.get("name") or resume.get("name") or "Unknown"
            email = contact.get("email", "N/A")
            phone = contact.get("phone", "N/A")
            total_exp = resume.get("total_experience_years", 0.0)

            with st.expander(f"📄 {name} ({resume.get('filename', '')})", expanded=False):
                col1, col2, col3 = st.columns([1.2, 1.0, 1.0])

                with col1:
                    st.write("**📞 Contact Info**")
                    st.write(f"📧 {email}")
                    st.write(f"📱 {phone}")

                with col2:
                    st.write("**Experience**")
                    st.write(f"⏱️ {total_exp:.1f} years")

                    roles = resume.get("experience", []) or []
                    if roles:
                        latest = roles[0]
                        title = latest.get("title") or latest.get("designation")
                        company = latest.get("company")
                        if title or company:
                            st.write("**Latest Role:**")
                            st.write(f"{title or ''} @ {company or ''}")

                with col3:
                    st.write("**Skills Summary**")
                    skills = resume.get("skills", {}) or {}
                    if skills:
                        for group_name, group_skills in list(skills.items())[:3]:
                            if not group_skills:
                                continue
                            st.write(f"_{group_name.title()}_:")
                            tags = "".join(
                                f"<span class='tag'>{s}</span>" for s in group_skills[:6]
                            )
                            st.markdown(tags, unsafe_allow_html=True)
                    else:
                        st.write("No skills detected")

                _, remove_col = st.columns([6, 1])
                with remove_col:
                    if st.button("🗑️ Remove", key=f"remove_{i}", use_container_width=True):
                        st.session_state.parsed_resumes.pop(i)
                        safe_rerun()

    def display_parsed_resumes_table(self):
        if not st.session_state.parsed_resumes:
            return

        rows = []
        for r in st.session_state.parsed_resumes:
            contact = r.get("contact", {}) or {}
            skills = r.get("skills", {}) or {}
            skill_count = sum(
                len(g) for g in skills.values() if isinstance(g, (list, tuple, set))
            )
            rows.append(
                {
                    "Name": contact.get("name") or r.get("name") or "Unknown",
                    "Email": contact.get("email", "N/A"),
                    "Phone": contact.get("phone", "N/A"),
                    "Experience (years)": r.get("total_experience_years", 0.0),
                    "Total Skills": skill_count,
                    "File": r.get("filename", ""),
                }
            )

        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True)

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download Parsed Resume Summary (CSV)",
            csv,
            "parsed_resumes_summary.csv",
            "text/csv",
        )

    # -------------------- PAGE: JOB DESCRIPTION --------------------
    def page_job_description(self):
        st.header("📝 Job Description & Matching")
        col1, col2 = st.columns([2.1, 1])

        with col1:
            job_desc = st.text_area(
                "Paste complete job description:",
                value=st.session_state.job_description,
                height=380,
                placeholder=(
                    "Paste or write the JD here...\n\nTips:\n"
                    "- Include required skills\n"
                    "- Mention experience range\n"
                    "- Add nice-to-have technologies"
                ),
            )
            st.session_state.job_description = job_desc

            colb1, colb2, colb3 = st.columns(3)
            with colb1:
                if st.button("✨ Use Sample Job"):
                    st.session_state.job_description = self.get_sample_job_description()
                    safe_rerun()

            with colb2:
                if st.button("🧹 Clear JD"):
                    st.session_state.job_description = ""
                    safe_rerun()

            with colb3:
                if st.button("🚀 Match Candidates", type="primary"):
                    if not st.session_state.parsed_resumes:
                        st.error("Please upload and parse resumes first.")
                    elif not job_desc.strip():
                        st.error("Please enter a job description.")
                    else:
                        self.match_candidates(job_desc)

        with col2:
            if st.session_state.job_description.strip():
                st.subheader("🔍 JD Insights")
                try:
                    job_data = (
                        self.job_parser.parse_job_description(
                            st.session_state.job_description
                        )
                        or {}
                    )
                    title = job_data.get("title") or "Not detected"
                    min_exp = job_data.get("min_experience", "N/A")
                    st.info(f"**Role:** {title}")
                    st.info(f"**Min Experience:** {min_exp} years")

                    key_skills = (
                        job_data.get("skills")
                        or job_data.get("must_have")
                        or []
                    )
                    if key_skills:
                        st.write("**Core Skills (from JD):**")
                        tags = "".join(
                            f"<span class='tag'>{s}</span>" for s in key_skills[:20]
                        )
                        st.markdown(tags, unsafe_allow_html=True)
                except Exception as e:
                    st.warning(f"Could not analyse JD automatically: {e}")

    # -------------------- MATCHING LOGIC --------------------
    def match_candidates(self, job_description: str):
        with st.spinner("🤖 Matching candidates with job description..."):
            try:
                ranked = self.ranker.rank_candidates(
                    st.session_state.parsed_resumes,
                    job_description,
                ) or []

                if not ranked:
                    st.error("No candidates returned from ranking model.")
                    return

                # Auto-normalize 0–1 scores to 0–100%
                self.normalize_scores(ranked)
                st.session_state.ranked_candidates = ranked
                st.success(f"✅ Ranked {len(ranked)} candidates successfully!")
                st.session_state["current_page"] = "Rankings"
                safe_rerun()
            except Exception as e:
                st.error(f"Matching failed: {e}")

    def normalize_scores(self, candidates: list):
        if not candidates or st.session_state.get("scores_scaled", False):
            return

        max_overall = max(c.get("overall_score", 0.0) for c in candidates) or 0.0

        # If model returns 0–1, convert to 0–100
        if max_overall <= 1.0:
            for c in candidates:
                for key in ["overall_score", "skills_score", "experience_score"]:
                    if key in c and isinstance(c[key], (int, float)):
                        c[key] = float(c[key]) * 100.0

        st.session_state.scores_scaled = True

    # -------------------- PAGE: RANKINGS --------------------
    def page_rankings(self):
        st.header("🏆 Candidate Rankings")
        if not st.session_state.ranked_candidates:
            st.warning(
                "No rankings yet. Please go to **Job Description** and click `Match Candidates`."
            )
            return

        self.display_ranking_metrics()
        st.markdown("---")

        candidates = st.session_state.ranked_candidates

        with st.container():
            filter_col1, filter_col2, filter_col3, filter_col4 = st.columns(
                [1, 1, 1, 1.2]
            )
            with filter_col1:
                min_score = st.slider("Minimum Score", 0, 100, 0, 5)
            with filter_col2:
                sort_by = st.selectbox("Sort By", ["Overall", "Skills", "Experience"])
            with filter_col3:
                show_count = st.number_input(
                    "Show Top N",
                    min_value=1,
                    max_value=len(candidates),
                    value=min(10, len(candidates)),
                )
            with filter_col4:
                only_strong = st.checkbox(
                    "Show only strong matches (60%+)",
                    value=False,
                )

        filtered = [c for c in candidates if c.get("overall_score", 0) >= min_score]
        if only_strong:
            filtered = [c for c in filtered if c.get("overall_score", 0) >= 60]

        if sort_by == "Skills":
            filtered.sort(key=lambda x: x.get("skills_score", 0.0), reverse=True)
        elif sort_by == "Experience":
            filtered.sort(key=lambda x: x.get("experience_score", 0.0), reverse=True)
        else:
            filtered.sort(key=lambda x: x.get("overall_score", 0.0), reverse=True)

        filtered = filtered[:show_count]

        list_tab, table_tab = st.tabs(["Detailed Cards", "Summary Table"])

        with list_tab:
            for i, c in enumerate(filtered, 1):
                self.display_candidate_card(i, c)

        with table_tab:
            self.display_rankings_table(filtered)

    def display_ranking_metrics(self):
        cands = st.session_state.ranked_candidates
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Candidates", len(cands))
        col2.metric(
            "Excellent (80%+)",
            sum(1 for c in cands if c.get("overall_score", 0) >= 80),
        )
        col3.metric(
            "Good (60–79%)",
            sum(1 for c in cands if 60 <= c.get("overall_score", 0) < 80),
        )
        avg = sum(c.get("overall_score", 0) for c in cands) / max(len(cands), 1)
        col4.metric("Avg Score", f"{avg:.1f}%")

    def display_candidate_card(self, rank: int, c: dict):
        score = float(c.get("overall_score", 0.0))
        skills_score = float(c.get("skills_score", 0.0))
        exp_score = float(c.get("experience_score", 0.0))
        total_exp = c.get("total_experience", c.get("total_experience_years", 0.0))

        color_class = (
            "score-excellent"
            if score >= 80
            else "score-good"
            if score >= 60
            else "score-moderate"
        )

        expander_label = f"#{rank}: {c.get('name', 'Unknown')} – {score:.1f}%"
        with st.expander(expander_label, expanded=rank <= 3):
            st.markdown(
                f"<div class='candidate-card'><h3 class='{color_class}'>{score:.1f}% Match</h3></div>",
                unsafe_allow_html=True,
            )

            col1, col2 = st.columns([1.7, 1.3])

            with col1:
                st.write(f"**Name:** {c.get('name', 'Unknown')}")
                st.write(f"**Email:** {c.get('email', 'N/A')}")
                st.write(f"**Experience:** {total_exp} years")
                st.write(
                    f"**Scores:** Overall {score:.1f} | Skills {skills_score:.1f} | Experience {exp_score:.1f}"
                )

                top_skills = c.get("top_skills") or c.get("matched_skills") or []
                if top_skills:
                    st.write("✅ **Top Matched Skills:**")
                    tags = "".join(
                        f"<span class='tag'>{s}</span>" for s in top_skills[:20]
                    )
                    st.markdown(tags, unsafe_allow_html=True)

            with col2:
                radar_df = pd.DataFrame(
                    {
                        "Dimension": ["Overall", "Skills", "Experience"],
                        "Score": [score, skills_score, exp_score],
                    }
                )
                fig = px.line_polar(
                    radar_df,
                    r="Score",
                    theta="Dimension",
                    line_close=True,
                )
                fig.update_traces(fill="toself")
                fig.update_layout(
                    polar=dict(radialaxis=dict(range=[0, 100])),
                    showlegend=False,
                    height=260,
                    margin=dict(l=20, r=20, t=30, b=20),
                )
                st.plotly_chart(fig, use_container_width=True)

    def display_rankings_table(self, candidates_subset: list):
        rows = []
        for idx, c in enumerate(candidates_subset, 1):
            rows.append(
                {
                    "#": idx,
                    "Name": c.get("name", "Unknown"),
                    "Email": c.get("email", "N/A"),
                    "Overall Score": round(c.get("overall_score", 0.0), 1),
                    "Skills Score": round(c.get("skills_score", 0.0), 1),
                    "Experience Score": round(c.get("experience_score", 0.0), 1),
                    "Total Experience (yrs)": c.get(
                        "total_experience", c.get("total_experience_years", 0.0)
                    ),
                }
            )

        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True)

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download Ranked Candidates (CSV)",
            csv,
            "ranked_candidates.csv",
            "text/csv",
        )

    # -------------------- PAGE: ANALYTICS --------------------
    def page_analytics(self):
        st.header("📈 Analytics & Insights")
        if not st.session_state.ranked_candidates:
            st.warning("No data available. Please rank candidates first.")
            return

        cands = st.session_state.ranked_candidates
        scores = [c.get("overall_score", 0.0) for c in cands]

        col1, col2 = st.columns(2)

        with col1:
            fig = go.Figure(
                data=[
                    go.Histogram(
                        x=scores,
                        nbinsx=10,
                    )
                ]
            )
            fig.update_layout(
                title="Overall Score Distribution",
                xaxis_title="Score (%)",
                yaxis_title="Number of Candidates",
                height=350,
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            exp_vals = [
                c.get("total_experience", c.get("total_experience_years", 0.0))
                for c in cands
            ]
            scatter_df = pd.DataFrame(
                {
                    "Experience (yrs)": exp_vals,
                    "Overall Score (%)": scores,
                    "Name": [c.get("name", "Unknown") for c in cands],
                }
            )
            fig2 = px.scatter(
                scatter_df,
                x="Experience (yrs)",
                y="Overall Score (%)",
                hover_name="Name",
            )
            fig2.update_layout(
                title="Experience vs Overall Score",
                height=350,
            )
            st.plotly_chart(fig2, use_container_width=True)

        st.markdown("---")
        st.subheader("📊 Skill Coverage (from Parsed Resumes)")

        skill_counts = {}
        for r in st.session_state.parsed_resumes:
            skills = r.get("skills", {}) or {}
            for group, values in skills.items():
                if not isinstance(values, (list, tuple, set)):
                    continue
                for s in values:
                    skill_counts[s] = skill_counts.get(s, 0) + 1

        if not skill_counts:
            st.info("No skill information available from parsed resumes.")
            return

        top_n = st.slider("Show Top N Skills", 5, 30, 15)
        skill_items = sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[
            :top_n
        ]
        skills_df = pd.DataFrame(skill_items, columns=["Skill", "Candidate Count"])

        fig3 = px.bar(skills_df, x="Skill", y="Candidate Count")
        fig3.update_layout(
            xaxis_tickangle=-45,
            height=380,
        )
        st.plotly_chart(fig3, use_container_width=True)

    # -------------------- SAMPLE JOB --------------------
    def get_sample_job_description(self) -> str:
        return (
            "Senior Python Developer (AI / ML Focus)\n"
            "Responsibilities:\n"
            "- Design and build scalable backend services in Python\n"
            "- Collaborate with data scientists to productionize ML models\n"
            "- Build REST APIs and integrate with frontend\n\n"
            "Requirements:\n"
            "- 3–5 years of professional Python experience\n"
            "- Strong experience with ML frameworks (TensorFlow, PyTorch, or scikit-learn)\n"
            "- Hands-on with SQL & relational databases\n"
            "- Experience with cloud platforms (AWS / GCP / Azure)\n"
            "- Familiar with Docker and CI/CD\n\n"
            "Nice to have:\n"
            "- Experience with React / modern JS frameworks\n"
            "- Knowledge of NLP / recommendation systems\n\n"
            "Key Skills: Python, TensorFlow, PyTorch, SQL, REST API, Docker, React, Git, AWS"
        )


# -------------------- ENTRY POINT --------------------
if __name__ == "__main__":
    ResumeShortlistingApp().run()
