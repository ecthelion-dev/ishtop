const jobsContainer = document.getElementById("jobsContainer");
const jobCount = document.getElementById("jobCount");
const jobForm = document.getElementById("jobForm");
const formMessage = document.getElementById("formMessage");
const searchInput = document.getElementById("searchInput");
const locationInput = document.getElementById("locationInput");
const jobTypeInput = document.getElementById("jobTypeInput");
const searchBtn = document.getElementById("searchBtn");
const refreshBtn = document.getElementById("refreshBtn");

let jobs = [];

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function setFormMessage(text, type) {
  formMessage.textContent = text;
  formMessage.className = "message";
  if (type) {
    formMessage.classList.add(type);
  }
}

function updateCount(count) {
  jobCount.textContent = String(count);
}

function renderJobs(list) {
  updateCount(list.length);

  if (!list.length) {
    jobsContainer.innerHTML = '<p class="empty">Hozircha mos eʼlon topilmadi.</p>';
    return;
  }

  const cards = list.map((job) => {
    const salary = job.salary ? `<span class="tag">Maosh: ${escapeHtml(job.salary)}</span>` : "";
    const experience = job.experience
      ? `<span class="tag">Tajriba: ${escapeHtml(job.experience)}</span>`
      : "";
    const requirements = job.requirements
      ? `<p><strong>Talablar:</strong> ${escapeHtml(job.requirements)}</p>`
      : "";
    const contacts = (job.phone || job.telegram)
      ? `
        <div class="contact-box">
          ${job.phone ? `<div><strong>Telefon:</strong> ${escapeHtml(job.phone)}</div>` : ""}
          ${job.telegram ? `<div><strong>Telegram:</strong> ${escapeHtml(job.telegram)}</div>` : ""}
        </div>
      `
      : "";

    return `
      <article class="job-card">
        <div class="job-card-top">
          <div>
            <h3>${escapeHtml(job.title)}</h3>
            <div class="company">${escapeHtml(job.company_name)}</div>
            <div class="tags">
              <span class="tag">${escapeHtml(job.location)}</span>
              <span class="tag">${escapeHtml(job.job_type)}</span>
              ${salary}
              ${experience}
            </div>
          </div>
          <button class="delete-btn" data-id="${job.id}">Oʻchirish</button>
        </div>
        <p>${escapeHtml(job.description)}</p>
        ${requirements}
        ${contacts}
      </article>
    `;
  });

  jobsContainer.innerHTML = cards.join("");
}

function normalize(value) {
  return String(value ?? "").trim().toLowerCase();
}

function applyFilters() {
  const keyword = normalize(searchInput.value);
  const location = normalize(locationInput.value);
  const jobType = normalize(jobTypeInput.value);

  const filtered = jobs.filter((job) => {
    const haystack = `${job.title} ${job.company_name} ${job.description} ${job.requirements}`.toLowerCase();
    const matchesKeyword = !keyword || haystack.includes(keyword);
    const matchesLocation = !location || String(job.location || "").toLowerCase().includes(location);
    const matchesType = !jobType || String(job.job_type || "").toLowerCase() === jobType;
    return matchesKeyword && matchesLocation && matchesType;
  });

  renderJobs(filtered);
}

async function loadJobs() {
  try {
    const response = await fetch("/api/jobs");
    if (!response.ok) {
      throw new Error("Eʼlonlarni yuklab bo‘lmadi.");
    }

    jobs = await response.json();
    applyFilters();
  } catch (error) {
    jobs = [];
    jobsContainer.innerHTML = `<p class="empty">${escapeHtml(error.message)}</p>`;
    updateCount(0);
  }
}

async function createJob(event) {
  event.preventDefault();
  setFormMessage("", "");

  const formData = new FormData(jobForm);
  const payload = Object.fromEntries(formData.entries());

  try {
    const response = await fetch("/api/jobs", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    const body = await response.json();
    if (!response.ok) {
      throw new Error(body.error || "Eʼlon joylashda xatolik yuz berdi.");
    }

    setFormMessage("Eʼlon muvaffaqiyatli joylandi.", "success");
    jobForm.reset();
    await loadJobs();
  } catch (error) {
    setFormMessage(error.message, "error");
  }
}

async function deleteJob(jobId) {
  const adminKey = window.prompt("Admin kalitni kiriting:");
  if (!adminKey) {
    return;
  }

  try {
    const response = await fetch(`/api/jobs/${jobId}`, {
      method: "DELETE",
      headers: {
        "X-Admin-Key": adminKey,
      },
    });

    const body = await response.json();
    if (!response.ok) {
      throw new Error(body.error || "Eʼlonni o‘chirishda xatolik yuz berdi.");
    }

    await loadJobs();
  } catch (error) {
    window.alert(error.message);
  }
}

jobsContainer.addEventListener("click", (event) => {
  const button = event.target.closest(".delete-btn");
  if (!button) {
    return;
  }

  const jobId = Number(button.dataset.id);
  if (!Number.isInteger(jobId)) {
    return;
  }
  deleteJob(jobId);
});

jobForm.addEventListener("submit", createJob);
searchBtn.addEventListener("click", applyFilters);
refreshBtn.addEventListener("click", loadJobs);
searchInput.addEventListener("input", applyFilters);
locationInput.addEventListener("input", applyFilters);
jobTypeInput.addEventListener("change", applyFilters);

loadJobs();
