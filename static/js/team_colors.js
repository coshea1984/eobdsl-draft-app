// Premier League Team Colors System
const TEAM_COLORS = {
    'Arsenal': {
        primary: '#DC143C',    // Arsenal Red
        secondary: '#FFFFFF',  // White
        accent: '#FFD700',     // Gold
        gradient: 'linear-gradient(135deg, #DC143C 0%, #8B0000 100%)'
    },
    'Aston Villa': {
        primary: '#670E36',    // Claret
        secondary: '#95BFE5',  // Sky Blue
        accent: '#FFD700',
        gradient: 'linear-gradient(135deg, #670E36 0%, #95BFE5 100%)'
    },
    'Bournemouth': {
        primary: '#DA020E',    // Red
        secondary: '#000000',  // Black
        accent: '#FFFFFF',
        gradient: 'linear-gradient(135deg, #DA020E 0%, #8B0000 100%)'
    },
    'Brentford': {
        primary: '#FF0000',    // Red
        secondary: '#FFFFFF',  // White
        accent: '#000000',
        gradient: 'linear-gradient(135deg, #FF0000 0%, #CC0000 100%)'
    },
    'Brighton': {
        primary: '#0057B8',    // Blue
        secondary: '#FFFFFF',  // White
        accent: '#FFD700',
        gradient: 'linear-gradient(135deg, #0057B8 0%, #003875 100%)'
    },
    'Chelsea': {
        primary: '#034694',    // Chelsea Blue
        secondary: '#FFFFFF',  // White
        accent: '#FFD700',
        gradient: 'linear-gradient(135deg, #034694 0%, #001F3F 100%)'
    },
    'Crystal Palace': {
        primary: '#1B458F',    // Blue
        secondary: '#C4122E',  // Red
        accent: '#FFD700',
        gradient: 'linear-gradient(135deg, #1B458F 0%, #C4122E 100%)'
    },
    'Everton': {
        primary: '#003399',    // Royal Blue
        secondary: '#FFFFFF',  // White
        accent: '#FFD700',
        gradient: 'linear-gradient(135deg, #003399 0%, #001155 100%)'
    },
    'Fulham': {
        primary: '#000000',    // Black
        secondary: '#FFFFFF',  // White
        accent: '#CC0000',
        gradient: 'linear-gradient(135deg, #000000 0%, #333333 100%)'
    },
    'Ipswich': {
        primary: '#0066CC',    // Blue
        secondary: '#FFFFFF',  // White
        accent: '#FFD700',
        gradient: 'linear-gradient(135deg, #0066CC 0%, #003399 100%)'
    },
    'Leicester': {
        primary: '#003090',    // Royal Blue
        secondary: '#FFD700',  // Gold
        accent: '#FFFFFF',
        gradient: 'linear-gradient(135deg, #003090 0%, #FFD700 100%)'
    },
    'Liverpool': {
        primary: '#C8102E',    // Liverpool Red
        secondary: '#FFFFFF',  // White
        accent: '#FFD700',
        gradient: 'linear-gradient(135deg, #C8102E 0%, #8B0000 100%)'
    },
    'Man City': {
        primary: '#6CABDD',    // Sky Blue
        secondary: '#FFFFFF',  // White
        accent: '#001C58',     // Navy
        gradient: 'linear-gradient(135deg, #6CABDD 0%, #4A90B8 100%)'
    },
    'Man Utd': {
        primary: '#DA020E',    // Manchester United Red
        secondary: '#FFD700',  // Gold
        accent: '#FFFFFF',
        gradient: 'linear-gradient(135deg, #DA020E 0%, #8B0000 100%)'
    },
    'Newcastle': {
        primary: '#000000',    // Black
        secondary: '#FFFFFF',  // White
        accent: '#FFFF00',     // Yellow
        gradient: 'linear-gradient(135deg, #000000 0%, #FFFFFF 50%, #000000 100%)'
    },
    'Nottingham Forest': {
        primary: '#DD0000',    // Red
        secondary: '#FFFFFF',  // White
        accent: '#000000',
        gradient: 'linear-gradient(135deg, #DD0000 0%, #AA0000 100%)'
    },
    'Southampton': {
        primary: '#D71920',    // Red
        secondary: '#FFFFFF',  // White
        accent: '#FFD700',
        gradient: 'linear-gradient(135deg, #D71920 0%, #8B0000 100%)'
    },
    'Spurs': {
        primary: '#132257',    // Navy Blue
        secondary: '#FFFFFF',  // White
        accent: '#FFD700',
        gradient: 'linear-gradient(135deg, #132257 0%, #000033 100%)'
    },
    'West Ham': {
        primary: '#7A263A',    // Claret
        secondary: '#1BB1E7',  // Sky Blue
        accent: '#FFD700',
        gradient: 'linear-gradient(135deg, #7A263A 0%, #1BB1E7 100%)'
    },
    'Wolves': {
        primary: '#FDB913',    // Gold
        secondary: '#231F20',  // Black
        accent: '#FFFFFF',
        gradient: 'linear-gradient(135deg, #FDB913 0%, #231F20 100%)'
    }
};

