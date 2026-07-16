// script.js
document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const dateInput = document.getElementById('date-input');
    const groupSelect = document.getElementById('group-select');
    const checklistContainer = document.getElementById('checklist-container');
    const statsSummary = document.getElementById('stats-summary');
    const btnSave = document.getElementById('btn-save');
    const btnHistory = document.getElementById('btn-history');
    
    // Modal Elements
    const historyModal = document.getElementById('history-modal');
    const btnCloseModal = document.getElementById('btn-close-modal');
    const historyTbody = document.getElementById('history-tbody');
    const filterDate = document.getElementById('filter-date');
    const filterGroup = document.getElementById('filter-group');
    
    // Toast Element
    const toast = document.getElementById('toast');
    const toastMessage = document.getElementById('toast-message');

    // State
    let studentData = {};
    let currentStudents = [];
    let attendanceState = {}; // { regNo: true/false }
    let historyRecords = [];

    // Initialize
    init();

    async function init() {
        // Set today's date
        const today = new Date().toISOString().split('T')[0];
        dateInput.value = today;

        // Fetch groups
        try {
            const response = await fetch('/api/groups');
            if (response.ok) {
                const data = await response.json();
                studentData = data;
                populateGroupSelect(data);
            } else {
                showToast('Failed to load student groups.');
            }
        } catch (error) {
            console.error('Error fetching groups:', error);
            showToast('Error connecting to server.');
        }
    }

    function populateGroupSelect(data) {
        Object.keys(data).forEach(group => {
            const option = document.createElement('option');
            option.value = group;
            option.textContent = group;
            groupSelect.appendChild(option);
        });
    }

    function renderChecklist() {
        checklistContainer.innerHTML = '';
        attendanceState = {};

        if (currentStudents.length === 0) {
            checklistContainer.innerHTML = `
                <div class="empty-state">
                    <p>No students found for this group.</p>
                </div>
            `;
            statsSummary.textContent = '0 Students';
            return;
        }

        statsSummary.textContent = `${currentStudents.length} Students`;

        currentStudents.forEach(student => {
            const [regNo, name] = student;
            attendanceState[regNo] = true; // Default to present

            const row = document.createElement('div');
            row.className = 'student-row';
            
            row.innerHTML = `
                <div class="student-info">
                    <span class="student-reg">${regNo}</span>
                    <span class="student-name">${name}</span>
                </div>
                <button class="toggle-badge present" data-reg="${regNo}">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                    Present
                </button>
            `;

            const toggleBtn = row.querySelector('.toggle-badge');
            toggleBtn.addEventListener('click', () => {
                const isPresent = attendanceState[regNo];
                attendanceState[regNo] = !isPresent;
                
                if (attendanceState[regNo]) {
                    toggleBtn.className = 'toggle-badge present';
                    toggleBtn.innerHTML = `
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <polyline points="20 6 9 17 4 12"></polyline>
                        </svg>
                        Present
                    `;
                } else {
                    toggleBtn.className = 'toggle-badge absent';
                    toggleBtn.innerHTML = `
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <line x1="18" y1="6" x2="6" y2="18"></line>
                            <line x1="6" y1="6" x2="18" y2="18"></line>
                        </svg>
                        Absent
                    `;
                }
            });

            checklistContainer.appendChild(row);
        });
    }

    async function saveAttendance() {
        const date = dateInput.value;
        const group = groupSelect.value;

        if (!date) return showToast('Please select a date.');
        if (!group) return showToast('Please select a group.');
        if (currentStudents.length === 0) return showToast('No students to save.');

        btnSave.disabled = true;
        btnSave.innerHTML = 'Saving...';

        const records = currentStudents.map(student => {
            const [regNo, name] = student;
            return {
                Date: date,
                Group: group,
                "Reg No": regNo,
                "Student Name": name,
                Status: attendanceState[regNo] ? "Present" : "Absent"
            };
        });

        try {
            const response = await fetch('/api/attendance', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ records })
            });

            if (response.ok) {
                showToast(`Successfully saved ${records.length} records!`);
            } else {
                showToast('Failed to save attendance.');
            }
        } catch (error) {
            console.error('Error saving:', error);
            showToast('Error connecting to server.');
        } finally {
            btnSave.disabled = false;
            btnSave.innerHTML = `
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"></path>
                    <polyline points="17 21 17 13 7 13 7 21"></polyline>
                    <polyline points="7 3 7 8 15 8"></polyline>
                </svg>
                Save Attendance
            `;
        }
    }

    async function loadHistory() {
        try {
            const response = await fetch('/api/history');
            if (response.ok) {
                historyRecords = await response.json();
                populateFilters();
                renderHistoryTable();
            } else {
                showToast('Failed to load history.');
            }
        } catch (error) {
            console.error('Error loading history:', error);
            showToast('Error connecting to server.');
        }
    }

    function populateFilters() {
        const dates = [...new Set(historyRecords.map(r => r.Date))].sort().reverse();
        const groups = [...new Set(historyRecords.map(r => r.Group))].sort();
        
        filterDate.innerHTML = '<option value="all">All Dates</option>';
        dates.forEach(d => {
            const option = document.createElement('option');
            option.value = d;
            option.textContent = d;
            filterDate.appendChild(option);
        });

        filterGroup.innerHTML = '<option value="all">All Groups</option>';
        groups.forEach(g => {
            const option = document.createElement('option');
            option.value = g;
            option.textContent = g;
            filterGroup.appendChild(option);
        });
    }

    function renderHistoryTable() {
        const selectedDate = filterDate.value;
        const selectedGroup = filterGroup.value;

        const filtered = historyRecords.filter(r => {
            return (selectedDate === 'all' || r.Date === selectedDate) &&
                   (selectedGroup === 'all' || r.Group === selectedGroup);
        });

        historyTbody.innerHTML = '';
        
        if (filtered.length === 0) {
            historyTbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding: 2rem;">No records found.</td></tr>';
            return;
        }

        filtered.forEach(r => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${r.Date}</td>
                <td>${r.Group}</td>
                <td>${r["Reg No"]}</td>
                <td>${r["Student Name"]}</td>
                <td><span class="status-pill ${r.Status.toLowerCase()}">${r.Status}</span></td>
            `;
            historyTbody.appendChild(tr);
        });
    }

    function showToast(message) {
        toastMessage.textContent = message;
        toast.classList.remove('hidden');
        setTimeout(() => {
            toast.classList.add('hidden');
        }, 3000);
    }

    // Event Listeners
    groupSelect.addEventListener('change', (e) => {
        const group = e.target.value;
        currentStudents = studentData[group] || [];
        renderChecklist();
    });

    btnSave.addEventListener('click', saveAttendance);

    btnHistory.addEventListener('click', () => {
        historyModal.classList.remove('hidden');
        loadHistory();
    });

    btnCloseModal.addEventListener('click', () => {
        historyModal.classList.add('hidden');
    });

    filterDate.addEventListener('change', renderHistoryTable);
    filterGroup.addEventListener('change', renderHistoryTable);
});
