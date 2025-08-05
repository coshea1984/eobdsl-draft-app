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
    'FC Squirrel': {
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
    'O Torch': {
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
        cups: [
            { season: '2024/25', type: 'cup' }
        ],
        cabinet_class: 'cabinet-right-touch'
    }
};

// SVG for League Shield (Silver/Shiny)
function createLeagueShield(season, hasAsterisk = false) {
    return `
        <div class="trophy-item league-shield" title="League Champion ${season}${hasAsterisk ? ' *' : ''}" style="text-align: center; margin: 5px;">
            <div style="font-size: 32px; filter: drop-shadow(2px 2px 4px rgba(0,0,0,0.5));">🛡️</div>
            <div style="font-size: 8px; color: #ffd700; font-weight: bold;">${season}${hasAsterisk ? '*' : ''}</div>
        </div>
    `;
}

// Cup Trophy (Gold)
function createCupTrophy(season) {
    return `
        <div class="trophy-item cup-trophy" title="Cup Winner ${season}" style="text-align: center; margin: 5px;">
            <div style="font-size: 32px; filter: drop-shadow(2px 2px 4px rgba(0,0,0,0.5));">🏆</div>
            <div style="font-size: 8px; color: #ffd700; font-weight: bold;">${season}</div>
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
    
    // Find the trophy cabinet container in the template
    const cabinetId = `trophy-cabinet-${teamName.replace(/\s+/g, '-')}`;
    const cabinetContainer = document.getElementById(cabinetId);
    
    if (!cabinetContainer) {
        console.log('Trophy cabinet container not found for:', teamName, 'Expected ID:', cabinetId);
        // Try alternative IDs
        const altIds = [
            `trophy-cabinet-${teamName}`,
            `trophy-cabinet-${teamName.toLowerCase().replace(/\s+/g, '-')}`,
            `trophy-cabinet-${teamName.replace(/\s+/g, '_')}`
        ];
        for (const altId of altIds) {
            const altContainer = document.getElementById(altId);
            if (altContainer) {
                console.log('Found alternative container:', altId);
                cabinetContainer = altContainer;
                break;
            }
        }
        if (!cabinetContainer) {
            console.log('No trophy cabinet container found for any ID variation');
            return;
        }
    }
    
    // Get team trophy data
    const trophies = TEAM_TROPHIES[teamName];
    if (!trophies) {
        console.log('No trophy data found for:', teamName);
        console.log('Available teams:', Object.keys(TEAM_TROPHIES));
        return;
    }
    
    // Create trophy HTML
    let trophyHTML = '';
    
    // Add league trophies
    trophies.leagues.forEach(trophy => {
        trophyHTML += createLeagueShield(trophy.season, trophy.asterisk);
    });
    
    // Add cup trophies
    trophies.cups.forEach(trophy => {
        trophyHTML += createCupTrophy(trophy.season);
    });
    
    // Add shame markers if applicable
    const shameYears = LAST_PLACE_SHAME[teamName];
    if (shameYears && shameYears.length > 0) {
        shameYears.forEach(year => {
            trophyHTML += `
                <div class="shame-marker" title="Last Place ${year}" style="text-align: center; opacity: 0.7;">
                    <div style="font-size: 24px;">🥩</div>
                    <div style="font-size: 10px; color: #888;">${year}</div>
                </div>
            `;
        });
        if (shameYears.length > 1) {
            trophyHTML += '<div style="color: #ff6b6b; font-size: 10px; text-align: center; margin-top: 5px;">Back to back steaks!</div>';
        }
    }
    
    // Handle empty cabinet
    if (trophies.leagues.length === 0 && trophies.cups.length === 0 && (!shameYears || shameYears.length === 0)) {
        trophyHTML = '<div style="color: #888; text-align: center; font-style: italic;">🕸️ Awaiting first trophy... 🕸️</div>';
    }
    
    // Set the trophy cabinet content
    cabinetContainer.innerHTML = trophyHTML;
    console.log('Trophy cabinet populated for:', teamName);
    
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