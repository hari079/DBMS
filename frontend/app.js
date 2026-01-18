// API Configuration
const API_BASE_URL = 'http://localhost:5000/api';

// State Management
let currentUser = null;
let currentToken = null;
let activeSession = null;
let monitoringInterval = null;
let heartbeatSimInterval = null;
let currentDetectionsData = [];
let currentDoctorReviews = [];

// ==================== INITIALIZATION ====================

document.addEventListener('DOMContentLoaded', () => {
    checkAuth();
    setupEventListeners();

    // Export dashboard loaders for global access (e.g. from Confirm actions)
    window.loadDoctorDashboard = loadDoctorDashboard;
    window.loadNurseDashboard = loadNurseDashboard;
    window.loadPatientDashboard = loadPatientDashboard;
    window.loadDashboard = loadDashboard;
});

// ==================== AUTHENTICATION & NAVIGATION ====================

function checkAuth() {
    const token = localStorage.getItem('token');
    const user = localStorage.getItem('user');

    const authNav = document.getElementById('auth-nav-links');

    if (token && user) {
        currentToken = token;
        currentUser = JSON.parse(user);
        updateNavigationForRole(currentUser.user_type);
        showRoleBasedDashboard(currentUser.user_type);
        const navLinks = document.getElementById('main-nav-links');
        if (navLinks) navLinks.style.display = 'flex';
        if (authNav) authNav.style.display = 'none';
    } else {
        showScreen('landing-screen');
        const navLinks = document.getElementById('main-nav-links');
        if (navLinks) navLinks.style.display = 'none';
        if (authNav) authNav.style.display = 'flex';
    }
}

function updateNavigationForRole(userType) {
    const navLinks = document.getElementById('main-nav-links');
    const authNav = document.getElementById('auth-nav-links');
    const dashboardLink = document.getElementById('dashboard-link');
    const profileLink = document.getElementById('profile-link');

    if (navLinks) navLinks.style.display = 'flex';
    if (authNav) authNav.style.display = 'none';

    const existingRoleLinks = document.querySelectorAll('.role-nav-link');
    existingRoleLinks.forEach(link => link.remove());

    const sessionsLink = document.getElementById('sessions-link');
    const detectionsLink = document.getElementById('detections-link');
    const alertsLink = document.getElementById('alerts-link');

    if (userType === 'patient') {
        dashboardLink.textContent = 'My Dashboard';
        if (sessionsLink) sessionsLink.style.display = 'block';
        if (detectionsLink) detectionsLink.style.display = 'block';
        if (alertsLink) alertsLink.style.display = 'block';
    } else if (userType === 'doctor') {
        dashboardLink.textContent = 'Doctor Dashboard';
        if (sessionsLink) sessionsLink.style.display = 'none';
        if (detectionsLink) detectionsLink.style.display = 'none';
        if (alertsLink) alertsLink.style.display = 'block';

        const patientsLink = document.createElement('a');
        patientsLink.href = '#';
        patientsLink.className = 'nav-link role-nav-link';
        patientsLink.id = 'doctor-patients-link';
        patientsLink.textContent = 'My Patients';
        patientsLink.onclick = () => {
            showScreen('doctor-patients-screen');
            loadDoctorPatients();
        };
        dashboardLink.insertAdjacentElement('afterend', patientsLink);

        const reviewsLink = document.createElement('a');
        reviewsLink.href = '#';
        reviewsLink.className = 'nav-link role-nav-link';
        reviewsLink.id = 'doctor-reviews-link';
        reviewsLink.textContent = 'Reviews';
        reviewsLink.onclick = () => {
            showScreen('doctor-reviews-screen');
            loadDoctorReviews();
        };
        dashboardLink.insertAdjacentElement('afterend', reviewsLink);
    } else if (userType === 'nurse') {
        dashboardLink.textContent = 'Nurse Dashboard';
        if (sessionsLink) sessionsLink.style.display = 'block';
        if (detectionsLink) detectionsLink.style.display = 'none';
        if (alertsLink) alertsLink.style.display = 'block';

        const patientsLink = document.createElement('a');
        patientsLink.href = '#';
        patientsLink.className = 'nav-link role-nav-link';
        patientsLink.id = 'nurse-patients-link';
        patientsLink.textContent = 'Patients';
        patientsLink.onclick = () => {
            showScreen('nurse-patients-screen');
            loadNursePatients();
        };
        dashboardLink.insertAdjacentElement('afterend', patientsLink);

        const devicesLink = document.createElement('a');
        devicesLink.href = '#';
        devicesLink.className = 'nav-link role-nav-link';
        devicesLink.id = 'nurse-devices-link';
        devicesLink.textContent = 'Devices';
        devicesLink.onclick = () => {
            showScreen('nurse-devices-screen');
            loadNurseDevices();
        };
        dashboardLink.insertAdjacentElement('afterend', devicesLink);
    } else if (userType === 'admin') {
        dashboardLink.textContent = 'Admin Console';
        if (sessionsLink) sessionsLink.style.display = 'none'; // Hidden as requested
        if (detectionsLink) detectionsLink.style.display = 'none'; // Hidden as requested
        if (alertsLink) alertsLink.style.display = 'block';

        const usersLink = document.createElement('a');
        usersLink.href = '#';
        usersLink.className = 'nav-link role-nav-link';
        usersLink.id = 'admin-users-link';
        usersLink.textContent = 'Manage Users';
        usersLink.onclick = () => {
            showScreen('admin-dashboard-screen');
            loadAdminDashboard();
        };
        dashboardLink.insertAdjacentElement('afterend', usersLink);
    }

    const newSessionBtn = document.getElementById('new-session-btn');
    if (newSessionBtn) {
        if (userType === 'nurse' || userType === 'patient') {
            newSessionBtn.style.display = 'none';
        } else {
            newSessionBtn.style.display = 'block';
        }
    }
}

