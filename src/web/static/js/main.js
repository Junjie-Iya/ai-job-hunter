// Global state
let currentProfiles = [];
let selectedProfile = null;
let currentLanguage = 'en';  // 'en' or 'zh'
let showMatchScore = true;
let jobsData = [];  // Store all job data

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    loadProfiles();
    setupEventListeners();
});

// Setup event listeners
function setupEventListeners() {
    // Match score toggle
    const matchScoreToggle = document.getElementById('showMatchScore');
    if (matchScoreToggle) {
        matchScoreToggle.addEventListener('change', (e) => {
            showMatchScore = e.target.checked;
            refreshJobDisplay();
        });
    }
}

// Toggle language
function toggleLanguage() {
    currentLanguage = currentLanguage === 'en' ? 'zh' : 'en';

    // Update UI
    const langIcon = document.getElementById('langIcon');
    const langText = document.getElementById('langText');

    if (currentLanguage === 'zh') {
        langIcon.textContent = '🇨🇳';
        langText.textContent = '中文';
    } else {
        langIcon.textContent = '🇺🇸';
        langText.textContent = 'EN';
    }

    // Refresh job display with new language
    refreshJobDisplay();
}

// Refresh job display based on current settings
function refreshJobDisplay() {
    if (jobsData.length > 0) {
        displayJobs(jobsData);
    }
}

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
                listDiv.innerHTML = '<p style="color: #999; font-size: 0.9em;">No profiles yet. Upload a resume to get started.</p>';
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
        item.classList.remove('selected');
    });
    event.target.closest('.profile-item').classList.add('selected');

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
        exp_levels: expLevels,
        posted_in: postedIn,
        max_jobs: parseInt(maxJobs),
        location: location,
        profile_filename: profileFilename
    };

    showStatus(statusDiv, 'Searching jobs... Jobs will appear as they are found.', 'loading');

    // Clear jobs and show loading
    jobsData = [];
    resultsDiv.innerHTML = `
        <div class="empty-state">
            <div class="empty-icon">⏳</div>
            <h3>Searching for jobs...</h3>
            <p>Jobs will appear here as they are found</p>
        </div>
    `;

    try {
        // Use Server-Sent Events for streaming updates
        const response = await fetch('/api/search-jobs-stream', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(searchData)
        });

        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.error || 'Search failed');
        }

        // Read the stream
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        // Clear empty state on first job
        let firstJob = true;

        while (true) {
            const {value, done} = await reader.read();

            if (done) break;

            buffer += decoder.decode(value, {stream: true});

            // Process complete SSE messages
            const lines = buffer.split('\n\n');
            buffer = lines.pop() || ''; // Keep incomplete message in buffer

            for (const line of lines) {
                if (!line.trim() || line.startsWith(':')) continue; // Skip empty or comment lines

                const match = line.match(/^data: (.+)$/);
                if (!match) continue;

                try {
                    const event = JSON.parse(match[1]);

                    if (event.type === 'job') {
                        // Add job to data and display
                        jobsData.push(event.data);

                        // Clear empty state on first job
                        if (firstJob) {
                            resultsDiv.innerHTML = '';
                            firstJob = false;
                        }

                        // Append new job card
                        const cardHTML = createJobCard(event.data);
                        resultsDiv.insertAdjacentHTML('beforeend', cardHTML);

                        showStatus(statusDiv, `Found ${jobsData.length} jobs so far...`, 'loading');

                    } else if (event.type === 'complete') {
                        showStatus(statusDiv, `Search complete! Found ${event.count} jobs.`, 'success');

                    } else if (event.type === 'error') {
                        showStatus(statusDiv, `Error: ${event.message}`, 'error');
                        if (jobsData.length === 0) {
                            resultsDiv.innerHTML = `
                                <div class="empty-state">
                                    <div class="empty-icon">❌</div>
                                    <h3>Search failed</h3>
                                    <p>${event.message}</p>
                                </div>
                            `;
                        }
                    }
                } catch (e) {
                    console.error('Failed to parse SSE message:', e);
                }
            }
        }

        // If no jobs found
        if (jobsData.length === 0) {
            resultsDiv.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">📭</div>
                    <h3>No jobs found</h3>
                    <p>Try adjusting your search criteria</p>
                </div>
            `;
        }

    } catch (error) {
        showStatus(statusDiv, `Error: ${error.message}`, 'error');
        resultsDiv.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">❌</div>
                <h3>Connection error</h3>
                <p>${error.message}</p>
            </div>
        `;
    }
}

