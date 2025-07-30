// Championship Manager style draft functionality
class DraftManager {
    constructor(roomId) {
        this.roomId = roomId;
        this.lastPickCount = 0;
        this.updateInterval = null;
        this.isMyTurn = false;
        
        this.init();
    }
    
    init() {
        this.bindEvents();
        this.startPolling();
        this.updateRoomStatus();
    }
    
    bindEvents() {
        // Player selection
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('player-pick-btn')) {
                const playerId = e.target.dataset.playerId;
                this.makePickAttempt(playerId);
            }
        });
        
        // Start draft button
        const startBtn = document.getElementById('start-draft-btn');
        if (startBtn) {
            startBtn.addEventListener('click', () => this.startDraft());
        }
        
        // Refresh buttons
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('refresh-btn')) {
                this.updateRoomStatus();
            }
        });
    }
    
    async makePickAttempt(playerId) {
        if (!this.isMyTurn) {
            this.showMessage('It\'s not your turn to pick!', 'warning');
            return;
        }
        
        try {
            const response = await fetch('/make_pick', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    room_id: this.roomId,
                    player_id: parseInt(playerId)
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showMessage('Pick successful!', 'success');
                this.updateRoomStatus();
            } else {
                this.showMessage(result.error || 'Pick failed', 'error');
            }
        } catch (error) {
            console.error('Error making pick:', error);
            this.showMessage('Network error. Please try again.', 'error');
        }
    }
    
    async startDraft() {
        try {
            const response = await fetch(`/start_draft/${this.roomId}`, {
                method: 'POST'
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showMessage('Draft started!', 'success');
                this.updateRoomStatus();
            } else {
                this.showMessage('Failed to start draft', 'error');
            }
        } catch (error) {
            console.error('Error starting draft:', error);
            this.showMessage('Error starting draft', 'error');
        }
    }
    
    async updateRoomStatus() {
        try {
            const response = await fetch(`/api/room_status/${this.roomId}`);
            const status = await response.json();
            
            if (status.error) {
                console.error('Status error:', status.error);
                return;
            }
            
            this.updateUI(status);
            
        } catch (error) {
            console.error('Error updating room status:', error);
        }
    }
    
    updateUI(status) {
        // Update current turn indicator
        this.updateCurrentTurn(status);
        
        // Update picks list
        this.updateRecentPicks(status.recent_picks);
        
        // Update draft status
        this.updateDraftStatus(status);
        
        // Update participant states
        this.updateParticipants(status);
    }
    
    updateCurrentTurn(status) {
        // Highlight current participant
        const participants = document.querySelectorAll('.participant-row');
        participants.forEach(row => {
            row.classList.remove('current-turn');
            const nameElement = row.querySelector('.participant-name');
            if (nameElement && nameElement.textContent.trim() === status.current_participant) {
                row.classList.add('current-turn');
            }
        });
        
        // Update turn indicator
        const turnIndicator = document.getElementById('current-turn');
        if (turnIndicator) {
            turnIndicator.textContent = status.current_participant ? 
                `${status.current_participant}'s turn` : 'Waiting...';
        }
        
        // Update my turn status
        const currentUser = document.body.dataset.currentUser;
        this.isMyTurn = (status.current_participant === currentUser);
        
        // Update pick buttons
        const pickButtons = document.querySelectorAll('.player-pick-btn');
        pickButtons.forEach(btn => {
            btn.disabled = !this.isMyTurn || status.status !== 'active';
            btn.textContent = this.isMyTurn ? 'Pick' : 'View';
        });
    }
    
    updateRecentPicks(recentPicks) {
        const picksContainer = document.getElementById('recent-picks');
        if (!picksContainer) return;
        
        // Check if we have new picks
        if (recentPicks.length > this.lastPickCount) {
            // Clear and rebuild picks list
            picksContainer.innerHTML = '';
            
            recentPicks.forEach((pick, index) => {
                const pickElement = this.createPickElement(pick);
                
                // Add animation for new picks
                if (index < (recentPicks.length - this.lastPickCount)) {
                    pickElement.classList.add('recent-pick');
                }
                
                picksContainer.appendChild(pickElement);
            });
            
            this.lastPickCount = recentPicks.length;
        }
    }
    
    createPickElement(pick) {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td class="pick-number">${pick.pick_number}</td>
            <td class="participant-name">${pick.participant_name}</td>
            <td class="player-name">${pick.player_name}</td>
            <td class="player-position pos-${pick.player_position.toLowerCase()}">${pick.player_position}</td>
            <td class="player-team">${pick.player_team}</td>
        `;
        return row;
    }
    
    updateDraftStatus(status) {
        const statusElement = document.getElementById('draft-status');
        if (statusElement) {
            statusElement.textContent = this.formatStatus(status.status);
            statusElement.className = `status-${status.status}`;
        }
        
        const roundElement = document.getElementById('current-round');
        if (roundElement) {
            roundElement.textContent = `Round ${status.current_round}`;
        }
        
        const pickElement = document.getElementById('current-pick');
        if (pickElement) {
            pickElement.textContent = `Pick ${status.current_pick}`;
        }
    }
    
    updateParticipants(status) {
        const participants = document.querySelectorAll('.participant-row');
        participants.forEach(row => {
            const indicator = row.querySelector('.status-indicator');
            const nameElement = row.querySelector('.participant-name');
            
            if (indicator && nameElement) {
                const participantName = nameElement.textContent.trim();
                
                // Remove all status classes
                indicator.classList.remove('status-online', 'status-offline', 'status-picking');
                
                if (participantName === status.current_participant) {
                    indicator.classList.add('status-picking');
                } else {
                    indicator.classList.add('status-online');
                }
            }
        });
    }
    
    formatStatus(status) {
        switch (status) {
            case 'waiting': return 'Waiting to Start';
            case 'active': return 'Draft in Progress';
            case 'completed': return 'Draft Completed';
            default: return status;
        }
    }
    
    showMessage(message, type = 'info') {
        // Remove existing alerts
        const existingAlerts = document.querySelectorAll('.alert');
        existingAlerts.forEach(alert => alert.remove());
        
        // Create new alert
        const alert = document.createElement('div');
        alert.className = `alert alert-${type}`;
        alert.textContent = message;
        
        // Insert at top of content
        const content = document.querySelector('.section-content');
        if (content) {
            content.insertBefore(alert, content.firstChild);
            
            // Auto-remove after 5 seconds
            setTimeout(() => {
                if (alert.parentNode) {
                    alert.remove();
                }
            }, 5000);
        }
    }
    
    startPolling() {
        // Poll for updates every 3 seconds
        this.updateInterval = setInterval(() => {
            this.updateRoomStatus();
        }, 3000);
    }
    
    stopPolling() {
        if (this.updateInterval) {
            clearInterval(this.updateInterval);
            this.updateInterval = null;
        }
    }
    
    destroy() {
        this.stopPolling();
    }
}

// Player search functionality
class PlayerSearchManager {
    constructor() {
        this.searchForm = document.getElementById('player-search-form');
        this.resultsTable = document.getElementById('search-results');
        
        this.init();
    }
    
    init() {
        if (this.searchForm) {
            this.bindSearchEvents();
        }
    }
    
    bindSearchEvents() {
        // Auto-search on form changes
        const inputs = this.searchForm.querySelectorAll('input, select');
        inputs.forEach(input => {
            input.addEventListener('change', () => {
                this.performSearch();
            });
        });
        
        // Search button
        const searchBtn = this.searchForm.querySelector('.search-btn');
        if (searchBtn) {
            searchBtn.addEventListener('click', (e) => {
                e.preventDefault();
                this.performSearch();
            });
        }
    }
    
    performSearch() {
        const formData = new FormData(this.searchForm);
        const params = new URLSearchParams(formData);
        
        // Redirect with search parameters
        window.location.href = `/player_search?${params.toString()}`;
    }
}

// Formation visualization
class FormationManager {
    constructor(pitchElement) {
        this.pitch = pitchElement;
        this.formation = '4-4-2';
        this.players = [];
        
        this.init();
    }
    
    init() {
        if (this.pitch) {
            this.setupFormation();
        }
    }
    
    setupFormation() {
        this.pitch.innerHTML = '';
        
        const formations = {
            '4-4-2': [
                { pos: 'GK', x: 50, y: 90 },
                { pos: 'DEF', x: 20, y: 70 },
                { pos: 'DEF', x: 40, y: 70 },
                { pos: 'DEF', x: 60, y: 70 },
                { pos: 'DEF', x: 80, y: 70 },
                { pos: 'MID', x: 20, y: 40 },
                { pos: 'MID', x: 40, y: 40 },
                { pos: 'MID', x: 60, y: 40 },
                { pos: 'MID', x: 80, y: 40 },
                { pos: 'FWD', x: 35, y: 15 },
                { pos: 'FWD', x: 65, y: 15 }
            ]
        };
        
        const positions = formations[this.formation] || formations['4-4-2'];
        
        positions.forEach((pos, index) => {
            const playerElement = document.createElement('div');
            playerElement.className = 'player-position';
            playerElement.style.left = `${pos.x}%`;
            playerElement.style.top = `${pos.y}%`;
            playerElement.textContent = (index + 1).toString();
            playerElement.title = pos.pos;
            
            this.pitch.appendChild(playerElement);
        });
    }
    
    setFormation(formation) {
        this.formation = formation;
        this.setupFormation();
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize draft manager if we're in a draft room
    const roomId = document.body.dataset.roomId;
    if (roomId) {
        window.draftManager = new DraftManager(parseInt(roomId));
    }
    
    // Initialize player search
    window.playerSearch = new PlayerSearchManager();
    
    // Initialize formation visualization
    const pitchElement = document.querySelector('.formation-pitch');
    if (pitchElement) {
        window.formationManager = new FormationManager(pitchElement);
    }
    
    // Add Championship Manager style interactions
    setupCMInteractions();
});

function setupCMInteractions() {
    // Table row selection
    document.addEventListener('click', function(e) {
        if (e.target.closest('.cm-table tr')) {
            const row = e.target.closest('tr');
            const table = row.closest('.cm-table');
            
            // Remove previous selection
            table.querySelectorAll('tr.selected').forEach(r => r.classList.remove('selected'));
            
            // Add selection to clicked row
            row.classList.add('selected');
        }
    });
    
    // Button click effects
    document.addEventListener('mousedown', function(e) {
        if (e.target.classList.contains('cm-button')) {
            e.target.style.transform = 'scale(0.98)';
        }
    });
    
    document.addEventListener('mouseup', function(e) {
        if (e.target.classList.contains('cm-button')) {
            e.target.style.transform = '';
        }
    });
}

// Utility functions
function formatCurrency(value) {
    return `£${value.toFixed(1)}M`;
}

function formatTime(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleTimeString();
}

function showTooltip(element, text) {
    element.title = text;
}