function showRoleBasedDashboard(userType) {
    if (userType === 'patient') {
        showScreen('patient-dashboard-screen');
        loadPatientDashboard();
    } else if (userType === 'doctor') {
        showScreen('doctor-dashboard-screen');
        loadDoctorDashboard();
    } else if (userType === 'nurse') {
        showScreen('nurse-dashboard-screen');
        loadNurseDashboard();
    } else if (userType === 'admin') {
        showScreen('admin-dashboard-screen');
        loadAdminDashboard();
    } else {
        showScreen('dashboard-screen');
        loadDashboard();
    }
}

function showScreen(screenId) {
    const protectedScreens = ['dashboard-screen', 'sessions-screen', 'detections-screen',
        'alerts-screen', 'profile-screen', 'patient-dashboard-screen',
        'doctor-dashboard-screen', 'nurse-dashboard-screen', 'admin-dashboard-screen',
        'doctor-patients-screen', 'doctor-reviews-screen',
        'nurse-patients-screen', 'nurse-devices-screen'];

    if (protectedScreens.includes(screenId)) {
        if (!currentToken || !currentUser) {
            showScreen('login-screen');
            return;
        }
    }

    document.querySelectorAll('.screen').forEach(screen => {
        screen.classList.remove('active');
    });
    const target = document.getElementById(screenId);
    if (target) target.classList.add('active');
}

// ==================== SCREEN LOADS & DISPLAYS ====================

async function loadDashboard() {
    try {
        const stats = await apiCall('/dashboard/stats');
        document.getElementById('stat-sessions').textContent = stats.total_sessions || 0;
        document.getElementById('stat-detections').textContent = stats.total_detections || 0;
        document.getElementById('stat-alerts').textContent = stats.unread_alerts || stats.critical_alerts || 0;

        const detections = await apiCall('/detections?limit=5');
        displayRecentDetections(detections.slice(0, 5));
        await loadPersonalizedReport();
    } catch (error) {
        console.error('Error loading dashboard:', error);
    }
}

function displayRecentDetections(detections) {
    const container = document.getElementById('recent-detections');
    if (!container) return;
    if (!detections || detections.length === 0) {
        container.innerHTML = '<p class="empty-state">No detections yet</p>';
        return;
    }
    container.innerHTML = detections.map(detection => `
        <div class="detection-item ${detection.severity}">
            <div class="item-header">
                <span class="item-title">${detection.arrhythmia_type}</span>
                <span class="badge badge-${detection.severity}">${detection.severity}</span>
            </div>
            <div class="item-meta">
                Confidence: ${detection.confidence_score}% | ${new Date(detection.detected_at).toLocaleString()}
            </div>
        </div>
    `).join('');
}

