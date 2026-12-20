from io import BytesIO
import json
import os
import re

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

try:
    from google import genai
except ImportError:  # Keep the app startable until the Gemini SDK is installed.
    genai = None
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from docx import Document
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = FastAPI(title="AI Job Match & Interview Coach")
from fastapi import Response

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="theme-color" content="#101a35">
<title>CareerPilot | AI Job Match & Interview Coach</title>
<style>
:root {
  --ink: #17233d;
  --muted: #71809b;
  --line: #e4eaf3;
  --panel: #ffffff;
  --canvas: #f4f7fc;
  --navy: #111d3a;
  --blue: #4569ed;
  --blue-dark: #3151d4;
  --mint: #dff8ed;
  --green: #16865d;
  --red: #c34c5a;
  --amber: #a56b17;
  --shadow: 0 16px 42px rgba(23, 43, 82, .07);
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--canvas); color: var(--ink); font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
button, input, textarea, select { font: inherit; }
button { cursor: pointer; }
.topbar { background: var(--navy); color: white; }
.topbar-inner { max-width: 1180px; margin: auto; padding: 17px 24px; display: flex; align-items: center; justify-content: space-between; gap: 18px; }
.brand { display: flex; align-items: center; gap: 12px; font-weight: 800; letter-spacing: -.3px; }
.brand-mark { width: 38px; height: 38px; border-radius: 12px; display: grid; place-items: center; background: linear-gradient(135deg, #7190ff, #4a5de0); font-size: 18px; box-shadow: 0 6px 18px #425be655; }
.brand small { display: block; color: #aebce0; font-size: 11px; font-weight: 500; letter-spacing: .5px; margin-top: 2px; }
.top-meta { color: #c6d0e8; font-size: 12px; border: 1px solid #ffffff2b; border-radius: 30px; padding: 8px 12px; white-space: nowrap; }
.hero { background: radial-gradient(circle at 82% 15%, #344b8b 0, transparent 30%), linear-gradient(120deg, #111d3a, #1c2e59); color: white; }
.hero-inner { max-width: 1180px; margin: auto; padding: 43px 24px 49px; }
.eyebrow { color: #aebdfb; text-transform: uppercase; letter-spacing: 1.8px; font-size: 11px; font-weight: 800; }
.hero h1 { font-size: clamp(28px, 4vw, 43px); line-height: 1.12; letter-spacing: -1.4px; max-width: 720px; margin: 12px 0; }
.hero p { color: #c5d0e8; font-size: 15px; line-height: 1.7; max-width: 690px; margin: 0; }
.hero-points { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 24px; }
.hero-point { border: 1px solid #ffffff27; border-radius: 30px; padding: 8px 12px; color: #dce5fa; font-size: 12px; }
.shell { max-width: 1180px; margin: 26px auto 60px; padding: 0 24px; }
.section-heading { display: flex; justify-content: space-between; align-items: end; gap: 18px; margin: 32px 0 15px; }
.section-heading h2 { margin: 0; font-size: 21px; letter-spacing: -.5px; }
.section-heading p { margin: 5px 0 0; color: var(--muted); font-size: 13px; }
.step-tag { color: var(--blue); background: #e9edff; border-radius: 30px; font-size: 11px; font-weight: 800; padding: 7px 11px; white-space: nowrap; }
.grid-main { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(270px, .75fr); gap: 18px; align-items: stretch; }
.card { background: var(--panel); border: 1px solid var(--line); border-radius: 18px; box-shadow: var(--shadow); padding: 23px; }
.card h3 { font-size: 16px; margin: 0 0 6px; }
.sub { color: var(--muted); font-size: 12px; line-height: 1.55; margin: 0 0 18px; }
.field-label { display: block; font-size: 12px; font-weight: 750; margin: 17px 0 8px; }
.drop-zone { border: 1.5px dashed #b9c7e2; border-radius: 14px; padding: 21px; text-align: center; background: #f9fbff; transition: .18s ease; cursor: pointer; }
.drop-zone.drag, .drop-zone:hover { border-color: var(--blue); background: #f0f3ff; }
.upload-icon { width: 42px; height: 42px; display: grid; place-items: center; margin: 0 auto 9px; background: #e9edff; color: var(--blue); border-radius: 13px; font-size: 20px; }
.drop-zone strong { display: block; font-size: 13px; }
.drop-zone span { display: block; color: var(--muted); font-size: 11px; margin-top: 5px; }
.file-info { display: none; margin-top: 10px; padding: 10px 12px; background: #f0faf5; border: 1px solid #d5f0e2; border-radius: 10px; color: #176a4d; font-size: 12px; text-align: left; }
textarea, input[type=text], select { width: 100%; border: 1px solid #dce3ee; border-radius: 11px; padding: 12px 13px; background: #fff; color: var(--ink); outline: none; transition: border .15s, box-shadow .15s; }
textarea:focus, input[type=text]:focus, select:focus { border-color: #8095f5; box-shadow: 0 0 0 3px #4569ed16; }
textarea { min-height: 178px; resize: vertical; line-height: 1.55; font-size: 13px; }
.field-hint { color: var(--muted); font-size: 11px; margin-top: 6px; }
.btn-row { display: flex; flex-wrap: wrap; gap: 9px; margin-top: 16px; }
.btn { border: 0; border-radius: 10px; padding: 11px 16px; font-weight: 750; font-size: 12px; transition: .15s; }
.btn:disabled { opacity: .55; cursor: wait; }
.btn-primary { background: var(--blue); color: white; box-shadow: 0 7px 16px #4569ed2b; }
.btn-primary:hover:not(:disabled) { background: var(--blue-dark); transform: translateY(-1px); }
.btn-soft { background: #eef1fb; color: #43547a; }
.btn-soft:hover { background: #e4e9f8; }
.side-card { background: linear-gradient(160deg, #f9faff, #f1f4ff); }
.side-icon { width: 39px; height: 39px; display: grid; place-items: center; border-radius: 12px; color: #4a63dc; background: #e5eaff; font-size: 18px; margin-bottom: 14px; }
.feature { display: flex; gap: 11px; margin-top: 17px; align-items: flex-start; }
.feature-check { flex: 0 0 22px; height: 22px; border-radius: 7px; display: grid; place-items: center; background: #e1f6ec; color: #16865d; font-size: 12px; font-weight: 900; }
.feature strong { display: block; font-size: 12px; margin-bottom: 3px; }
.feature span { display: block; color: var(--muted); font-size: 11px; line-height: 1.45; }
.results { display: none; margin-top: 18px; }
.result-top { display: grid; grid-template-columns: 190px 1fr; gap: 15px; }
.score-box { border-radius: 16px; padding: 18px; background: linear-gradient(145deg, #17264a, #2b427e); color: white; min-height: 160px; display: flex; flex-direction: column; justify-content: center; }
.score-label { color: #c7d3f1; font-size: 11px; }
.score-number { font-size: 43px; font-weight: 850; letter-spacing: -2px; margin: 5px 0 2px; }
.score-caption { color: #c7d3f1; font-size: 10px; line-height: 1.45; }
.metric-stack { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.metric { border: 1px solid var(--line); border-radius: 14px; padding: 14px; background: #fff; }
.metric strong { display: block; font-size: 23px; letter-spacing: -.6px; }
.metric span { color: var(--muted); font-size: 10px; }
.result-actions { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin: 17px 0 13px; }
.result-actions h3 { margin: 0; }
.skill-columns { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.skill-panel { border: 1px solid var(--line); border-radius: 14px; padding: 14px; min-width: 0; }
.skill-panel h4 { margin: 0 0 11px; font-size: 12px; }
.chips { display: flex; flex-wrap: wrap; gap: 7px; }
.chip { padding: 6px 9px; border-radius: 30px; font-size: 10px; line-height: 1.2; }
.chip.good { background: #e7f8ef; color: #16724f; }
.chip.missing { background: #fff0f1; color: #a93e4c; }
.chip.neutral { background: #eef2f8; color: #65728a; }
.recommendations { border: 1px solid #e4e9f8; border-radius: 14px; padding: 15px; margin-top: 12px; background: #fafbff; }
.recommendations h4 { margin: 0 0 9px; font-size: 12px; }
.recommendations ul { padding-left: 18px; margin: 0; color: #52617c; font-size: 11px; line-height: 1.8; }
.disclaimer { color: var(--muted); font-size: 10px; line-height: 1.5; margin: 12px 1px 0; }
.interview-grid { display: grid; grid-template-columns: minmax(230px, .7fr) minmax(0, 1.3fr); gap: 18px; }
.controls-card { align-self: start; }
.control-group { margin-top: 15px; }
.question-toolbar { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 13px; }
.progress-wrap { min-width: 160px; flex: 1; max-width: 270px; }
.progress-label { display: flex; justify-content: space-between; color: var(--muted); font-size: 10px; margin-bottom: 6px; }
.progress-track { height: 7px; border-radius: 10px; overflow: hidden; background: #edf0f6; }
.progress-fill { height: 100%; width: 0; border-radius: 10px; background: linear-gradient(90deg, #5575ee, #32b58c); transition: width .2s; }
.question-list { display: grid; gap: 9px; }
.question-card { border: 1px solid var(--line); border-radius: 13px; padding: 13px; display: grid; grid-template-columns: 30px 1fr auto; gap: 10px; align-items: start; background: #fff; }
.q-number { width: 27px; height: 27px; display: grid; place-items: center; border-radius: 9px; color: #4a61d2; background: #edf0ff; font-size: 11px; font-weight: 800; }
.q-text { font-size: 12px; line-height: 1.55; padding-top: 4px; }
.q-check { accent-color: #287d60; width: 16px; height: 16px; margin-top: 5px; }
.question-content { min-width: 0; }
.answer-input { min-height: 92px; margin-top: 10px; font-size: 12px; }
.feedback-box { display: none; margin-top: 10px; padding: 13px; border: 1px solid #dce7f7; border-radius: 11px; background: #f7f9ff; color: #35435f; white-space: pre-wrap; font-size: 12px; line-height: 1.65; }
.question-empty { border: 1px dashed #cbd5e5; border-radius: 14px; padding: 28px 18px; text-align: center; color: var(--muted); font-size: 12px; line-height: 1.6; }
.footer { color: #8290a8; font-size: 10px; text-align: center; padding: 22px; border-top: 1px solid var(--line); }
.toast { position: fixed; bottom: 22px; left: 50%; transform: translate(-50%, 15px); opacity: 0; pointer-events: none; background: #17233d; color: white; border-radius: 10px; padding: 11px 15px; font-size: 12px; box-shadow: var(--shadow); transition: .2s; z-index: 10; }
.toast.show { opacity: 1; transform: translate(-50%, 0); }
@media (max-width: 760px) {
  .topbar-inner { padding: 14px 17px; }
  .top-meta { display: none; }
  .hero-inner { padding: 34px 18px 38px; }
  .shell { padding: 0 15px; margin-top: 18px; }
  .grid-main, .interview-grid { grid-template-columns: 1fr; }
  .result-top { grid-template-columns: 1fr; }
  .score-box { min-height: 135px; }
  .skill-columns { grid-template-columns: 1fr; }
  .card { padding: 18px; }
  .section-heading { align-items: flex-start; }
}
</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-inner">
    <div class="brand"><div class="brand-mark">CP</div><div>CareerPilot<small>AI JOB MATCH & INTERVIEW COACH</small></div></div>
    <div class="top-meta">● &nbsp; Gemini-powered interview practice</div>
  </div>
</header>
<section class="hero">
  <div class="hero-inner">
    <div class="eyebrow">Your career preparation workspace</div>
    <h1>Make your next career move with more clarity.</h1>
    <p>Compare your resume with a job description, identify skills to strengthen, and prepare for interviews with a focused practice plan.</p>
    <div class="hero-points"><span class="hero-point">01 &nbsp; Resume insights</span><span class="hero-point">02 &nbsp; Skill gap review</span><span class="hero-point">03 &nbsp; Interview practice</span></div>
  </div>
</section>

<main class="shell">
  <div class="section-heading">
    <div><h2>Resume match analysis</h2><p>Start with your resume and the role you want to apply for.</p></div>
    <span class="step-tag">STEP 01</span>
  </div>

  <section class="grid-main">
    <div class="card">
      <h3>Build your job match report</h3>
      <p class="sub">Upload one resume and paste the job description you're targeting.</p>

      <label class="field-label" for="resume">Your resume</label>
      <input id="resume" type="file" accept=".pdf,.docx,.txt" hidden>
      <div class="drop-zone" id="dropZone" role="button" tabindex="0" aria-label="Choose or drop your resume">
        <div class="upload-icon">↑</div>
        <strong>Drop your resume here or browse files</strong>
        <span>PDF, DOCX or TXT · Maximum recommended size 5 MB</span>
        <div class="file-info" id="fileInfo"></div>
      </div>

      <label class="field-label" for="jd">Job description</label>
      <textarea id="jd" placeholder="Paste the responsibilities, requirements and skills from the job description..."></textarea>
      <div class="field-hint">Tip: Include the full job description for a more useful comparison.</div>
      <div class="btn-row">
        <button class="btn btn-primary" id="analyzeBtn" type="button">Analyze job match&nbsp; →</button>
        <button class="btn btn-soft" id="clearBtn" type="button">Clear form</button>
      </div>

      <div class="results" id="results" aria-live="polite">
        <div class="result-top">
          <div class="score-box"><div class="score-label">Overall match indicator</div><div class="score-number" id="matchScore">0%</div><div class="score-caption">A prototype estimate based on text similarity and detected skills.</div></div>
          <div class="metric-stack">
            <div class="metric"><strong id="skillCoverage">0%</strong><span>Job skill coverage</span></div>
            <div class="metric"><strong id="textSimilarity">0%</strong><span>Text similarity</span></div>
            <div class="metric"><strong id="matchedCount">0</strong><span>Matched skills</span></div>
            <div class="metric"><strong id="missingCount">0</strong><span>Skills to review</span></div>
          </div>
        </div>
        <div class="result-actions">
          <h3>Match breakdown</h3>
          <div class="btn-row" style="margin:0"><button class="btn btn-soft" id="copyReportBtn" type="button">Copy report</button><button class="btn btn-soft" id="downloadReportBtn" type="button">Download report</button></div>
        </div>
        <div class="skill-columns">
          <div class="skill-panel"><h4>✓ Skills detected in both</h4><div class="chips" id="matchedSkills"></div></div>
          <div class="skill-panel"><h4>＋ Job skills not found in resume</h4><div class="chips" id="missingSkills"></div></div>
        </div>
        <div class="recommendations"><h4>Suggested next steps</h4><ul id="recommendations"></ul></div>
        <p class="disclaimer" id="analysisNote">This is a keyword and text-similarity prototype, not a hiring decision or a validated ATS score. Check the results manually and only add skills that reflect your real experience.</p>
      </div>
    </div>

    <aside class="card side-card">
      <div class="side-icon">✦</div>
      <h3>What you'll get</h3>
      <p class="sub">A practical starting point for tailoring your application.</p>
      <div class="feature"><div class="feature-check">✓</div><div><strong>Resume skill scan</strong><span>Extracts supported skills from PDF, DOCX and text resumes.</span></div></div>
      <div class="feature"><div class="feature-check">✓</div><div><strong>Job requirement comparison</strong><span>Shows detected matches and skills worth reviewing.</span></div></div>
      <div class="feature"><div class="feature-check">✓</div><div><strong>Actionable report</strong><span>Copy your results or save a text report for later.</span></div></div>
      <div class="feature"><div class="feature-check">✓</div><div><strong>Interview practice</strong><span>Build a question set based on your target role and focus area.</span></div></div>
    </aside>
  </section>

  <div class="section-heading">
    <div><h2>Interview practice coach</h2><p>Choose a practice area and work through questions at your own pace.</p></div>
    <span class="step-tag">STEP 02</span>
  </div>

  <section class="interview-grid">
    <div class="card controls-card">
      <h3>Set up your practice</h3>
      <p class="sub">Choose the role and interview area you want to prepare for.</p>
      <div class="control-group"><label class="field-label" for="role">Target role</label><input id="role" type="text" value="AI Engineer" placeholder="Example: AI Engineer"></div>
      <div class="control-group"><label class="field-label" for="category">Question category</label><select id="category"><option value="mixed">Mixed practice</option><option value="technical">Technical</option><option value="hr">HR and introduction</option><option value="behavioral">Behavioral</option><option value="project">Project explanation</option></select></div>
      <div class="control-group"><label class="field-label" for="questionCount">Number of questions</label><select id="questionCount"><option value="5">5 questions</option><option value="8" selected>8 questions</option><option value="10">10 questions</option><option value="12">12 questions</option></select></div>
      <div class="btn-row"><button class="btn btn-primary" id="generateBtn" type="button">Generate Gemini questions&nbsp; →</button></div>
      <p class="disclaimer">Gemini creates role-specific questions. Write an answer and request personalized feedback from the AI interviewer.</p>
    </div>

    <div class="card">
      <div class="question-toolbar">
        <div><h3 style="margin:0">Your practice set</h3><p class="sub" id="questionSubtitle" style="margin:4px 0 0">Your questions will appear here.</p></div>
        <div class="progress-wrap"><div class="progress-label"><span>Practice progress</span><span id="progressText">0 / 0 done</span></div><div class="progress-track"><div class="progress-fill" id="progressFill"></div></div></div>
      </div>
      <div class="question-empty" id="questionEmpty">No questions generated yet.<br>Choose a role and click <strong>Generate questions</strong> to begin.</div>
      <div class="question-list" id="questionList"></div>
    </div>
  </section>
</main>
<footer class="footer">CareerPilot · AI Job Match & Interview Coach · Prototype for learning and interview preparation</footer>
<div class="toast" id="toast" role="status"></div>

<script>
let selectedResume = null;
let latestReport = null;
let currentQuestions = [];

const $ = (id) => document.getElementById(id);

function showToast(message) {
  const toast = $('toast');
  toast.textContent = message;
  toast.classList.add('show');
  window.setTimeout(() => toast.classList.remove('show'), 2400);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[character]);
}

function setResume(file) {
  if (!file) return;
  const allowed = ['.pdf', '.docx', '.txt'];
  const lowerName = file.name.toLowerCase();
  if (!allowed.some((extension) => lowerName.endsWith(extension))) {
    showToast('Please choose a PDF, DOCX or TXT file.');
    return;
  }
  if (file.size > 10 * 1024 * 1024) {
    showToast('This file is larger than 10 MB. Choose a smaller resume.');
    return;
  }
  selectedResume = file;
  $('resume').files = createFileList(file);
  $('fileInfo').style.display = 'block';
  $('fileInfo').textContent = '✓ ' + file.name + ' · ' + (file.size / 1024).toFixed(0) + ' KB';
}

function createFileList(file) {
  const transfer = new DataTransfer();
  transfer.items.add(file);
  return transfer.files;
}

$('dropZone').addEventListener('click', () => $('resume').click());
$('dropZone').addEventListener('keydown', (event) => {
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault();
    $('resume').click();
  }
});
$('resume').addEventListener('change', (event) => setResume(event.target.files[0]));
['dragenter', 'dragover'].forEach((name) => $('dropZone').addEventListener(name, (event) => {
  event.preventDefault();
  $('dropZone').classList.add('drag');
}));
['dragleave', 'drop'].forEach((name) => $('dropZone').addEventListener(name, (event) => {
  event.preventDefault();
  $('dropZone').classList.remove('drag');
}));
$('dropZone').addEventListener('drop', (event) => setResume(event.dataTransfer.files[0]));

function renderChips(elementId, skills, kind) {
  const element = $(elementId);
  if (!skills || skills.length === 0) {
    element.innerHTML = '<span class="chip neutral">No skills detected</span>';
    return;
  }
  element.innerHTML = skills.map((skill) => `<span class="chip ${kind}">${escapeHtml(skill)}</span>`).join('');
}

function buildReportText(data) {
  return [
    'CAREERPILOT - RESUME MATCH REPORT',
    '=================================',
    `Overall match indicator: ${data.match_score}%`,
    `Job skill coverage: ${data.skill_match_score}%`,
    `Text similarity: ${data.text_similarity}%`,
    '',
    `Matched skills: ${(data.matched_skills || []).join(', ') || 'None detected'}`,
    `Skills to review: ${(data.missing_skills || []).join(', ') || 'None detected'}`,
    '',
    'Suggested next steps:',
    ...(data.recommendations || []).map((item, index) => `${index + 1}. ${item}`),
    '',
    'Note: Prototype estimate only. Not a hiring decision or validated ATS score.'
  ].join('\n');
}

function displayAnalysis(data) {
  latestReport = data;
  $('matchScore').textContent = data.match_score + '%';
  $('skillCoverage').textContent = data.skill_match_score + '%';
  $('textSimilarity').textContent = data.text_similarity + '%';
  $('matchedCount').textContent = (data.matched_skills || []).length;
  $('missingCount').textContent = (data.missing_skills || []).length;
  renderChips('matchedSkills', data.matched_skills, 'good');
  renderChips('missingSkills', data.missing_skills, 'missing');
  const recommendations = data.recommendations || [];
  $('recommendations').innerHTML = recommendations.length
    ? recommendations.map((item) => `<li>${escapeHtml(item)}</li>`).join('')
    : '<li>Review the detected skills and tailor your resume to the role.</li>';
  $('results').style.display = 'block';
  $('results').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

$('analyzeBtn').addEventListener('click', async () => {
  const jobDescription = $('jd').value.trim();
  if (!selectedResume) {
    showToast('Upload your resume first.');
    return;
  }
  if (!jobDescription) {
    showToast('Paste the job description first.');
    $('jd').focus();
    return;
  }

  const button = $('analyzeBtn');
  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = 'Analyzing your resume...';
  $('results').style.display = 'none';

  try {
    const formData = new FormData();
    formData.append('resume', selectedResume);
    formData.append('job_description', jobDescription);
    const response = await fetch('/api/analyze', { method: 'POST', body: formData });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || data.error || 'Analysis failed.');
    if (data.error) throw new Error(data.error);
    displayAnalysis(data);
    showToast('Your resume analysis is ready.');
  } catch (error) {
    showToast(error.message || 'Could not analyze the resume.');
  } finally {
    button.disabled = false;
    button.textContent = originalText;
  }
});

$('clearBtn').addEventListener('click', () => {
  selectedResume = null;
  latestReport = null;
  $('resume').value = '';
  $('jd').value = '';
  $('fileInfo').style.display = 'none';
  $('fileInfo').textContent = '';
  $('results').style.display = 'none';
  showToast('Analysis form cleared.');
});

$('copyReportBtn').addEventListener('click', async () => {
  if (!latestReport) return;
  try {
    await navigator.clipboard.writeText(buildReportText(latestReport));
    showToast('Report copied to clipboard.');
  } catch (error) {
    showToast('Clipboard access is unavailable in this browser.');
  }
});

$('downloadReportBtn').addEventListener('click', () => {
  if (!latestReport) return;
  const blob = new Blob([buildReportText(latestReport)], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = 'careerpilot_resume_match_report.txt';
  anchor.click();
  URL.revokeObjectURL(url);
  showToast('Report download started.');
});

function updatePracticeProgress() {
  const checks = [...document.querySelectorAll('.practice-check')];
  const completed = checks.filter((check) => check.checked).length;
  $('progressText').textContent = `${completed} / ${checks.length} done`;
  $('progressFill').style.width = checks.length ? `${(completed / checks.length) * 100}%` : '0%';
}

function displayQuestions(data) {
  currentQuestions = data.questions || [];
  $('questionEmpty').style.display = currentQuestions.length ? 'none' : 'block';
  $('questionSubtitle').textContent = `${data.category_label || 'AI practice'} · ${data.role || 'Target role'}`;
  $('questionList').innerHTML = currentQuestions.map((question, index) => `
    <article class="question-card">
      <div class="q-number">${index + 1}</div>
      <div class="question-content">
        <div class="q-text">${escapeHtml(question)}</div>
        <textarea class="answer-input" id="answer-${index}" rows="4" placeholder="Write your answer here..."></textarea>
        <div class="btn-row" style="margin-top:8px">
          <button class="btn btn-soft evaluate-btn" type="button" data-index="${index}">Evaluate my answer</button>
        </div>
        <div class="feedback-box" id="feedback-${index}" aria-live="polite"></div>
      </div>
      <input class="q-check practice-check" type="checkbox" aria-label="Mark question ${index + 1} as practiced">
    </article>
  `).join('');
  document.querySelectorAll('.practice-check').forEach((checkbox) => checkbox.addEventListener('change', updatePracticeProgress));
  updatePracticeProgress();
}

$('questionList').addEventListener('click', async (event) => {
  const button = event.target.closest('.evaluate-btn');
  if (!button) return;

  const index = Number(button.dataset.index);
  const answer = $(`answer-${index}`).value.trim();
  const feedbackBox = $(`feedback-${index}`);

  if (!answer) {
    showToast('Write your answer before requesting feedback.');
    $(`answer-${index}`).focus();
    return;
  }

  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = 'Gemini is reviewing...';
  feedbackBox.style.display = 'block';
  feedbackBox.textContent = 'Reviewing your answer...';

  try {
    const response = await fetch('/api/evaluate-answer', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        role: $('role').value.trim() || 'AI Engineer',
        question: currentQuestions[index],
        answer,
        job_description: $('jd').value.trim()
      })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || data.error || 'Could not evaluate this answer.');
    feedbackBox.textContent = data.feedback || 'No feedback was returned.';
    showToast('AI feedback is ready.');
  } catch (error) {
    feedbackBox.textContent = 'Error: ' + (error.message || 'Could not evaluate this answer.');
  } finally {
    button.disabled = false;
    button.textContent = originalText;
  }
});

$('generateBtn').addEventListener('click', async () => {
  const role = $('role').value.trim() || 'AI Engineer';
  const category = $('category').value;
  const count = $('questionCount').value;
  const button = $('generateBtn');
  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = 'Preparing questions...';

  try {
    const response = await fetch('/api/questions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        role,
        category,
        count: Number(count),
        job_description: $('jd').value.trim()
      })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || data.error || 'Could not generate questions.');
    displayQuestions(data);
    showToast('Your interview practice set is ready.');
  } catch (error) {
    showToast(error.message || 'Could not generate questions.');
  } finally {
    button.disabled = false;
    button.textContent = originalText;
  }
});
</script>
</body>
</html>'''


SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "SQL",
    "MySQL", "PostgreSQL", "MongoDB", "Machine Learning", "Deep Learning",
    "Natural Language Processing", "NLP", "Generative AI", "LLM", "RAG",
    "Prompt Engineering", "TensorFlow", "PyTorch", "Scikit-learn", "Pandas",
    "NumPy", "OpenCV", "Computer Vision", "Data Analysis", "Data Visualization",
    "Power BI", "Tableau", "FastAPI", "Flask", "Django", "REST API",
    "Docker", "Kubernetes", "Git", "GitHub", "AWS", "Azure", "Google Cloud",
    "React", "Node.js", "HTML", "CSS", "Excel", "Statistics",
    "Data Structures", "Algorithms", "MLOps", "Vector Database", "LangChain",
    "Hugging Face", "Transformers", "Keras", "PySpark", "Linux", "Agile"
]


def extract_resume(file_bytes: bytes, filename: str) -> str:
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        reader = PdfReader(BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if name.endswith(".docx"):
        doc = Document(BytesIO(file_bytes))
        return "\n".join(paragraph.text for paragraph in doc.paragraphs)
    if name.endswith(".txt"):
        return file_bytes.decode("utf-8", errors="ignore")
    raise ValueError("Please upload a PDF, DOCX, or TXT resume.")


def find_skills(text: str) -> list[str]:
    found = []
    for skill in SKILLS:
        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"
        if re.search(pattern, text, flags=re.IGNORECASE):
            found.append(skill)
    return found


@app.get("/", response_class=HTMLResponse)
def home():
    return HTML


@app.get("/health")
def health():
    return {"status": "ok", "app": "AI Job Match & Interview Coach"}


@app.post("/api/analyze")
async def analyze(resume: UploadFile = File(...), job_description: str = Form(...)):
    try:
        filename = resume.filename or "resume"
        resume_text = extract_resume(await resume.read(), filename)
        if not resume_text.strip():
            return {"error": "Could not extract readable text. Try a text-based PDF or DOCX resume."}
        if not job_description.strip():
            return {"error": "Please provide a job description."}

        try:
            vectorizer = TfidfVectorizer(stop_words="english")
            matrix = vectorizer.fit_transform([resume_text, job_description])
            text_similarity = round(
                float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0]) * 100, 1
            )
        except ValueError:
            text_similarity = 0.0

        resume_skills = find_skills(resume_text)
        job_skills = find_skills(job_description)
        matched = [skill for skill in job_skills if skill in resume_skills]
        missing = [skill for skill in job_skills if skill not in resume_skills]

        skill_match_score = round((len(matched) / len(job_skills)) * 100) if job_skills else 0
        if job_skills:
            match_score = round((skill_match_score * 0.75) + (text_similarity * 0.25))
        else:
            match_score = round(text_similarity)

        recommendations = []
        if missing:
            recommendations.append(
                "Review the missing job skills and build evidence for them through coursework or projects. Only list a skill if you can support it with real experience."
            )
            recommendations.append(
                "Where you genuinely have relevant experience, add a clear project or work example showing how you used the matched skills."
            )
        else:
            recommendations.append(
                "The detected skills overlap with the job description. Make that evidence easy to find in your summary, skills and project sections."
            )
        if text_similarity < 20:
            recommendations.append(
                "Use relevant wording from the job description where it accurately describes your experience; include specific responsibilities and project outcomes."
            )
        recommendations.append(
            "Review the extracted skill list manually. This prototype may miss synonyms, context and skills written in an unusual format."
        )

        return {
            "match_score": match_score,
            "skill_match_score": skill_match_score,
            "text_similarity": text_similarity,
            "resume_skills": resume_skills,
            "job_skills": job_skills,
            "matched_skills": matched,
            "missing_skills": missing,
            "recommendations": recommendations,
            "note": "Prototype estimate based on TF-IDF text similarity and a predefined skill keyword list. It is not a hiring decision or validated ATS score."
        }
    except Exception as error:
        return {"error": str(error)}


QUESTION_BANK = {
    "technical": [
        "Explain the main technical skills required for the {role} role and how you have used them.",
        "Describe the steps you follow to understand a problem before choosing a technical solution.",
        "How do you test your code or solution to make sure it works correctly?",
        "Tell me about a technical concept you learned recently and explain it in simple terms.",
        "How would you investigate a program that is producing an unexpected result?",
        "How do you use Git or another version-control tool when working on a project?",
        "What trade-offs do you consider when choosing a tool, library or framework?",
        "How would you improve the performance or reliability of an application?",
        "For an AI/ML task, how would you prepare data and evaluate whether a model is useful?",
        "How would you explain an API and its role in connecting a frontend to a backend?",
        "What is one technical area you are currently improving, and what is your learning plan?",
        "How would you document a technical solution so another developer can maintain it?"
    ],
    "hr": [
        "Tell me about yourself and the skills you would bring to the {role} role.",
        "Why are you interested in this role?",
        "What are your strongest qualities, and how have you demonstrated them?",
        "What is one area you are actively working to improve?",
        "Why should we consider you for this opportunity as a fresher?",
        "What kind of work environment helps you do your best work?",
        "How do you respond when you receive feedback or have to correct a mistake?",
        "Where would you like to develop professionally over the next few years?",
        "Are you comfortable learning a new tool or technology when a project requires it?",
        "What motivates you to complete a challenging task?",
        "How would you explain your career goal to someone outside the technology field?",
        "Do you have any questions about the role or the team?"
    ],
    "behavioral": [
        "Tell me about a time you had to learn something quickly to complete a task.",
        "Describe a challenge you faced in a team and how you handled it.",
        "Tell me about a mistake you made and what you learned from it.",
        "Describe a situation where you had to manage more than one deadline.",
        "Give an example of how you helped a teammate or classmate.",
        "Tell me about a time you received feedback and used it to improve your work.",
        "Describe a problem you solved even though the first approach did not work.",
        "How do you handle a disagreement about how a task should be completed?",
        "Tell me about a goal you set and the steps you took to achieve it.",
        "Describe a time you had to explain a complex idea in simple language.",
        "How do you stay organized when working on a long-term project?",
        "What would you do if you realized you might miss a deadline?"
    ],
    "project": [
        "Explain a project you built that is relevant to the {role} role.",
        "What problem does your project solve, and who would benefit from it?",
        "Explain the architecture and the main components of your project.",
        "Why did you choose the technologies and tools used in your project?",
        "What was your individual contribution to the project?",
        "Describe the most difficult issue you faced while building the project.",
        "How did you test the project and check that its main features worked?",
        "What would happen when a user gives invalid or incomplete input?",
        "What would you improve if you had another month to work on the project?",
        "How would you deploy the project and make it available to users?",
        "What did you learn from building this project?",
        "How would you explain your project's value to a non-technical person?"
    ]
}


@app.get("/api/questions")
def questions(role: str = "AI Engineer", category: str = "mixed", count: int = 8):
    safe_role = role.strip()[:80] or "AI Engineer"
    safe_count = max(3, min(count, 12))
    category = category.lower().strip()

    if category == "mixed":
        selected = []
        for key in ("hr", "technical", "project", "behavioral"):
            selected.extend(QUESTION_BANK[key][:3])
        category_label = "Mixed practice"
    elif category in QUESTION_BANK:
        selected = QUESTION_BANK[category]
        category_label = {
            "technical": "Technical",
            "hr": "HR and introduction",
            "behavioral": "Behavioral",
            "project": "Project explanation",
        }[category]
    else:
        return {"error": "Choose a valid question category."}

    formatted = [question.format(role=safe_role) for question in selected[:safe_count]]
    return {
        "role": safe_role,
        "category": category,
        "category_label": category_label,
        "questions": formatted,
    }


# Gemini-powered interview coach
class InterviewQuestionRequest(BaseModel):
    role: str = Field(default="AI Engineer", max_length=100)
    category: str = Field(default="mixed", max_length=30)
    count: int = Field(default=8, ge=3, le=12)
    job_description: str = Field(default="", max_length=8000)


class AnswerEvaluationRequest(BaseModel):
    role: str = Field(default="AI Engineer", max_length=100)
    question: str = Field(min_length=3, max_length=1200)
    answer: str = Field(min_length=2, max_length=8000)
    job_description: str = Field(default="", max_length=8000)


def gemini_text(prompt: str, max_output_tokens: int = 1800) -> str:
    """Send a prompt to Gemini without exposing the API key to the browser."""
    if genai is None:
        raise HTTPException(
            status_code=503,
            detail="Gemini SDK is missing. Run: python -m pip install google-genai",
        )

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Gemini API key is not configured. Set GEMINI_API_KEY in PowerShell and restart the server.",
        )

    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    try:
        # Google AI Studio express-mode API keys use the GenerateContent API.
        # The Interactions API requires a project-bound key and Gemini platform IAM.
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config={
                "max_output_tokens": max_output_tokens,
            },
        )
        result = (response.text or "").strip()
        if not result:
            raise HTTPException(status_code=502, detail="Gemini returned an empty response. Please try again.")
        return result
    except HTTPException:
        raise
    except Exception as error:
        message = str(error)
        if "429" in message or "RESOURCE_EXHAUSTED" in message:
            raise HTTPException(
                status_code=429,
                detail="Gemini free-tier quota or rate limit reached. Check your AI Studio rate limits and try again later.",
            )
        if "403" in message or "PERMISSION_DENIED" in message:
            raise HTTPException(
                status_code=403,
                detail="Gemini access was denied for this key or model. Check your AI Studio project, model access and free-tier eligibility.",
            )
        if "404" in message or "NOT_FOUND" in message:
            raise HTTPException(
                status_code=404,
                detail=f"Gemini model '{model_name}' was not found or is unavailable to this project. Check AI Studio model access or set GEMINI_MODEL to an available model.",
            )
        raise HTTPException(status_code=502, detail=f"Gemini request failed: {message[:500]}")


def normalize_target_role(raw_role: str) -> str:
    """Correct a small set of common role-entry typos before prompting Gemini."""
    role = (raw_role or "").strip()[:100] or "AI Engineer"
    typo_map = {
        "cheif": "Chef",
        "cheff": "Chef",
        "chief cook": "Chef",
    }
    return typo_map.get(role.casefold(), role)


@app.post("/api/questions")
def generate_gemini_questions(request: InterviewQuestionRequest):
    safe_role = normalize_target_role(request.role)
    category_names = {
        "mixed": "a balanced mix of role-specific knowledge, HR, behavioral and work/project questions",
        "technical": "role-specific professional/technical knowledge and practical problem-solving",
        "hr": "HR, communication, motivation and role-fit screening",
        "behavioral": "behavioral questions about real workplace situations in this occupation",
        "project": "relevant work, projects, responsibilities, challenges and personal contribution",
    }
    category = request.category.lower().strip()
    if category not in category_names:
        raise HTTPException(status_code=400, detail="Choose a valid interview question category.")

    job_context = request.job_description.strip()[:6000]
    chef_guidance = ""
    if safe_role.casefold() in {"chef", "cook", "head chef", "commis chef", "sous chef"}:
        chef_guidance = """
SPECIAL ROLE RULES FOR CHEF / COOK:
- Treat this as a hospitality and food-service job, NOT an IT or software job.
- Appropriate topics include food preparation, cooking methods, kitchen hygiene, food safety, knife and equipment safety, ingredient quality, menu planning, portion control, food cost, teamwork, kitchen organisation, handling busy service, dietary requirements and customer satisfaction.
- For the behavioral category, ask about workplace situations in a kitchen (for example: handling several orders during a rush, resolving a disagreement with kitchen staff, correcting a dish, following food-safety procedures, or responding to a customer's dietary needs).
- NEVER ask about HTML, CSS, JavaScript, Python, databases, software development, debugging code, APIs or machine-learning unless the job description explicitly makes those skills relevant.
"""

    prompt = f"""You are an experienced and supportive interview coach for jobs in ALL industries and occupations. You are NOT automatically a software or IT interviewer. First understand the exact target occupation, then write questions only about that occupation.

Target role: {safe_role}
Question category: {category_names[category]}
Number of questions: exactly {request.count}
Candidate level: student / fresher unless the job description indicates otherwise.
Job description (may be empty):
{job_context or 'Not provided. Base every question on the target role itself.'}

{chef_guidance}
STRICT RELEVANCE RULES:
1. Every question must clearly fit the target role: {safe_role}.
2. Respect the selected category. For Behavioral, ask about past or hypothetical workplace situations, not technical trivia or coding exercises.
3. Do not default to programming, computers, databases, software, or AI. Include those topics ONLY when the target role or the supplied job description genuinely requires them.
4. If the role name contains a typo, infer the most likely occupation from context. In particular, "cheif" means "Chef" in this request.
5. If a job description is supplied, use it as additional context, but do not let unrelated terms override the target occupation.
6. Use simple, clear English suitable for a student or fresher. Make questions realistic, distinct and answerable in an interview.
7. Generate exactly {request.count} questions. Do not include answers, headings, numbering, markdown or explanations.

Before returning, check each question: would an interviewer hiring a {safe_role} reasonably ask it in a {category} interview? If not, replace it.

Return ONLY a valid JSON object in this exact format:
{{"questions": ["First question?", "Second question?"]}}
"""

    raw = gemini_text(prompt, max_output_tokens=1800)
    cleaned = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw, flags=re.IGNORECASE)
    try:
        parsed = json.loads(cleaned)
        questions_list = parsed.get("questions", []) if isinstance(parsed, dict) else []
    except json.JSONDecodeError:
        questions_list = [
            re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip()
            for line in cleaned.splitlines()
        ]
        questions_list = [line for line in questions_list if line and "{" not in line and "}" not in line]

    questions_list = [str(item).strip() for item in questions_list if str(item).strip()]
    questions_list = questions_list[: request.count]
    if not questions_list:
        raise HTTPException(status_code=502, detail="Gemini did not return usable questions. Please try again.")

    category_labels = {
        "mixed": "Mixed AI interview practice",
        "technical": "Technical interview",
        "hr": "HR and introduction",
        "behavioral": "Behavioral interview",
        "project": "Project explanation",
    }
    return {
        "role": safe_role,
        "category": category,
        "category_label": category_labels[category],
        "questions": questions_list,
        "source": "Gemini AI",
    }


@app.post("/api/evaluate-answer")
def evaluate_interview_answer(request: AnswerEvaluationRequest):
    safe_role = request.role.strip() or "AI Engineer"
    prompt = f"""You are a supportive, honest interview coach helping a student or fresher prepare for the {safe_role} role.

Interview question:
{request.question.strip()}

Candidate's answer:
{request.answer.strip()}

Job description (optional context):
{request.job_description.strip()[:5000] or 'Not provided.'}

Evaluate only what the candidate actually wrote. Do not invent experience, projects, skills or achievements for them. Give feedback in simple, encouraging English using this exact structure:

Overall assessment: (one or two sentences)

What was good:
- (two specific points, when supported by the answer)

What to improve:
- (two practical improvements; be kind but honest)

Suggested stronger answer:
(Provide a short example answer based only on the facts in the candidate's answer. Use [add your real example] placeholders where details are missing. Do not fabricate personal experience.)

Interview tip:
(One actionable tip for answering this type of question.)

Keep the feedback concise and useful for a beginner. Do not claim the evaluation is an objective hiring score.
"""
    feedback = gemini_text(prompt, max_output_tokens=1400)
    return {"feedback": feedback, "source": "Gemini AI"}