// Display job results as cards
function displayJobs(jobs) {
    const resultsDiv = document.getElementById('jobResults');

    if (jobs.length === 0) {
        resultsDiv.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">📭</div>
                <h3>No jobs found</h3>
                <p>Try adjusting your search criteria</p>
            </div>
        `;
        return;
    }

    resultsDiv.innerHTML = jobs.map(job => createJobCard(job)).join('');
}

// Create a beautiful job card
function createJobCard(job) {
    const lang = currentLanguage;

    // Get language-specific content
    const responsibilities = lang === 'zh' ? (job.job_responsibilities_zh || job.job_responsibilities) : job.job_responsibilities;
    const qualifications = lang === 'zh' ? (job.job_qualifications_zh || job.job_qualifications) : job.job_qualifications;
    const companyDesc = lang === 'zh' ? (job.company_description_zh || job.company_description) : job.company_description;
    const matchReason = lang === 'zh' ? (job.match_reason_zh || job.match_reason) : job.match_reason;
    const recommendationReason = lang === 'zh' ? (job.recommendation_reason_zh || job.recommendation_reason) : job.recommendation_reason;

    // Match score styling
    const matchScoreClass = getMatchScoreClass(job.match_score);
    const hasMatchScore = job.match_score !== null && job.match_score !== undefined && job.match_score > 0;

    // Recommendation score styling
    const recommendationScoreClass = getRecommendationScoreClass(job.recommendation_score);
    const hasRecommendationScore = job.recommendation_score !== null && job.recommendation_score !== undefined;

    // Determine if Easy Apply
    const isEasyApply = job.apply_url && job.apply_url.toLowerCase().includes('easy apply');

    return `
        <div class="job-card">
            <!-- Header: Logo, Company, Title -->
            <div class="card-header">
                ${job.company_logo_url ? `
                    <img src="${job.company_logo_url}" alt="${job.company_name} logo" class="company-logo"
                         onerror="this.style.display='none'">
                ` : ''}
                <div class="company-name">${job.company_name}</div>
                <div class="job-title">${job.job_title}</div>
            </div>

            <!-- Location & Salary -->
            <div class="location-salary">
                ${job.location ? `
                    <span class="info-badge location">📍 ${job.location}</span>
                ` : ''}
                ${job.salary && job.salary !== 'unknown' ? `
                    <span class="info-badge salary">💰 ${job.salary}</span>
                ` : ''}
                ${job.job_type ? `
                    <span class="info-badge">${job.job_type}</span>
                ` : ''}
                ${job.contract_type ? `
                    <span class="info-badge">${job.contract_type}</span>
                ` : ''}
            </div>

            ${showMatchScore && hasMatchScore ? `
                <div style="text-align: center;">
                    <span class="match-score-badge ${matchScoreClass}">
                        ⭐ Match: ${job.match_score.toFixed(1)}/5.0
                    </span>
                    ${matchReason ? `
                        <p style="color: #718096; font-size: 0.9em; font-style: italic; margin-top: 8px;">
                            ${matchReason}
                        </p>
                    ` : ''}
                </div>
            ` : ''}

            ${hasRecommendationScore ? `
                <div style="text-align: center; margin-top: ${showMatchScore && hasMatchScore ? '12px' : '0'};">
                    <span class="recommendation-badge ${recommendationScoreClass}">
                        ${lang === 'zh' ? '💡 推荐指数' : '💡 Recommendation'}: ${job.recommendation_score.toFixed(1)}/5.0
                    </span>
                    ${recommendationReason ? `
                        <div class="recommendation-points">
                            ${recommendationReason.split('\n').map(point => point.trim()).filter(p => p).map(point =>
                                `<div class="recommendation-point">${point}</div>`
                            ).join('')}
                        </div>
                    ` : ''}
                </div>
            ` : ''}

            ${(showMatchScore && hasMatchScore) || hasRecommendationScore ? `<div class="divider"></div>` : ''}

            <!-- Job Description -->
            ${responsibilities ? `
                <div class="card-section">
                    <h3>${lang === 'zh' ? '📋 岗位职责' : '📋 Responsibilities'}</h3>
                    <p>${responsibilities}</p>
                </div>
            ` : ''}

            ${qualifications ? `
                <div class="card-section">
                    <h3>${lang === 'zh' ? '✅ 任职要求' : '✅ Qualifications'}</h3>
                    <p>${qualifications}</p>
                </div>
            ` : ''}

            ${companyDesc ? `
                <div class="card-section">
                    <h3>${lang === 'zh' ? '🏢 公司介绍' : '🏢 About Company'}</h3>
                    <p>${companyDesc}</p>
                </div>
            ` : ''}

            <!-- Skills -->
            ${(job.technical_skills && job.technical_skills.length > 0) || (job.language_skills && job.language_skills.length > 0) ? `
                <div class="card-section">
                    <h3>${lang === 'zh' ? '🔧 技能要求' : '🔧 Required Skills'}</h3>
                    <div class="skills-container">
                        ${job.technical_skills ? job.technical_skills.map(skill =>
                            `<span class="skill-tag">${skill}</span>`
                        ).join('') : ''}
                        ${job.language_skills ? job.language_skills.map(lang_skill =>
                            `<span class="language-tag">${typeof lang_skill === 'object' ? `${lang_skill.language} (${lang_skill.level})` : lang_skill}</span>`
                        ).join('') : ''}
                    </div>
                </div>
            ` : ''}

            <div class="divider"></div>

            <!-- Apply Button and Download Button -->
            <div class="card-actions">
                <a href="${job.apply_url}" target="_blank" class="apply-button ${isEasyApply ? 'easy-apply' : ''}">
                    ${isEasyApply ?
                        (lang === 'zh' ? '🚀 快速申请 (LinkedIn)' : '🚀 Easy Apply on LinkedIn') :
                        (lang === 'zh' ? '🔗 前往申请' : '🔗 Apply Now')
                    }
                </a>
                <button onclick='downloadCardPython(${JSON.stringify(job)})' class="download-button">
                    📥 ${lang === 'zh' ? '保存为图片' : 'Save as Image'}
                </button>
            </div>
        </div>
    `;
}

// Get match score CSS class
function getMatchScoreClass(score) {
    if (score === null || score === undefined) return '';
    if (score >= 4.0) return 'high';
    if (score >= 3.0) return 'medium';
    return 'low';
}

// Get recommendation score CSS class
function getRecommendationScoreClass(score) {
    if (score === null || score === undefined) return '';
    if (score >= 4.0) return 'high';
    if (score >= 3.0) return 'medium';
    return 'low';
}

// Helper: Show status message
function showStatus(element, message, type) {
    element.textContent = message;
    element.className = `status ${type}`;
}

// Download job card as image using Playwright screenshot
async function downloadCardPython(jobData) {
    try {
        console.log('Downloading job card with Playwright screenshot...');

        const response = await fetch('/api/screenshot-job-card', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                job: jobData,
                language: currentLanguage,
                show_match_score: showMatchScore
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to generate screenshot');
        }

        // Get the blob
        const blob = await response.blob();
        console.log('Screenshot received, size:', blob.size);

        // Extract filename from Content-Disposition header
        const contentDisposition = response.headers.get('Content-Disposition');
        let filename = 'job_card.jpg';
        if (contentDisposition) {
            const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
            if (filenameMatch && filenameMatch[1]) {
                filename = filenameMatch[1].replace(/['"]/g, '');
            }
        }

        // Download the file
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);

        console.log('Download complete:', filename);

    } catch (error) {
        console.error('Failed to download card:', error);
        alert(`Failed to download image: ${error.message}\n\nPlease check the browser console for details.`);
    }
}