async function loadSessions() {
    try {
        const sessions = await apiCall('/sessions');
        const container = document.getElementById('sessions-list');
        if (!container) return;
        if (!sessions || !Array.isArray(sessions) || sessions.length === 0) {
            container.innerHTML = '<p class="empty-state">No sessions found</p>';
            return;
        }
        container.innerHTML = sessions.map(session => `
            <div class="session-item">
                <div class="item-header">
                    <span class="item-title">Session #${session.session_id}</span>
                    <span class="badge">${session.status}</span>
                </div>
                <div class="item-meta">
                    Started: ${new Date(session.session_start_time).toLocaleString()}<br>
                    Duration: ${session.duration_minutes || 0} minutes<br>
                    Avg HR: ${session.average_heart_rate || 'N/A'} BPM
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error:', error);
    }
}

async function loadDetections() {
    try {
        currentDetectionsData = await apiCall('/detections');
        renderDetections(currentDetectionsData);
    } catch (error) {
        console.error('Error:', error);
    }
}

function renderDetections(detections) {
    const container = document.getElementById('detections-list');
    if (!container) return;

    if (!detections || !Array.isArray(detections) || detections.length === 0) {
        container.innerHTML = '<p class="empty-state">No detections found</p>';
        return;
    }
    container.innerHTML = detections.map(detection => `
        <div class="detection-item ${detection.severity}">
            <div class="item-header">
                <span class="item-title">${detection.arrhythmia_type}</span>
                <span class="badge badge-${detection.severity}">${detection.severity}</span>
            </div>
            <div class="item-meta">
                Patient: ${detection.first_name} ${detection.last_name}<br>
                Confidence: ${detection.confidence_score}%<br>
                Detected: ${new Date(detection.detected_at).toLocaleString()}<br>
                ${detection.is_confirmed ? '✓ Confirmed' : 'Pending'}
            </div>
        </div>
    `).join('');
}

function filterDetections() {
    const filterValue = document.getElementById('detection-filter').value;
    console.log("Filtering by:", filterValue);
    if (!currentDetectionsData) currentDetectionsData = [];

    if (filterValue === 'all') {
        renderDetections(currentDetectionsData);
    } else {
        const filtered = currentDetectionsData.filter(d =>
            d.arrhythmia_type && d.arrhythmia_type.trim() === filterValue
        );
        console.log("Filtered count:", filtered.length);
        renderDetections(filtered);
    }
}

async function loadAlerts() {
    try {
        const alerts = await apiCall('/alerts');
        const container = document.getElementById('alerts-list');
        if (!container) return;
        if (!alerts || !Array.isArray(alerts) || alerts.length === 0) {
            container.innerHTML = '<p class="empty-state">No alerts</p>';
            return;
        }
        container.innerHTML = alerts.map(alert => `
            <div class="alert-item ${alert.severity}">
                <div class="item-header">
                    <span class="item-title">${alert.message}</span>
                    <span class="badge badge-${alert.severity}">${alert.severity}</span>
                </div>
                <div class="item-meta">
                    Patient: ${alert.first_name} ${alert.last_name}<br>
                    ${new Date(alert.created_at).toLocaleString()}
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error:', error);
    }
}

// ==================== PATIENT DASHBOARD ====================

async function loadPatientDashboard() {
    try {
        const stats = await apiCall('/dashboard/stats');
        document.getElementById('patient-stat-sessions').textContent = stats.total_sessions || 0;
        document.getElementById('patient-stat-detections').textContent = stats.total_detections || 0;
        document.getElementById('patient-stat-alerts').textContent = stats.unread_alerts || 0;

        const detections = await apiCall('/detections?limit=5');


        const container = document.getElementById('patient-recent-readings');
        if (container) {
            if (!detections || detections.length === 0) {
                container.innerHTML = '<p class="empty-state">No readings yet</p>';
            } else {
                container.innerHTML = detections.map(reading => `
                    <div class="reading-item">
                        <div class="item-header">
                            <span class="item-title">Reading #${reading.reading_id}</span>
                            <span class="badge">${new Date(reading.detected_at).toLocaleDateString()}</span>
                        </div>
                        <div class="item-meta">HR: ${reading.heart_rate || 'N/A'} BPM</div>
                    </div>
                `).join('');
            }
        }
        await loadPersonalizedReport();

        // Check for active session existing from external source
        checkActiveSession();

    } catch (error) {
        console.error('Error:', error);
    }
}

// ==================== DOCTOR DASHBOARD ====================

async function loadDoctorDashboard() {
    try {
        const stats = await apiCall('/dashboard/stats');
        document.getElementById('doctor-stat-patients').textContent = stats.total_patients || 0;
        document.getElementById('doctor-stat-pending').textContent = stats.pending_reviews || 0;
        document.getElementById('doctor-stat-critical').textContent = stats.critical_alerts || 0;
        document.getElementById('doctor-stat-sessions').textContent = stats.last_month_sessions || 0;

        const alerts = await apiCall('/alerts');
        document.getElementById('doctor-stat-alerts').textContent = alerts.length || 0;
        document.getElementById('doctor-stat-health').textContent = 'Live';
        document.getElementById('doctor-stat-health').style.color = '#27ae60';

        const patients = await apiCall('/patients');
        displayDoctorPatients(patients.slice(0, 5), 'doctor-patients-list');

        const detections = await apiCall('/detections');
        const pending = detections.filter(d => !d.is_confirmed);
        displayDoctorPendingReviews(pending.slice(0, 5));

        await loadPersonalizedReport();
    } catch (error) {
        console.error('Error:', error);
    }
}

async function loadDoctorPatients() {
    try {
        const patients = await apiCall('/patients');
        displayDoctorPatients(patients, 'doctor-all-patients');
    } catch (error) { console.error(error); }
}

function displayDoctorPatients(patients, containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;
    if (!patients || patients.length === 0) {
        container.innerHTML = '<p class="empty-state">No patients found</p>';
        return;
    }
    container.innerHTML = patients.map(p => `
        <div class="patient-item">
            <div class="item-header">
                <span class="item-title">${p.first_name} ${p.last_name}</span>
                <button class="btn-secondary" onclick="viewPatientDetails(${p.patient_id})">Details</button>
            </div>
            <div class="item-meta">Email: ${p.email} | DOB: ${p.date_of_birth}</div>
        </div>
    `).join('');
}

async function loadDoctorReviews() {
    try {
        currentDoctorReviews = await apiCall('/detections');
        // Default filter to Pending if not set, or keep existing selection
        filterDoctorReviews();
    } catch (error) { console.error(error); }
}

function renderDoctorReviews(detections) {
    const container = document.getElementById('doctor-reviews-list');
    if (!container) return;
    if (!detections || detections.length === 0) {
        container.innerHTML = '<p class="empty-state">No reviews found</p>';
        return;
    }
    container.innerHTML = detections.map(d => {
        let status = 'Pending';
        if (d.confirmed_at) {
            status = d.is_confirmed ? 'Confirmed' : 'Rejected';
        }
        const showActions = !d.confirmed_at;

        return `
        <div class="review-item ${d.severity}">
            <div class="item-header">
                <span class="item-title">${d.arrhythmia_type}</span>
                <span class="badge badge-${d.severity}">${d.severity}</span>
            </div>
            <div class="item-meta">
                Patient: ${d.first_name} ${d.last_name}<br>
                Conf: ${d.confidence_score}% | Status: <strong>${status}</strong>
                ${d.confirmed_at ? `<br><small>Reviewed: ${new Date(d.confirmed_at).toLocaleString()}</small>` : ''}
            </div>
            ${showActions ? `<div class="review-actions">
                <button class="btn-primary" onclick="confirmDetection(${d.detection_id})">Confirm</button>
                <button class="btn-secondary" onclick="rejectDetection(${d.detection_id})">Reject</button>
            </div>` : ''}
        </div>
        `;
    }).join('');
}

function filterDoctorReviews() {
    const filterValue = document.getElementById('review-filter').value;
    console.log("Filtering reviews by:", filterValue);

    if (!currentDoctorReviews) return;

    let filtered = [];
    if (filterValue === 'all') {
        filtered = currentDoctorReviews;
    } else if (filterValue === 'pending') {
        filtered = currentDoctorReviews.filter(d => !d.confirmed_at);
    } else if (filterValue === 'confirmed') {
        filtered = currentDoctorReviews.filter(d => d.confirmed_at && d.is_confirmed);
    }

    renderDoctorReviews(filtered);
}

// ==================== NURSE DASHBOARD ====================

async function loadNurseDashboard() {
    try {
        const stats = await apiCall('/dashboard/stats');
        document.getElementById('nurse-stat-active').textContent = stats.total_patients || 0;
        document.getElementById('nurse-stat-alerts').textContent = stats.priority_alerts || 0;
        document.getElementById('nurse-stat-sessions').textContent = stats.last_month_sessions || 0;

        const sessions = await apiCall('/sessions');
        const active = sessions.filter(s => s.status === 'active');
        const container = document.getElementById('nurse-active-sessions');
        if (container) {
            if (active.length === 0) {
                container.innerHTML = '<p class="empty-state">No active sessions</p>';
            } else {
                container.innerHTML = active.map(s => `
                    <div class="session-item">
                        <div class="item-header"><span class="item-title">Session #${s.session_id}</span></div>
                        <div class="item-meta">Patient: ${s.first_name} ${s.last_name}</div>
                    </div>
                `).join('');
            }
        }
        await loadPersonalizedReport();
    } catch (error) { console.error(error); }
}

async function loadNursePatients() {
    try {
        const patients = await apiCall('/patients');
        const container = document.getElementById('nurse-all-patients');
        if (!container) return;
        if (!patients || patients.length === 0) {
            container.innerHTML = '<p class="empty-state">No patients found</p>';
            return;
        }
        container.innerHTML = patients.map(p => `
            <div class="patient-item">
                <div class="item-header">
                    <span class="item-title">${p.first_name} ${p.last_name}</span>
                    <button class="btn-secondary" onclick="viewPatientDetails(${p.patient_id})">View</button>
                </div>
                <div class="item-meta">Email: ${p.email}</div>
            </div>
        `).join('');
    } catch (error) { console.error(error); }
}

async function loadNurseDevices() {
    try {
        const devices = await apiCall('/devices');
        const container = document.getElementById('nurse-devices-list');
        if (!container) return;
        if (!devices || devices.length === 0) {
            container.innerHTML = '<p class="empty-state">No devices found</p>';
            return;
        }
        container.innerHTML = devices.map(d => `
            <div class="device-item">
                <div class="item-header">
                    <span class="item-title">${d.model || 'ECG Monitor'}</span>
                    <span class="badge ${d.is_active ? 'badge-low' : 'badge-high'}">${d.is_active ? 'Active' : 'Inactive'}</span>
                </div>
                <div class="item-meta">
                    Serial: ${d.device_serial_number}<br>
                    Assigned to: ${d.first_name ? d.first_name + ' ' + d.last_name : 'Unassigned'}
                </div>
            </div>
        `).join('');
    } catch (error) { console.error(error); }
}

// ==================== GLOBAL ACTIONS ====================

async function viewPatientDetails(patientId) {
    console.log("viewPatientDetails called with ID:", patientId);
    const modal = document.getElementById('details-modal');
    const modalBody = document.getElementById('modal-body');
    if (!modal || !modalBody) {
        console.error("Modal elements not found!");
        return;
    }
    modalBody.innerHTML = '<p>Loading details...</p>';
    modal.style.display = "block";

    try {
        console.log("Fetching details for patient:", patientId);
        const patient = await apiCall(`/patients/${patientId}`);
        const patientAlerts = await apiCall(`/alerts?patient_id=${patientId}`);

        console.log("Received data:", { patient, alerts: patientAlerts });
        const userType = currentUser ? currentUser.user_type : null;

        const alertsHtml = (patientAlerts && patientAlerts.length > 0)
            ? patientAlerts.map(a => `
                <div class="alert-item ${a.severity}" style="padding: 0.8rem; margin-bottom: 0.5rem; font-size: 0.9rem;">
                    <strong>${a.message}</strong> - 
                    <span class="badge badge-${a.severity}">${a.severity}</span><br>
                    <small>${new Date(a.created_at).toLocaleString()}</small>
                </div>
            `).join('')
            : '<p>No alerts on record.</p>';

        if (userType === 'doctor') {
            modalBody.innerHTML = `
            <h2>Patient Health Record</h2>
            <div class="report-card" style="margin-top: 1rem; padding: 1.5rem; border-radius: 8px;">
                <div class="item-header">
                    <span class="item-title" style="color: white; font-size: 1.5rem;">${patient.first_name} ${patient.last_name}</span>
                    <span class="badge badge-low">Patient ID: ${patient.patient_id}</span>
                </div>
                <p style="color: white; opacity: 0.9;">DOB: ${patient.date_of_birth} | Gender: ${patient.gender}</p>
            </div>
            
            <div class="card">
                <h3>Contact Information</h3>
                <p><strong>Email:</strong> ${patient.email}</p>
                <p><strong>Phone:</strong> ${patient.phone}</p>
                <p><strong>Address:</strong> ${patient.address}</p>
            </div>

            <div class="card">
                <h3>Patient Alerts</h3>
                <div class="alerts-list">
                    ${alertsHtml}
                </div>
            </div>

            <div class="card">
                <h3>Medical History</h3>
                <p>${patient.medical_history || 'No records found.'}</p>
            </div>
            
            <div class="card">
                <h3>Assigned Device</h3>
                    <p>Device ID: <strong>Device-00${patient.patient_id}</strong> (Assigned)</p>
            </div>
        `;
        } else if (userType === 'nurse') {
            modalBody.innerHTML = `
            <h2>Device Configuration</h2>
            <div class="card">
                <h3>Patient Information</h3>
                <p><strong>Name:</strong> ${patient.first_name} ${patient.last_name}</p>
                <p><strong>ID:</strong> ${patient.patient_id}</p>
            </div>
            
            <div class="stat-card" style="margin-bottom: 1rem; border-left: 5px solid #27ae60;">
                <h3>Device Status</h3>
                <p class="stat-value" style="color: #27ae60;">Active</p>
            </div>

            <div class="stats-grid">
                <div class="stat-card">
                    <h3>Battery Level</h3>
                    <p class="stat-value">87%</p>
                </div>
                <div class="stat-card">
                    <h3>Signal Quality</h3>
                    <p class="stat-value">Excellent</p>
                </div>
            </div>

            <div class="card">
                <h3>Technical Details</h3>
                <p><strong>Serial Number:</strong> SN-2025-${patient.patient_id}-X9</p>
                <p><strong>Firmware:</strong> v2.4.1</p>
                <p><strong>Last Sync:</strong> Just now</p>
            </div>
        `;
        }
    } catch (error) {
        modalBody.innerHTML = `<p class="error">Error loading details: ${error.message}</p>`;
    }
}

async function confirmDetection(id) {
    if (!confirm('Confirm?')) return;
    try {
        await apiCall(`/detections/${id}/confirm`, { method: 'PUT', body: JSON.stringify({ action: 'confirm' }) });
        if (window.loadDoctorDashboard) window.loadDoctorDashboard();
        loadDoctorReviews();
    } catch (e) {
        console.error(e);
        alert('Action failed: ' + e.message);
    }
}

async function rejectDetection(id) {
    if (!confirm('Reject?')) return;
    try {
        await apiCall(`/detections/${id}/confirm`, { method: 'PUT', body: JSON.stringify({ action: 'reject' }) });
        if (window.loadDoctorDashboard) window.loadDoctorDashboard();
        loadDoctorReviews();
    } catch (e) {
        console.error(e);
        alert('Action failed: ' + e.message);
    }
}

async function assignPatient() {
    const email = prompt("Patient Email:");
    if (!email) return;
    try {
        await apiCall('/doctors/assign', { method: 'POST', body: JSON.stringify({ email }) });
        if (window.loadDoctorDashboard) window.loadDoctorDashboard();
    } catch (e) {
        console.error(e);
        alert('Assignment failed: ' + e.message);
    }
}

// ==================== AUTH HANDLERS ====================

async function handleLogin(e) {
    e.preventDefault();
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    try {
        const response = await fetch(`${API_BASE_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        const data = await response.json();
        if (response.ok) {
            currentToken = data.access_token;
            currentUser = data;
            localStorage.setItem('token', currentToken);
            localStorage.setItem('user', JSON.stringify(currentUser));

            const authNav = document.getElementById('auth-nav-links');
            if (authNav) authNav.style.display = 'none';

            updateNavigationForRole(data.user_type);
            showRoleBasedDashboard(data.user_type);
        } else { alert(data.error); }
    } catch (err) { alert(err.message); }
}

async function handleRegister(e) {
    e.preventDefault();
    const user_type = document.getElementById('reg-type').value;
    const license = document.getElementById('reg-license').value;

    if ((user_type === 'doctor' || user_type === 'nurse')) {
        if (!license) {
            alert('License number is required for doctors and nurses.');
            return;
        }
        // Basic validation: 6-20 alphanumeric characters
        const licenseRegex = /^[a-zA-Z0-9]{6,20}$/;
        if (!licenseRegex.test(license)) {
            alert('Invalid license credentials');
            return;
        }
    }

    const data = {
        username: document.getElementById('reg-username').value,
        email: document.getElementById('reg-email').value,
        password: document.getElementById('reg-password').value,
        first_name: document.getElementById('reg-firstname').value,
        last_name: document.getElementById('reg-lastname').value,
        user_type: document.getElementById('reg-type').value,
        date_of_birth: document.getElementById('reg-dob').value || '2000-01-01',
        license_number: document.getElementById('reg-license').value || '',
        system_id: document.getElementById('reg-system-id').value || ''
    };
    console.log("Attempting registration with:", { ...data, password: '***' });
    try {
        const response = await fetch(`${API_BASE_URL}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        const result = await response.json();
        if (response.ok) {
            alert('Account created successfully! Please login.');
            showScreen('login-screen');
        } else {
            alert(result.error || 'Registration failed');
        }
    } catch (err) {
        console.error("Registration error:", err);
        alert('Registration failed: ' + err.message);
    }
}

function handleLogout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    currentToken = null;
    currentUser = null;
    if (monitoringInterval) clearInterval(monitoringInterval);
    currentToken = null;
    currentUser = null;
    if (monitoringInterval) clearInterval(monitoringInterval);
    const navLinks = document.getElementById('main-nav-links');
    const authNav = document.getElementById('auth-nav-links');

    if (navLinks) navLinks.style.display = 'none';
    if (authNav) authNav.style.display = 'flex';

    showScreen('landing-screen');
}

async function handleForgotPassword(e) {
    e.preventDefault();
    const email = document.getElementById('forgot-email').value;
    const messageEl = document.getElementById('forgot-password-message');
    console.log("Attempting forgot password for:", email);

    try {
        const response = await apiCall('/auth/forgot-password', {
            method: 'POST',
            body: JSON.stringify({ email })
        });
        console.log("Forgot password response:", response);

        messageEl.style.display = 'block';
        messageEl.style.color = response.error ? '#e74c3c' : '#27ae60';
        messageEl.textContent = response.message || response.error;

        if (!response.error) {
            setTimeout(() => {
                document.getElementById('forgot-password-modal').style.display = 'none';
                messageEl.style.display = 'none';
                document.getElementById('forgot-password-form').reset();
            }, 3000);
        }
    } catch (err) {
        messageEl.style.display = 'block';
        messageEl.style.color = '#e74c3c';
        messageEl.textContent = 'Connection error. Please ensure the backend is running.';
        alert('Error: Could not reach the server. Please check the backend.');
    }
}

// ==================== HELPERS ====================

async function apiCall(endpoint, options = {}) {
    const url = `${API_BASE_URL}${endpoint}`;
    const headers = { 'Content-Type': 'application/json', ...options.headers };
    if (currentToken) headers['Authorization'] = `Bearer ${currentToken}`;

    const response = await fetch(url, { ...options, headers });
    const data = await response.json();

    if (response.status === 401) {
        handleLogout();
        throw new Error('Session expired. Please login again.');
    }

    if (!response.ok) {
        throw new Error(data.error || 'Server error occurred');
    }

    return data;
}

function setupEventListeners() {
    const loginForm = document.getElementById('login-form');
    if (loginForm) loginForm.addEventListener('submit', handleLogin);

    const registerForm = document.getElementById('register-form');
    if (registerForm) registerForm.addEventListener('submit', handleRegister);

    const forgotForm = document.getElementById('forgot-password-form');
    if (forgotForm) forgotForm.addEventListener('submit', handleForgotPassword);

    const showRegister = document.getElementById('show-register');
    if (showRegister) showRegister.onclick = (e) => { e.preventDefault(); showScreen('register-screen'); };

    const showLogin = document.getElementById('show-login');
    if (showLogin) showLogin.onclick = (e) => { e.preventDefault(); showScreen('login-screen'); };

    // Landing Nav Buttons
    const navLoginBtn = document.getElementById('nav-login-btn');
    if (navLoginBtn) navLoginBtn.onclick = (e) => { e.preventDefault(); showScreen('login-screen'); };

    const navRegisterBtn = document.getElementById('nav-register-btn');
    if (navRegisterBtn) navRegisterBtn.onclick = (e) => { e.preventDefault(); showScreen('register-screen'); };

    const regTypeSelect = document.getElementById('reg-type');
    if (regTypeSelect) {
        regTypeSelect.addEventListener('change', (e) => {
            const type = e.target.value;
            const licenseGroup = document.getElementById('license-group');
            const dobGroup = document.getElementById('dob-group');
            const systemIdGroup = document.getElementById('system-id-group');

            if (licenseGroup) licenseGroup.style.display = (type === 'doctor' || type === 'nurse') ? 'block' : 'none';
            if (dobGroup) dobGroup.style.display = (type === 'patient') ? 'block' : 'none';
            if (systemIdGroup) systemIdGroup.style.display = (type === 'admin') ? 'block' : 'none';
        });
    }

    const dashboardLink = document.getElementById('dashboard-link');
    if (dashboardLink) {
        dashboardLink.addEventListener('click', () => {
            if (currentUser) showRoleBasedDashboard(currentUser.user_type);
            else showScreen('dashboard-screen');
        });
    }

    // Logo Click Listener
    const logoContainer = document.querySelector('.logo-container');
    if (logoContainer) {
        logoContainer.style.cursor = 'pointer';
        logoContainer.addEventListener('click', () => {
            if (!currentUser) {
                showScreen('landing-screen');
                const authNav = document.getElementById('auth-nav-links');
                if (authNav) authNav.style.display = 'flex';
                // Ensure main nav links are hidden if not logged in
                document.getElementById('main-nav-links').style.display = 'none';
            } else {
                showRoleBasedDashboard(currentUser.user_type);
            }
        });
    }

    const sessionsLink = document.getElementById('sessions-link');
    if (sessionsLink) sessionsLink.addEventListener('click', () => { showScreen('sessions-screen'); loadSessions(); });

    const detectionsLink = document.getElementById('detections-link');
    if (detectionsLink) detectionsLink.addEventListener('click', () => { showScreen('detections-screen'); loadDetections(); });

    const alertsLink = document.getElementById('alerts-link');
    if (alertsLink) alertsLink.addEventListener('click', () => { showScreen('alerts-screen'); loadAlerts(); });

    const profileLink = document.getElementById('profile-link');
    if (profileLink) profileLink.addEventListener('click', () => { showScreen('profile-screen'); loadProfile(); });

    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) logoutBtn.addEventListener('click', handleLogout);

    // Forgot Password Link
    const forgotLink = document.getElementById('forgot-password-link');
    if (forgotLink) {
        forgotLink.onclick = (e) => {
            e.preventDefault();
            const modal = document.getElementById('forgot-password-modal');
            if (modal) modal.style.display = 'block';
        };
    }

    const togglePassword = document.getElementById('toggle-password');
    const passwordInput = document.getElementById('password');
    if (togglePassword && passwordInput) {
        togglePassword.addEventListener('click', () => {
            const type = passwordInput.getAttribute('type') === 'password' ? 'text' : 'password';
            passwordInput.setAttribute('type', type);
            togglePassword.textContent = type === 'password' ? '👁️' : '🙈';
        });
    }

    const detectionFilter = document.getElementById('detection-filter');
    if (detectionFilter) {
        detectionFilter.addEventListener('change', filterDetections);
    }

    const reviewFilter = document.getElementById('review-filter');
    if (reviewFilter) {
        reviewFilter.addEventListener('change', filterDoctorReviews);
    }

    // Modal Close buttons
    document.querySelectorAll('.close-modal, .close-forgot-modal').forEach(btn => {
        btn.onclick = () => {
            const detailsModal = document.getElementById('details-modal');
            const forgotModal = document.getElementById('forgot-password-modal');
            if (detailsModal) detailsModal.style.display = "none";
            if (forgotModal) forgotModal.style.display = "none";
        };
    });

    // Assign Patient Button
    const assignBtn = document.getElementById('assign-patient-btn');
    if (assignBtn) assignBtn.onclick = () => assignPatient();

    // Patient Start/Stop Monitoring Buttons
    const monitorBtn = document.getElementById('patient-start-monitoring');
    if (monitorBtn) monitorBtn.onclick = () => startMonitoring();

    const stopMonitorBtn = document.getElementById('patient-stop-monitoring');
    if (stopMonitorBtn) stopMonitorBtn.onclick = () => stopMonitoring();

    // Nurse Register Device Button
    const regDeviceBtn = document.getElementById('register-device-btn');
    if (regDeviceBtn) regDeviceBtn.onclick = () => registerDevice();
}

