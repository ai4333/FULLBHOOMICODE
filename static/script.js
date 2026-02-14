document.addEventListener('DOMContentLoaded', () => {
    const extractBtn = document.getElementById('extract-btn');
    const statusCard = document.getElementById('status-card');
    const dataCard = document.getElementById('data-card');
    const statusMsg = document.querySelector('.status-msg');
    const progressFill = document.querySelector('.progress-fill');
    const dataContent = document.getElementById('data-content');
    const screenshotList = document.getElementById('screenshot-list');

    extractBtn.addEventListener('click', async () => {
        // Collect Inputs
        const inputs = {
            district: document.getElementById('district').value,
            taluk: document.getElementById('taluk').value,
            hobli: document.getElementById('hobli').value,
            village: document.getElementById('village').value,
            survey_number: document.getElementById('survey_number').value,
            surnoc: document.getElementById('surnoc').value || "*",
            hissa: document.getElementById('hissa').value || "*"
        };

        // UI Reset
        extractBtn.classList.add('loading');
        extractBtn.disabled = true;
        statusCard.classList.remove('hidden');
        dataCard.classList.add('hidden');
        screenshotList.innerHTML = '';

        updateStatus("Initializing browser and navigating to portal...", 10);

        try {
            const response = await fetch('/api/extract', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(inputs)
            });

            const result = await response.json();

            if (result.status === 'success') {
                updateStatus("Extraction complete! Parsing data...", 100);
                showResult(result);
            } else {
                showError(result.message);
            }
        } catch (error) {
            showError("Network error or server unavailable.");
            console.error(error);
        } finally {
            extractBtn.classList.remove('loading');
            extractBtn.disabled = false;
        }
    });

    function updateStatus(msg, progress) {
        statusMsg.textContent = msg;
        progressFill.style.width = `${progress}%`;
    }

    function showResult(result) {
        statusCard.classList.add('hidden');
        dataCard.classList.remove('hidden');

        // Render JSON
        dataContent.textContent = JSON.stringify(result.data, null, 2);

        // Render Screenshots
        if (result.automation_result.screenshot_path) {
            addScreenshot("RTC Result", result.automation_result.screenshot_path);
        }

        if (result.automation_result.mr_details && result.automation_result.mr_details.screenshots) {
            result.automation_result.mr_details.screenshots.forEach((path, index) => {
                const label = index === 0 ? "MR Popup (Top)" : "MR Popup (Bottom)";
                addScreenshot(label, path);
            });
        }
    }

    function addScreenshot(label, path) {
        const div = document.createElement('div');
        div.className = 'screenshot-item';

        const webPath = `/${path}`; // path is already static/screenshots/filename

        div.innerHTML = `
            <p style="font-size: 0.8rem; color: #94a3b8; margin-bottom: 0.5rem;">${label}</p>
            <img src="${webPath}" alt="${label}" onclick="window.open('${webPath}', '_blank')">
        `;
        screenshotList.appendChild(div);
    }

    function showError(msg) {
        statusCard.classList.remove('hidden');
        statusMsg.textContent = `Error: ${msg}`;
        statusMsg.style.color = "#f87171";
        progressFill.style.backgroundColor = "#f87171";
    }
});