// Function to get team colors
function getTeamColors(teamName) {
    return TEAM_COLORS[teamName] || {
        primary: '#ff8c00',
        secondary: '#ffffff',
        accent: '#ffd700',
        gradient: 'linear-gradient(135deg, #ff8c00 0%, #cc6600 100%)'
    };
}

// Function to apply team colors to player profile modal
function applyTeamColors(teamName) {
    const colors = getTeamColors(teamName);
    const modal = document.getElementById('player-profile-modal');
    
    if (modal) {
        // Update modal header
        const header = modal.querySelector('.modal-header, .player-profile-header, h2');
        if (header) {
            header.style.background = colors.gradient;
            header.style.color = colors.secondary;
            header.style.borderBottom = `3px solid ${colors.accent}`;
            header.style.textShadow = `2px 2px 4px rgba(0,0,0,0.8)`;
        }
        
        // Update modal border
        modal.style.border = `3px solid ${colors.primary}`;
        modal.style.boxShadow = `0 0 30px ${colors.primary}66, 0 0 60px ${colors.primary}33`;
        
        // Update tab styling if present
        const tabs = modal.querySelectorAll('.profile-tab');
        tabs.forEach(tab => {
            if (tab.classList.contains('active')) {
                tab.style.background = colors.primary;
                tab.style.borderColor = colors.accent;
                tab.style.color = colors.secondary;
            } else {
                tab.style.background = `${colors.primary}33`;
                tab.style.borderColor = `${colors.primary}66`;
                tab.style.color = colors.primary;
            }
        });
        
        // Update important stats with team accent color
        const statValues = modal.querySelectorAll('.stat-value, .price-value');
        statValues.forEach(stat => {
            if (parseFloat(stat.textContent) > 10) {
                stat.style.color = colors.accent;
                stat.style.textShadow = `0 0 8px ${colors.accent}66`;
            }
        });
        
        // Update team badge/name display
        const teamElements = modal.querySelectorAll('.team-name, .team-badge');
        teamElements.forEach(element => {
            element.style.color = colors.primary;
            element.style.fontWeight = 'bold';
            element.style.textShadow = `0 0 5px ${colors.primary}66`;
        });
    }
}

// Enhanced showPlayerProfile function with team colors
function enhancedShowPlayerProfile(playerId) {
    // Call original showPlayerProfile if it exists
    if (window.originalShowPlayerProfile) {
        window.originalShowPlayerProfile(playerId);
    }
    
    // Fetch player data to get team information
    fetch(`/api/player/${playerId}`)
        .then(response => response.json())
        .then(data => {
            if (data && data.team && data.team.name) {
                // Apply team colors after modal is shown
                setTimeout(() => {
                    applyTeamColors(data.team.name);
                }, 200);
            }
        })
        .catch(error => {
            console.log('Error fetching team data for colors:', error);
        });
}

// Override the original showPlayerProfile function
document.addEventListener('DOMContentLoaded', function() {
    // Store original function if it exists
    if (typeof showPlayerProfile !== 'undefined') {
        window.originalShowPlayerProfile = showPlayerProfile;
        window.showPlayerProfile = enhancedShowPlayerProfile;
    }
    
    // Also apply to any existing modals
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            mutation.addedNodes.forEach(function(node) {
                if (node.nodeType === 1 && (node.id === 'player-profile-modal' || node.classList?.contains('modal'))) {
                    // Extract team name from modal content
                    setTimeout(() => {
                        const teamElement = node.querySelector('[data-team], .team-name');
                        if (teamElement) {
                            const teamName = teamElement.textContent || teamElement.dataset.team;
                            applyTeamColors(teamName);
                        }
                    }, 100);
                }
            });
        });
    });
    
    observer.observe(document.body, { childList: true, subtree: true });
});

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { TEAM_COLORS, getTeamColors, applyTeamColors };
}