function initializeECGChart() {
    const el = document.getElementById('ecg-chart');
    if (!el) {
        console.error("Canvas 'ecg-chart' not found in DOM.");
        return;
    }

    // Force clear any existing chart instance on this canvas
    if (ecgChart) {
        ecgChart.destroy();
    }

    const ctx = el.getContext('2d');
    ecgChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: Array.from({ length: 200 }, (_, i) => i),
            datasets: [{
                label: 'ECG Lead II (mV)',
                data: [],
                borderColor: '#e74c3c', // Red heart line
                borderWidth: 2,
                pointRadius: 0,
                fill: {
                    target: 'origin',
                    above: 'rgba(231, 76, 60, 0.05)',   // Base line red tint
                },
                tension: 0.4,
                cubicInterpolationMode: 'monotone'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: {
                duration: 0 // Disable animation for real-time performance
            },
            scales: {
                x: {
                    display: true,
                    title: { display: true, text: 'Time (ms)', font: { size: 10 } },
                    grid: { display: false }
                },
                y: {
                    min: -2,
                    max: 2,
                    beginAtZero: true,
                    title: { display: true, text: 'Amplitude (mV)', font: { size: 10 } },
                    grid: { color: 'rgba(0,0,0,0.05)' }
                }
            },
            plugins: {
                legend: { display: false },
                tooltip: { enabled: false }
            }
        }
    });
    console.log("ECG Chart initialized successfully.");
}

