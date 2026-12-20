let selectedResume = null;
let latestReport = null;
let currentQuestions = [];
let previousQuestions = [];

// Keep question history for this browser tab so fresh Gemini generations
// can avoid repeating questions during the same practice session.
try {
  previousQuestions = JSON.parse(sessionStorage.getItem('careerpilot_question_history') || '[]');
  if (!Array.isArray(previousQuestions)) previousQuestions = [];
} catch (error) {
  previousQuestions = [];
}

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
  previousQuestions = [...new Set([...previousQuestions, ...currentQuestions])].slice(-60);
  try {
    sessionStorage.setItem('careerpilot_question_history', JSON.stringify(previousQuestions));
  } catch (error) {
    // The coach still works if browser session storage is unavailable.
  }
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
        job_description: $('jd').value.trim(),
        previous_questions: previousQuestions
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
