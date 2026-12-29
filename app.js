const form = document.getElementById("analyzeForm");
const resumeInput = document.getElementById("resume");
const dropZone = document.getElementById("dropZone");
const fileTitle = document.getElementById("fileTitle");
const fileSub = document.getElementById("fileSub");
const filePill = document.getElementById("filePill");
const jd = document.getElementById("job_description");
const charCount = document.getElementById("charCount");
const errorBox = document.getElementById("errorBox");
const loading = document.getElementById("loading");
const results = document.getElementById("results");
const analyzeBtn = document.getElementById("analyzeBtn");

resumeInput.addEventListener("change", () => showFile(resumeInput.files[0]));
jd.addEventListener("input", () => charCount.textContent = `${jd.value.length} characters`);

["dragenter","dragover"].forEach(evt => dropZone.addEventListener(evt, e => {
  e.preventDefault(); dropZone.classList.add("drag");
}));
["dragleave","drop"].forEach(evt => dropZone.addEventListener(evt, e => {
  e.preventDefault(); dropZone.classList.remove("drag");
}));
dropZone.addEventListener("drop", e => {
  const f = e.dataTransfer.files[0];
  if (f) {
    const dt = new DataTransfer(); dt.items.add(f); resumeInput.files = dt.files; showFile(f);
  }
});

function showFile(file) {
  if (!file) return;
  fileTitle.textContent = file.name;
  fileSub.textContent = "PDF selected and ready to analyze";
  filePill.hidden = false;
  filePill.textContent = `${(file.size / 1024 / 1024).toFixed(2)} MB`;
}

form.addEventListener("submit", async e => {
  e.preventDefault();
  errorBox.hidden = true; results.hidden = true; loading.hidden = false;
  analyzeBtn.disabled = true;
  const data = new FormData(form);
  try {
    const response = await fetch("/analyze", {method:"POST", body:data});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Analysis failed.");
    renderResults(result);
  } catch(err) {
    errorBox.textContent = err.message;
    errorBox.hidden = false;
  } finally {
    loading.hidden = true;
    analyzeBtn.disabled = false;
  }
});

function renderResults(r) {
  document.getElementById("resumeName").textContent = r.resume_name;
  document.getElementById("score").textContent = `${r.score}%`;
  document.getElementById("scoreTitle").textContent =
    r.score >= 80 ? "Strong alignment with this role" :
    r.score >= 60 ? "A promising starting point" :
    r.score >= 40 ? "Some important gaps to address" : "Significant changes may be needed";
  document.getElementById("disclaimer").textContent = r.disclaimer;
  document.getElementById("skillScore").textContent = `${r.skill_score}%`;
  document.getElementById("sectionScore").textContent = `${r.section_score}%`;
  document.getElementById("keywordScore").textContent = `${r.keyword_score}%`;
  document.getElementById("scoreRing").style.background =
    `conic-gradient(#176b4b ${r.score * 3.6}deg, #dce9df 0deg)`;

  fillChips("matchedSkills", r.matched, false);
  fillChips("missingSkills", r.missing, true);
  document.getElementById("matchedCount").textContent = r.matched.length;
  document.getElementById("missingCount").textContent = r.missing.length;
  document.getElementById("matchedEmpty").hidden = r.matched.length > 0;
  document.getElementById("missingEmpty").hidden = r.missing.length > 0;

  const list = document.getElementById("suggestions");
  list.innerHTML = "";
  r.suggestions.forEach(s => {
    const li = document.createElement("li");
    li.textContent = s;
    list.appendChild(li);
  });
  results.hidden = false;
  results.scrollIntoView({behavior:"smooth", block:"start"});
}
function fillChips(id, values, missing) {
  const container = document.getElementById(id);
  container.innerHTML = "";
  values.forEach(value => {
    const span = document.createElement("span");
    span.className = missing ? "chip missing" : "chip";
    span.textContent = value;
    container.appendChild(span);
  });
}
document.getElementById("resetBtn").addEventListener("click", () => {
  form.reset(); fileTitle.textContent = "Drop your resume here";
  fileSub.textContent = "or click to browse · PDF up to 8 MB";
  filePill.hidden = true; charCount.textContent = "0 characters";
  results.hidden = true; errorBox.hidden = true;
  window.scrollTo({top:0, behavior:"smooth"});
});