// Reports & Analytics (Reused)
async function loadPersonalizedReport() {
    try {
        const stats = await apiCall('/dashboard/stats');
        const role = currentUser ? currentUser.user_type : null;
        if (role === 'patient') displayPatientReport(stats);
        else if (role === 'doctor') displayDoctorReport(stats);
        else if (role === 'nurse') displayNurseReport(stats);
    } catch (e) { console.error(e); }
}

function displayPatientReport(stats) {
    const c = document.getElementById('patient-report-content') || document.getElementById('report-content');
    if (!c) return;
    c.innerHTML = `
        <div class="report-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 1rem; margin-top: 1rem;">
            <div class="report-item">
                <span class="report-label">Monthly Sessions</span>
                <span class="report-value">${stats.last_month_sessions || 0}</span>
            </div>
            <div class="report-item">
                <span class="report-label">Detected Anomalies</span>
                <span class="report-value" style="color: var(--danger-color)">${stats.last_month_detections || 0}</span>
            </div>
            <div class="report-item">
                <span class="report-label">Avg. Heart Rate</span>
                <span class="report-value">${stats.avg_heart_rate || 0} BPM</span>
            </div>
            <div class="report-item">
                <span class="report-label">System Status</span>
                <span class="report-value" style="color: var(--success-color)">Healthy</span>
            </div>
             <div class="report-item">
                <span class="report-label">Active Device</span>
                <span class="report-value" style="font-size: 0.9rem;">${stats.device_id || 'Assigned'}</span>
            </div>
            <div class="report-item">
                <span class="report-label">Daily Average</span>
                <span class="report-value">${Math.round((stats.last_month_sessions || 0) / 30 * 10) / 10}</span>
            </div>
        </div>
        <div class="security-note" style="margin-top: 1rem; padding: 0.5rem; background: #fff8e1; border-radius: 4px; font-size: 0.85rem;">
            <strong>Pro Tip:</strong> Ensure your wearable device is tight for better ECG accuracy.
        </div>
    `;
}

