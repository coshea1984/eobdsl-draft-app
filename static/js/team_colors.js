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
    console.log('Applying team colors for:', teamName);
    const colors = getTeamColors(teamName);
    console.log('Team colors:', colors);
    const modal = document.getElementById('player-profile-modal');
    
    if (modal) {
        // Update modal header with team colors
        const headerTitle = modal.querySelector('#profile-player-name');
        const headerTeam = modal.querySelector('#profile-player-team');
        
        if (headerTitle) {
            headerTitle.style.background = colors.gradient;
            headerTitle.style.color = colors.secondary;
            headerTitle.style.textShadow = `2px 2px 4px rgba(0,0,0,0.8)`;
            headerTitle.style.padding = '10px';
            headerTitle.style.borderRadius = '4px';
            headerTitle.style.border = `2px solid ${colors.accent}`;
        }
        
        if (headerTeam) {
            headerTeam.style.color = colors.primary;
            headerTeam.style.fontWeight = 'bold';
            headerTeam.style.textShadow = `0 0 8px ${colors.primary}88`;
        }
        
        // Update modal border and glow
        modal.style.border = `3px solid ${colors.primary}`;
        modal.style.boxShadow = `0 0 30px ${colors.primary}66, 0 0 60px ${colors.primary}33`;
        
        // Update tab styling
        const tabButtons = modal.querySelectorAll('.profile-tab-btn');
        tabButtons.forEach(tab => {
            if (tab.classList.contains('active')) {
                tab.style.background = colors.gradient;
                tab.style.borderColor = colors.accent;
                tab.style.color = colors.secondary;
                tab.style.textShadow = `1px 1px 2px rgba(0,0,0,0.8)`;
            } else {
                tab.style.background = `linear-gradient(135deg, ${colors.primary}33, ${colors.primary}66)`;
                tab.style.borderColor = colors.primary;
                tab.style.color = colors.primary;
            }
        });
        
        // Update important stats with team accent color
        const statValues = modal.querySelectorAll('.stat-value, .highlight-stat');
        statValues.forEach(stat => {
            const value = parseFloat(stat.textContent);
            if (value > 5 || stat.textContent.includes('£')) {
                stat.style.color = colors.accent;
                stat.style.textShadow = `0 0 8px ${colors.accent}66`;
                stat.style.fontWeight = 'bold';
            }
        });
        
        // Update section headers
        const sectionHeaders = modal.querySelectorAll('h4, .section-header');
        sectionHeaders.forEach(header => {
            header.style.color = colors.primary;
            header.style.borderBottom = `2px solid ${colors.primary}66`;
            header.style.textShadow = `0 0 5px ${colors.primary}44`;
        });
        
        console.log('Team colors applied successfully');
    } else {
        console.log('Modal not found');
    }
}

// Make the function globally available
window.applyTeamColors = applyTeamColors;

// Enhanced showPlayerProfile function with team colors
function enhancedShowPlayerProfile(playerId) {
    console.log('Enhanced showPlayerProfile called for:', playerId);
    
    // Call original showPlayerProfile if it exists
    if (window.originalShowPlayerProfile) {
        window.originalShowPlayerProfile(playerId);
    }
    
    // Fetch player data to get team information
    fetch(`/api/player/${playerId}`)
        .then(response => response.json())
        .then(data => {
            console.log('Team color system - player data:', data);
            if (data && data.team && data.team.name) {
                // Apply team colors after modal is shown
                setTimeout(() => {
                    console.log('Applying team colors for:', data.team.name);
                    applyTeamColors(data.team.name);
                }, 300);
            }
        })
        .catch(error => {
            console.log('Error fetching team data for colors:', error);
        });
}

// Override the original showPlayerProfile function
document.addEventListener('DOMContentLoaded', function() {
    console.log('Team colors script loaded');
    
    // Make function globally available
    window.applyTeamColors = applyTeamColors;
    window.getTeamColors = getTeamColors;
    
    // Store original function if it exists
    if (typeof showPlayerProfile !== 'undefined') {
        console.log('Overriding showPlayerProfile function');
        window.originalShowPlayerProfile = showPlayerProfile;
        window.showPlayerProfile = enhancedShowPlayerProfile;
    }
});

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { TEAM_COLORS, getTeamColors, applyTeamColors };
}