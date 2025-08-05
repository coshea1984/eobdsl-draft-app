// Trophy System JavaScript

// Last place shame markers (steak emoji)
const LAST_PLACE_SHAME = {
    'Hodspurs': ['21/22'],
    'Spice Boys': ['22/23'],
    'Venk': ['23/24', '24/25']
};

// Trophy data for each team
const TEAM_TROPHIES = {
    'LA Squirrels': {
        leagues: [
            { season: '2022/23', type: 'league' },
            { season: '2023/24', type: 'league' }
        ],
        cups: [],
        cabinet_class: 'cabinet-squirrels'
    },
    'CTU': {
        leagues: [
            { season: '2024/25', type: 'league' }
        ],
        cups: [
            { season: '2024/25', type: 'cup' }
        ],
        cabinet_class: 'cabinet-ctu',
        is_champion: true
    },
    'Wizards': {
        leagues: [],
        cups: [
            { season: '2023/24', type: 'cup' }
        ],
        cabinet_class: 'cabinet-wizards'
    },
    'Venk': {
        leagues: [],
        cups: [
            { season: '2021/22', type: 'cup' }
        ],
        cabinet_class: 'cabinet-venk'
    },
    'Olympique Torch': {
        leagues: [
            { season: '2020/21', type: 'league', asterisk: true }
        ],
        cups: [
            { season: '2022/23', type: 'cup' }
        ],
        cabinet_class: 'cabinet-torch'
    },
    'Hodspurs': {
        leagues: [],
        cups: [],
        cabinet_class: 'cabinet-hodspurs'
    },
    'Spice Boys': {
        leagues: [
            { season: '2021/22', type: 'league' }
        ],
        cups: [],
        cabinet_class: 'cabinet-spice-boys'
    },
    'Right Touch': {
        leagues: [],
        cups: [],
        cabinet_class: 'cabinet-right-touch'
    }
};

// SVG for League Shield (Silver/Shiny)
function createLeagueShield(season, hasAsterisk = false) {
    return `
        <div class="league-shield" title="League Champion ${season}${hasAsterisk ? ' *' : ''}">
            <svg viewBox="0 0 80 100" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <linearGradient id="silverGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" style="stop-color:#f8f8ff;stop-opacity:1" />
                        <stop offset="20%" style="stop-color:#e6e6fa;stop-opacity:1" />
                        <stop offset="50%" style="stop-color:#c0c0c0;stop-opacity:1" />
                        <stop offset="80%" style="stop-color:#a9a9a9;stop-opacity:1" />
                        <stop offset="100%" style="stop-color:#808080;stop-opacity:1" />
                    </linearGradient>
                </defs>
                <path d="M40 5 L15 25 L15 75 L40 95 L65 75 L65 25 Z" 
                      fill="url(#silverGrad)" 
                      stroke="#ffd700" 
                      stroke-width="2"/>
                <text x="40" y="35" text-anchor="middle" fill="#000" font-family="Arial" font-size="8" font-weight="bold">LEAGUE</text>
                <text x="40" y="50" text-anchor="middle" fill="#000" font-family="Arial" font-size="10" font-weight="bold">⚽</text>
                <text x="40" y="65" text-anchor="middle" fill="#000" font-family="Arial" font-size="6">${season}</text>
                ${hasAsterisk ? '<text x="40" y="80" text-anchor="middle" fill="#ff0000" font-family="Arial" font-size="12" font-weight="bold">*</text>' : ''}
            </svg>
        </div>
    `;
}

// SVG for Cup Trophy (Jules Rimet style with Mickey Mouse reference)
function createCupTrophy(season) {
    return `
        <div class="cup-trophy" title="Cup Winner ${season}">
            <svg viewBox="0 0 60 75" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <linearGradient id="goldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" style="stop-color:#ffd700;stop-opacity:1" />
                        <stop offset="30%" style="stop-color:#ffed4a;stop-opacity:1" />
                        <stop offset="70%" style="stop-color:#f59e0b;stop-opacity:1" />
                        <stop offset="100%" style="stop-color:#d97706;stop-opacity:1" />
                    </linearGradient>
                </defs>
                <!-- Cup Bowl -->
                <ellipse cx="30" cy="35" rx="20" ry="15" fill="url(#goldGrad)" stroke="#b45309" stroke-width="1"/>
                <!-- Cup Base -->
                <rect x="25" y="50" width="10" height="8" fill="url(#goldGrad)" stroke="#b45309" stroke-width="1"/>
                <rect x="20" y="58" width="20" height="4" fill="url(#goldGrad)" stroke="#b45309" stroke-width="1"/>
                <!-- Handles (Mickey Mouse ears reference) -->
                <circle cx="10" cy="35" r="6" fill="url(#goldGrad)" stroke="#b45309" stroke-width="1"/>
                <circle cx="50" cy="35" r="6" fill="url(#goldGrad)" stroke="#b45309" stroke-width="1"/>
                <!-- Cup details -->
                <text x="30" y="30" text-anchor="middle" fill="#8b4513" font-family="Arial" font-size="6">CUP</text>
                <text x="30" y="40" text-anchor="middle" fill="#8b4513" font-family="Arial" font-size="8">🏆</text>
                <text x="30" y="70" text-anchor="middle" fill="#8b4513" font-family="Arial" font-size="6" font-weight="bold">${season}</text>
            </svg>
        </div>
    `;
}