function displayDoctorReport(stats) {
    const c = document.getElementById('doctor-report-content') || document.getElementById('report-content');
    if (!c) return;
    c.innerHTML = `
        <div class="report-grid" style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 1rem; margin-top: 1rem;">
            <div class="report-item">
                <span class="report-label">Active Patients</span>
                <span class="report-value">${stats.total_patients || 0}</span>
            </div>
            <div class="report-item">
                <span class="report-label">Pending Reviews</span>
                <span class="report-value" style="color: var(--warning-color)">${stats.pending_reviews || 0}</span>
            </div>
            <div class="report-item">
                <span class="report-label">Critical Alerts</span>
                <span class="report-value" style="color: var(--danger-color)">${stats.critical_alerts || 0}</span>
            </div>
        </div>
        <p style="margin-top: 1rem; font-size: 0.9rem; color: #666;">
            Practice Summary: You have ${stats.last_month_sessions || 0} sessions recorded across your patient base this month.
        </p>
    `;
}

function displayNurseReport(stats) {
    const c = document.getElementById('nurse-report-content') || document.getElementById('report-content');
    if (!c) return;
    c.innerHTML = `
        <div class="report-grid" style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-top: 1rem;">
            <div class="report-item">
                <span class="report-label">Managed Patients</span>
                <span class="report-value">${stats.total_patients || 0}</span>
            </div>
            <div class="report-item">
                <span class="report-label">Active Alerts</span>
                <span class="report-value" style="color: var(--danger-color)">${stats.priority_alerts || 0}</span>
            </div>
            <div class="report-item">
                <span class="report-label">Devices Online</span>
                <span class="report-value">${stats.active_sessions || 0}</span>
            </div>
             <div class="report-item">
                <span class="report-label">Admin Goal</span>
                <span class="report-value">100% Monitoring</span>
            </div>
        </div>
    `;
}

