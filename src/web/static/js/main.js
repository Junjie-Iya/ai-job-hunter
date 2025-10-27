// Global state
let currentProfiles = [];
let selectedProfile = null;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    loadProfiles();
});

// Upload and analyze resume
async function uploadResume() {
    const fileInput = document.getElementById('resumeFile');
    const statusDiv = document.getElementById('uploadStatus');
    const summaryDiv = document.getElementById('profileSummary');

    if (!fileInput.files[0]) {
        showStatus(statusDiv, 'Please select a PDF file', 'error');
        return;
    }

    const formData = new FormData();
    formData.append('resume', fileInput.files[0]);

    showStatus(statusDiv, 'Analyzing resume...', 'loading');
    summaryDiv.style.display = 'none';

    try {
        const response = await fetch('/api/upload-resume', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (response.ok) {
            showStatus(statusDiv, 'Resume analyzed successfully!', 'success');
            summaryDiv.textContent = data.summary;
            summaryDiv.style.display = 'block';

            // Refresh profiles list
            loadProfiles();
        } else {
            showStatus(statusDiv, `Error: ${data.error}`, 'error');
        }
    } catch (error) {
        showStatus(statusDiv, `Error: ${error.message}`, 'error');
    }
}

// Load saved profiles
async function loadProfiles() {
    const listDiv = document.getElementById('profilesList');
    const profileSelect = document.getElementById('profileSelect');

    try {
        const response = await fetch('/api/profiles');
        const data = await response.json();

        if (response.ok) {
            currentProfiles = data.profiles;

            // Update profiles list
            if (data.profiles.length === 0) {
                listDiv.innerHTML = '<p style="color: #999;">No profiles yet. Upload a resume to get started.</p>';
            } else {
                listDiv.innerHTML = data.profiles.map(p => `
                    <div class="profile-item" onclick="selectProfile('${p.filename}')">
                        <h4>${p.name || 'Unknown'}</h4>
                        <p>${p.title || 'No title'}</p>
                        <p style="font-size: 12px; color: #999;">${new Date(p.analyzed_at).toLocaleString()}</p>
                    </div>
                `).join('');
            }

            // Update profile selector for job search
            profileSelect.innerHTML = '<option value="">No Profile</option>';
            data.profiles.forEach(p => {
                const option = document.createElement('option');
                option.value = p.filename;
                option.textContent = `${p.name || 'Unknown'} - ${p.title || 'No title'}`;
                profileSelect.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Failed to load profiles:', error);
    }
}

// Select profile
async function selectProfile(filename) {
    selectedProfile = filename;

    // Highlight selected profile
    document.querySelectorAll('.profile-item').forEach(item => {
        item.style.borderLeft = '4px solid #667eea';
    });
    event.target.closest('.profile-item').style.borderLeft = '4px solid #48bb78';

    // Auto-select in job search dropdown
    document.getElementById('profileSelect').value = filename;
}

// Search jobs
async function searchJobs() {
    const jobTitle = document.getElementById('jobTitle').value;

    // Get all selected experience levels from checkboxes
    const expLevelCheckboxes = document.querySelectorAll('input[name="expLevel"]:checked');
    const expLevels = Array.from(expLevelCheckboxes).map(cb => cb.value);

    const postedIn = document.getElementById('postedIn').value;
    const maxJobs = document.getElementById('maxJobs').value;
    const location = document.getElementById('location').value;
    const profileFilename = document.getElementById('profileSelect').value;
    const statusDiv = document.getElementById('searchStatus');
    const resultsDiv = document.getElementById('jobResults');

    if (!jobTitle) {
        showStatus(statusDiv, 'Please enter a job title', 'error');
        return;
    }

    const searchData = {
        job_title: jobTitle,
        exp_levels: expLevels,  // Changed from exp_level to exp_levels (array)
        posted_in: postedIn,
        max_jobs: parseInt(maxJobs),
        location: location,
        profile_filename: profileFilename
    };

    showStatus(statusDiv, 'Searching jobs... This may take a few minutes.', 'loading');
    resultsDiv.innerHTML = '';

    try {
        const response = await fetch('/api/search-jobs', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(searchData)
        });

        const data = await response.json();

        if (response.ok) {
            showStatus(statusDiv, `Found ${data.count} jobs!`, 'success');
            displayJobs(data.jobs);
        } else {
            showStatus(statusDiv, `Error: ${data.error}`, 'error');
        }
    } catch (error) {
        showStatus(statusDiv, `Error: ${error.message}`, 'error');
    }
}

// Display job results
function displayJobs(jobs) {
    const resultsDiv = document.getElementById('jobResults');

    if (jobs.length === 0) {
        resultsDiv.innerHTML = '<p style="color: #999;">No jobs found.</p>';
        return;
    }

    resultsDiv.innerHTML = jobs.map(job => {
        const matchScoreColor = getMatchScoreColor(job.match_score);

        return `
            <div class="job-item">
                <div class="job-header">
                    <div>
                        <div class="job-title">${job.job_title}</div>
                        <div class="company-name">${job.company_name}</div>
                    </div>
                    ${job.match_score !== null ? `
                        <div class="match-score" style="color: ${matchScoreColor}">
                            ${job.match_score.toFixed(1)}/5
                        </div>
                    ` : ''}
                </div>

                <div class="job-meta">
                    ${job.location ? `<span>${job.location}</span>` : ''}
                    ${job.job_type ? `<span>${job.job_type}</span>` : ''}
                    ${job.contract_type ? `<span>${job.contract_type}</span>` : ''}
                </div>

                ${job.match_reason ? `
                    <div class="match-reason">${job.match_reason}</div>
                ` : ''}

                ${job.technical_skills && job.technical_skills.length > 0 ? `
                    <div class="job-skills">
                        <strong>Skills:</strong>
                        ${job.technical_skills.map(s => `<span class="skill-tag">${s}</span>`).join('')}
                    </div>
                ` : ''}

                ${job.job_responsibilities ? `
                    <div class="job-description">
                        <strong>Responsibilities:</strong> ${job.job_responsibilities}
                    </div>
                ` : ''}

                ${job.job_qualifications ? `
                    <div class="job-description">
                        <strong>Qualifications:</strong> ${job.job_qualifications}
                    </div>
                ` : ''}

                <a href="${job.apply_url}" target="_blank" class="apply-btn">Apply Now</a>
            </div>
        `;
    }).join('');
}

// Helper: Get color based on match score
function getMatchScoreColor(score) {
    if (score === null || score === undefined) return '#999';
    if (score >= 4.0) return '#48bb78';  // Green
    if (score >= 3.0) return '#ed8936';  // Orange
    return '#f56565';  // Red
}

// Helper: Show status message
function showStatus(element, message, type) {
    element.textContent = message;
    element.className = `status ${type}`;
}