// Create trophy cabinet for a team
function createTrophyCabinet(teamName) {
    const trophies = TEAM_TROPHIES[teamName];
    if (!trophies) return '';

    let trophyHTML = '';
    
    // Add league shields
    trophies.leagues.forEach(trophy => {
        trophyHTML += createLeagueShield(trophy.season, trophy.asterisk);
    });
    
    // Add cups
    trophies.cups.forEach(trophy => {
        trophyHTML += createCupTrophy(trophy.season);
    });
    
    // Add shame markers for last place finishers
    const shameYears = LAST_PLACE_SHAME[teamName];
    if (shameYears && shameYears.length > 0) {
        trophyHTML += '<div class="shame-section">';
        shameYears.forEach(year => {
            trophyHTML += `
                <div class="shame-marker">
                    <img src="/static/images/steak_emoji.png" alt="Last Place" style="width: 40px; height: 40px; opacity: 0.8;">
                    <div class="shame-year">${year}</div>
                </div>
            `;
        });
        if (shameYears.length > 1) {
            trophyHTML += '<div class="shame-text">Back to back steaks!</div>';
        }
        trophyHTML += '</div>';
    }
    
    // Handle empty cabinet - show waiting message for teams with no trophies
    if (trophies.leagues.length === 0 && trophies.cups.length === 0 && (!shameYears || shameYears.length === 0)) {
        trophyHTML = '<div class="no-trophies">🕸️ Awaiting first trophy... 🕸️</div>';
    }
    
    return `
        <div class="trophy-cabinet-wallpaper ${trophies.cabinet_class}"></div>
        <div class="trophy-cabinet-static ${trophies.cabinet_class}">
            <div class="trophy-display">
                <h4>🏆 ${teamName} Honours</h4>
                <div class="trophies-grid">
                    ${trophyHTML}
                </div>
            </div>
        </div>
    `;
}

// Create champion banner for CTU
function createChampionBanner() {
    return '<div class="champion-banner">🏆 REIGNING CHAMPION 🏆</div>';
}

// Create fireworks effect
function createFireworks() {
    const colors = ['gold', 'red', 'blue', 'green', 'purple'];
    const container = document.createElement('div');
    container.style.position = 'absolute';
    container.style.top = '0';
    container.style.left = '0';
    container.style.width = '100%';
    container.style.height = '100%';
    container.style.pointerEvents = 'none';
    container.style.zIndex = '5';
    
    for (let i = 0; i < 20; i++) {
        setTimeout(() => {
            const firework = document.createElement('div');
            firework.className = `firework ${colors[Math.floor(Math.random() * colors.length)]}`;
            firework.style.left = Math.random() * 100 + '%';
            firework.style.top = Math.random() * 80 + '%';
            
            container.appendChild(firework);
            
            setTimeout(() => {
                if (container.contains(firework)) {
                    container.removeChild(firework);
                }
            }, 2000);
        }, i * 100);
    }
    
    return container;
}

// Play Queen's "We Are The Champions" for CTU
function playQueenChampions() {
    try {
        const audio = new Audio('/static/audio/queen_champions.mp3');
        audio.volume = 0.6;
        audio.play().catch(e => {
            console.log('Audio playback failed:', e);
        });
    } catch (e) {
        console.log('Audio initialization failed:', e);
    }
}

// Initialize trophy cabinet for current team
function initializeTrophyCabinet(teamName) {
    console.log('Creating trophy cabinet for team:', teamName);
    
    // Remove any existing trophy cabinet
    const existingCabinet = document.querySelector('.trophy-cabinet-container');
    if (existingCabinet) {
        existingCabinet.remove();
    }
    
    // Add trophy cabinet as part of the room background
    const cabinetHTML = createTrophyCabinet(teamName);
    if (cabinetHTML) {
        const teamDraftRoom = document.querySelector('.team-draft-room');
        if (teamDraftRoom) {
            const cabinetDiv = document.createElement('div');
            cabinetDiv.className = 'trophy-cabinet-container';
            cabinetDiv.innerHTML = cabinetHTML;
            cabinetDiv.style.position = 'absolute';
            cabinetDiv.style.top = '0';
            cabinetDiv.style.left = '0';
            cabinetDiv.style.width = '100%';
            cabinetDiv.style.height = '100%';
            cabinetDiv.style.pointerEvents = 'none';
            cabinetDiv.style.zIndex = '1';
            
            teamDraftRoom.appendChild(cabinetDiv);
            console.log('Trophy cabinet integrated into room background');
        }
    }
    
    // Special handling for current champion (CTU)
    const trophies = TEAM_TROPHIES[teamName];
    if (trophies && trophies.is_champion) {
        // Add champion banner
        const banner = document.createElement('div');
        banner.innerHTML = createChampionBanner();
        banner.style.position = 'fixed';
        banner.style.zIndex = '1001';
        document.body.appendChild(banner);
        
        // Add James Bond theme styling
        document.body.classList.add('james-bond-theme');
        
        // Create fireworks
        const fireworks = createFireworks();
        document.body.appendChild(fireworks);
        
        // Play Queen's "We Are The Champions"
        setTimeout(() => {
            playQueenChampions();
        }, 1000);
        
        // Remove fireworks after 10 seconds
        setTimeout(() => {
            if (document.body.contains(fireworks)) {
                document.body.removeChild(fireworks);
            }
        }, 10000);
    }
}

// Export for use in templates
window.TrophySystem = {
    initializeTrophyCabinet,
    createTrophyCabinet,
    TEAM_TROPHIES
};