async function loadProfile() {
    const c = document.getElementById('profile-info');
    if (c && currentUser) c.innerHTML = `<h3>${currentUser.username}</h3><p>Role: ${currentUser.user_type}</p>`;
}

function displayDoctorPendingReviews(reviews) {
    const c = document.getElementById('doctor-pending-reviews');
    if (c) {
        if (!reviews || reviews.length === 0) c.innerHTML = '<p>None</p>';
        else c.innerHTML = reviews.map(r => `<div class="review-item">${r.arrhythmia_type}</div>`).join('');
    }
}

// ECG Monitoring Variables
let ecgChart = null;
let ecgDataBuffer = Array(100).fill(0); // Show last 100 points
let lastReadingId = 0;

async function checkActiveSession() {
    try {
        const sessions = await apiCall('/sessions');
        // Find the most recent active session
        const active = sessions.find(s => s.status === 'active');

        if (active) {
            console.log("Found active session:", active.session_id);
            activeSession = active.session_id;

            // Update UI
            updateMonitoringUI(true);

            // Start polling (Viewer Mode) if not already running
            if (!monitoringInterval) {
                monitoringInterval = setInterval(pollECGData, 1000);
            }
        } else {
            console.log("No active session found.");
            updateMonitoringUI(false);
        }
    } catch (e) {
        console.error("Error checking active session:", e);
    }
}

function updateMonitoringUI(isActive) {
    const statusEl = document.getElementById('patient-stat-active');
    const startBtn = document.getElementById('patient-start-monitoring');
    const stopBtn = document.getElementById('patient-stop-monitoring');

    if (isActive) {
        if (statusEl) {
            statusEl.textContent = 'Active';
            statusEl.style.color = '#27ae60';
        }
        if (startBtn) startBtn.style.display = 'none';
        if (stopBtn) stopBtn.style.display = 'inline-block';

        // Init chart if needed
        initECGChart();
    } else {
        if (statusEl) {
            statusEl.textContent = 'None';
            statusEl.style.color = 'inherit';
        }
        if (startBtn) startBtn.style.display = 'inline-block';
        if (stopBtn) stopBtn.style.display = 'none';
    }
}

function initECGChart() {
    const ctx = document.getElementById('patient-ecg-chart');
    if (!ctx) return;

    if (ecgChart) return; // Already initialized

    ecgChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: Array(100).fill(''),
            datasets: [{
                label: 'ECG Signal (mV)',
                data: ecgDataBuffer,
                borderColor: '#2ecc71',
                borderWidth: 2,
                tension: 0.3,
                pointRadius: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            interaction: { intersect: false },
            scales: {
                x: { display: false },
                y: {
                    // Auto-scale specific to this dataset (roughly 0.3 to 0.8)
                    beginAtZero: false,
                    grid: { color: '#333' }
                }
            },
            plugins: {
                legend: { display: false }
            }
        }
    });
}

// Polling function (Read-Only)
async function pollECGData() {
    if (!activeSession) return;

    try {
        // Fetch only new readings
        const readings = await apiCall(`/sessions/${activeSession}/readings?limit=20`);

        if (readings && readings.length > 0) {
            // Sort by ID ascending
            readings.sort((a, b) => a.reading_id - b.reading_id);

            // Process new readings
            readings.forEach(r => {
                if (r.reading_id > lastReadingId) {
                    lastReadingId = r.reading_id;

                    // Update HR display if available
                    // Update HR display if available
                    if (r.heart_rate) {
                        const hrEl = document.getElementById('patient-stat-heart-rate');
                        if (hrEl) {
                            hrEl.textContent = `${r.heart_rate} BPM`;
                        }
                    }

                    // Update AI Diagnosis Status
                    if (r.arrhythmia_type) {
                        const statusEl = document.getElementById('ai-status-text');
                        const boxEl = document.getElementById('patient-ai-diagnosis');
                        if (statusEl && boxEl) {
                            statusEl.textContent = `${r.arrhythmia_type} (${Math.round(r.confidence_score)}%)`;

                            // Color coding
                            if (r.severity === 'critical' || r.severity === 'high') {
                                boxEl.style.backgroundColor = '#ffebee'; // Light red
                                boxEl.style.color = '#c62828';
                                boxEl.style.border = '1px solid #c62828';
                            } else if (r.severity === 'medium') {
                                boxEl.style.backgroundColor = '#ffecb3'; // Amber 100
                                boxEl.style.color = '#bf360c'; // Deep Orange 900 (High Contrast)
                                boxEl.style.border = '1px solid #bf360c';
                            } else {
                                boxEl.style.backgroundColor = '#e8f5e9'; // Green
                                boxEl.style.color = '#2e7d32';
                                boxEl.style.border = '1px solid #2e7d32';
                            }
                        }
                    }

                    // Handles both array (from simulation) and single value logic
                    if (Array.isArray(r.ecg_signal_data)) {
                        updateChartData(r.ecg_signal_data);
                    } else if (typeof r.ecg_signal_data === 'number') {
                        updateChartData([r.ecg_signal_data]);
                    }
                }
            });
        }
    } catch (e) {
        console.error("Polling error:", e);
    }
}

function updateChartData(newPoints) {
    if (!ecgChart) return;

    // Shift old data and add new
    for (const point of newPoints) {
        ecgDataBuffer.shift();
        ecgDataBuffer.push(point);
    }

    ecgChart.data.datasets[0].data = ecgDataBuffer;
    ecgChart.update('none'); // Update without animation for performance
}

// Called when user clicks "Stop Monitoring"
function stopMonitoring() {
    if (monitoringInterval) {
        clearInterval(monitoringInterval);
        monitoringInterval = null;
    }
    activeSession = null;
    updateMonitoringUI(false);
    console.log("Monitoring stopped.");
}

// Called when user clicks "Start Monitoring" (Manual start)
async function startMonitoring() {
    try {
        console.log("Requesting new monitoring session...");
        const session = await apiCall('/sessions', {
            method: 'POST',
            body: JSON.stringify({})
        });

        if (!session || !session.session_id) {
            throw new Error("Invalid session response from server");
        }

        activeSession = session.session_id;

        updateMonitoringUI(true);
        alert("Session started! (Waiting for data...)");

        // Start polling
        monitoringInterval = setInterval(pollECGData, 1000);

    } catch (e) {
        console.error("Failed to start session:", e);
        alert("Action Required: " + e.message);
    }
}

async function loadAdminDashboard() {
    try {
        const stats = await apiCall('/dashboard/stats');
        const usersEl = document.getElementById('admin-stat-users');
        const patientsEl = document.getElementById('admin-stat-patients');
        const devicesEl = document.getElementById('admin-stat-devices');
        const alertsEl = document.getElementById('admin-stat-alerts');
        const healthEl = document.getElementById('admin-stat-health');

        if (usersEl) usersEl.textContent = stats.total_users || 0;
        if (patientsEl) patientsEl.textContent = stats.total_patients || 0;
        if (devicesEl) devicesEl.textContent = stats.total_devices || 0;
        if (alertsEl) alertsEl.textContent = stats.total_alerts || 0;
        if (healthEl) healthEl.textContent = stats.system_status || 'Optimal';

        loadAdminUsers();
    } catch (error) { console.error(error); }
}

async function loadAdminUsers() {
    const list = document.getElementById('admin-users-list');
    if (!list) return;
    try {
        const users = await apiCall('/admin/users');
        list.innerHTML = users.map(u => `
            <tr>
                <td>${u.user_id}</td>
                <td>${u.username}</td>
                <td>${u.user_type}</td>
                <td>
                    <button class="btn-${u.is_active ? 'danger' : 'success'} btn-sm" onclick="deactivateUser(${u.user_id})">
                        ${u.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                </td>
            </tr>
        `).join('');
    } catch (e) {
        list.innerHTML = `<tr><td colspan="4">Error loading users</td></tr>`;
    }
}

async function deactivateUser(id) {
    if (!confirm('Are you sure you want to change this user status?')) return;
    try {
        await apiCall(`/admin/users/${id}/deactivate`, { method: 'POST' });
        loadAdminDashboard();
    } catch (e) { alert(e.message); }
}


async function registerDevice() {
    const serial = prompt("Enter Device Serial Number:");
    if (!serial) return;
    const model = prompt("Enter Device Model:", "ECG Monitor v2");

    try {
        await apiCall('/devices', {
            method: 'POST',
            body: JSON.stringify({ device_serial_number: serial, model: model })
        });
        alert('Device registered successfully!');
        loadNurseDevices();
    } catch (e) {
        alert('Failed to register device: ' + e.message);
    }
}


// Export Globals
window.viewPatientDetails = viewPatientDetails;
window.confirmDetection = confirmDetection;
window.rejectDetection = rejectDetection;
window.assignPatient = assignPatient;
window.loadNurseDevices = loadNurseDevices;
window.registerDevice = registerDevice;
window.loadAdminDashboard = loadAdminDashboard;
window.deactivateUser = deactivateUser;
window.apiCall = apiCall;
window.handleLogout = handleLogout;
window.showScreen = showScreen;
window.stopMonitoring = stopMonitoring;
