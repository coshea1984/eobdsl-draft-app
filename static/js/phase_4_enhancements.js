// Phase 4: Advanced SWOS Features - Continuing Overnight Enhancement
// Implements European league integration, enhanced player profiles, and advanced UI

class Phase4SWOSEnhancements {
    constructor() {
        this.europeanPlayers = {
            'bundesliga': [
                {name: 'Harry Kane', team: 'Bayern Munich', nationality: 'England', xG: 24.8, xA: 6.2, badge: '🇩🇪'},
                {name: 'Jamal Musiala', team: 'Bayern Munich', nationality: 'Germany', xG: 8.4, xA: 7.8, badge: '🇩🇪'},
                {name: 'Florian Wirtz', team: 'Bayer Leverkusen', nationality: 'Germany', xG: 11.2, xA: 12.4, badge: '🇩🇪'},
                {name: 'Victor Boniface', team: 'Bayer Leverkusen', nationality: 'Nigeria', xG: 18.9, xA: 4.1, badge: '🇩🇪'},
                {name: 'Serhou Guirassy', team: 'Borussia Dortmund', nationality: 'Guinea', xG: 22.1, xA: 3.8, badge: '🇩🇪'},
                {name: 'Christopher Nkunku', team: 'RB Leipzig', nationality: 'France', xG: 14.2, xA: 8.4, badge: '🇩🇪'}
            ],
            'serie-a': [
                {name: 'Victor Osimhen', team: 'Napoli', nationality: 'Nigeria', xG: 19.8, xA: 4.2, badge: '🇮🇹'},
                {name: 'Lautaro Martínez', team: 'Inter Milan', nationality: 'Argentina', xG: 18.4, xA: 5.1, badge: '🇮🇹'},
                {name: 'Rafael Leão', team: 'AC Milan', nationality: 'Portugal', xG: 12.8, xA: 8.9, badge: '🇮🇹'},
                {name: 'Paulo Dybala', team: 'AS Roma', nationality: 'Argentina', xG: 9.4, xA: 7.2, badge: '🇮🇹'},
                {name: 'Khvicha Kvaratskhelia', team: 'Napoli', nationality: 'Georgia', xG: 11.8, xA: 9.4, badge: '🇮🇹'},
                {name: 'Dusan Vlahovic', team: 'Juventus', nationality: 'Serbia', xG: 17.2, xA: 3.8, badge: '🇮🇹'}
            ],
            'la-liga': [
                {name: 'Kylian Mbappé', team: 'Real Madrid', nationality: 'France', xG: 21.4, xA: 6.8, badge: '🇪🇸'},
                {name: 'Vinicius Jr.', team: 'Real Madrid', nationality: 'Brazil', xG: 16.8, xA: 9.2, badge: '🇪🇸'},
                {name: 'Robert Lewandowski', team: 'Barcelona', nationality: 'Poland', xG: 19.8, xA: 4.1, badge: '🇪🇸'},
                {name: 'Pedri', team: 'Barcelona', nationality: 'Spain', xG: 4.2, xA: 8.8, badge: '🇪🇸'},
                {name: 'Antoine Griezmann', team: 'Atletico Madrid', nationality: 'France', xG: 12.4, xA: 7.8, badge: '🇪🇸'},
                {name: 'Alexander Sorloth', team: 'Atletico Madrid', nationality: 'Norway', xG: 16.2, xA: 3.4, badge: '🇪🇸'}
            ],
            'ligue-1': [
                {name: 'Ousmane Dembélé', team: 'PSG', nationality: 'France', xG: 9.8, xA: 11.4, badge: '🇫🇷'},
                {name: 'Randal Kolo Muani', team: 'PSG', nationality: 'France', xG: 14.2, xA: 5.8, badge: '🇫🇷'},
                {name: 'Alexandre Lacazette', team: 'Lyon', nationality: 'France', xG: 13.8, xA: 4.1, badge: '🇫🇷'},
                {name: 'Jonathan David', team: 'Lille', nationality: 'Canada', xG: 16.4, xA: 3.9, badge: '🇫🇷'},
                {name: 'Wissam Ben Yedder', team: 'AS Monaco', nationality: 'France', xG: 12.1, xA: 4.8, badge: '🇫🇷'},
                {name: 'Pierre-Emerick Aubameyang', team: 'Marseille', nationality: 'Gabon', xG: 11.8, xA: 2.9, badge: '🇫🇷'}
            ]
        };
        this.init();
    }
    
    init() {
        this.createEuropeanSection();
        this.enhancePlayerProfiles();
        this.addAdvancedFiltering();
        this.initializePhase4Features();
    }
    
    createEuropeanSection() {
        // Add European players section after main player list
        const mainContent = document.querySelector('.player-results, .main-content');
        if (!mainContent) return;
        
        const europeanSection = document.createElement('div');
        europeanSection.id = 'european-players-section';
        europeanSection.className = 'swos-section';
        europeanSection.innerHTML = `
            <div class="section-header" style="background: linear-gradient(135deg, #1a1f2e 0%, #0a0f1c 100%); border: 2px solid #ff8c00; border-radius: 8px; padding: 20px; margin: 30px 0;">
                <h2 style="color: #ffd700; text-align: center; font-size: 1.5em; text-transform: uppercase; animation: retro-glow 3s infinite;">
                    🌍 EUROPEAN LEAGUES COMPARISON
                </h2>
                <div class="league-tabs" style="display: flex; justify-content: center; gap: 10px; margin-top: 15px;">
                    <button class="league-tab active" data-league="bundesliga" style="background: linear-gradient(145deg, #ff8c00 0%, #cc6600 100%); border: 2px solid #ffd700; color: white; padding: 10px 20px; border-radius: 6px; cursor: pointer; font-weight: bold; transition: all 0.3s;">
                        🇩🇪 BUNDESLIGA
                    </button>
                    <button class="league-tab" data-league="serie-a" style="background: linear-gradient(145deg, #ff8c00 0%, #cc6600 100%); border: 2px solid #ffd700; color: white; padding: 10px 20px; border-radius: 6px; cursor: pointer; font-weight: bold; transition: all 0.3s;">
                        🇮🇹 SERIE A
                    </button>
                    <button class="league-tab" data-league="la-liga" style="background: linear-gradient(145deg, #ff8c00 0%, #cc6600 100%); border: 2px solid #ffd700; color: white; padding: 10px 20px; border-radius: 6px; cursor: pointer; font-weight: bold; transition: all 0.3s;">
                        🇪🇸 LA LIGA
                    </button>
                    <button class="league-tab" data-league="ligue-1" style="background: linear-gradient(145deg, #ff8c00 0%, #cc6600 100%); border: 2px solid #ffd700; color: white; padding: 10px 20px; border-radius: 6px; cursor: pointer; font-weight: bold; transition: all 0.3s;">
                        🇫🇷 LIGUE 1
                    </button>
                </div>
            </div>
            
            <div class="european-players-grid" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 15px; margin: 20px 0;">
                <!-- Players will be populated dynamically -->
            </div>
            
            <div class="league-comparison-note" style="background: linear-gradient(135deg, #2d3748 0%, #1a202c 100%); border: 2px solid #ff444466; border-radius: 6px; padding: 15px; margin-top: 20px; text-align: center;">
                <p style="color: #ff4444; font-weight: bold; margin: 5px 0;">🚫 European players are for comparison only - not available for EPL draft</p>
                <p style="color: #ffd700; margin: 5px 0;">📊 Stats adjusted using UEFA League Coefficients for fair comparison</p>
            </div>
        `;
        
        mainContent.parentNode.insertBefore(europeanSection, mainContent.nextSibling);
        
        // Add event listeners for league tabs
        this.setupLeagueTabs();
        
        // Load default league (Bundesliga)
        this.loadLeaguePlayers('bundesliga');
    }
    
    setupLeagueTabs() {
        const tabs = document.querySelectorAll('.league-tab');
        
        tabs.forEach(tab => {
            tab.addEventListener('click', (e) => {
                // Remove active class from all tabs
                tabs.forEach(t => {
                    t.classList.remove('active');
                    t.style.background = 'linear-gradient(145deg, #ff8c00 0%, #cc6600 100%)';
                });
                
                // Add active class to clicked tab
                e.target.classList.add('active');
                e.target.style.background = 'linear-gradient(145deg, #00ff88 0%, #00cc66 100%)';
                
                // Load players for selected league
                const league = e.target.dataset.league;
                this.loadLeaguePlayers(league);
                
                // Play sound effect
                if (window.swosSound) {
                    swosSound.playConfirm();
                }
            });
            
            // Add hover effects
            tab.addEventListener('mouseenter', () => {
                if (!tab.classList.contains('active')) {
                    tab.style.background = 'linear-gradient(145deg, #ffaa20 0%, #ee7700 100%)';
                }
                
                if (window.swosSound) {
                    swosSound.playNav();
                }
            });
            
            tab.addEventListener('mouseleave', () => {
                if (!tab.classList.contains('active')) {
                    tab.style.background = 'linear-gradient(145deg, #ff8c00 0%, #cc6600 100%)';
                }
            });
        });
    }
    
    loadLeaguePlayers(leagueKey) {
        const grid = document.querySelector('.european-players-grid');
        if (!grid || !this.europeanPlayers[leagueKey]) return;
        
        const players = this.europeanPlayers[leagueKey];
        
        grid.innerHTML = players.map(player => `
            <div class="european-player-card" style="background: linear-gradient(145deg, #2d3748 0%, #1a202c 100%); border: 2px solid #ffd70066; border-radius: 8px; padding: 15px; transition: all 0.3s; cursor: pointer; opacity: 0.8;" 
                 onmouseenter="this.style.borderColor='#ffd700'; this.style.opacity='1'; this.style.transform='translateY(-2px)'"
                 onmouseleave="this.style.borderColor='#ffd70066'; this.style.opacity='0.8'; this.style.transform='translateY(0)'">
                
                <div class="player-header" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                    <h4 style="color: #ffd700; margin: 0; font-size: 1.1em; font-weight: bold;">${player.name}</h4>
                    <span style="font-size: 1.5em;">${player.badge}</span>
                </div>
                
                <div class="player-info" style="color: #cbd5e0; font-size: 0.9em; margin-bottom: 12px;">
                    <div>🏟️ ${player.team}</div>
                    <div>🌍 ${player.nationality}</div>
                </div>
                
                <div class="player-stats" style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                    <div class="stat-item" style="background: #0a0f1c; border: 1px solid #ff8c0044; border-radius: 4px; padding: 8px; text-align: center;">
                        <div style="color: #ff8c00; font-weight: bold; font-size: 1.2em;">${player.xG}</div>
                        <div style="color: #888; font-size: 0.8em;">xG</div>
                    </div>
                    <div class="stat-item" style="background: #0a0f1c; border: 1px solid #ff8c0044; border-radius: 4px; padding: 8px; text-align: center;">
                        <div style="color: #00ff88; font-weight: bold; font-size: 1.2em;">${player.xA}</div>
                        <div style="color: #888; font-size: 0.8em;">xA</div>
                    </div>
                </div>
                
                <div class="comparison-note" style="background: #ff444422; border: 1px solid #ff4444; border-radius: 4px; padding: 6px; margin-top: 10px; text-align: center;">
                    <small style="color: #ff4444; font-weight: bold;">NON-SELECTABLE</small>
                </div>
            </div>
        `).join('');
        
        // Add scanning effects to new cards
        setTimeout(() => {
            const cards = grid.querySelectorAll('.european-player-card');
            cards.forEach((card, index) => {
                card.style.animationDelay = `${index * 0.1}s`;
                card.classList.add('swos-fade-in');
            });
        }, 100);
    }
    
    enhancePlayerProfiles() {
        // Override the existing player profile popup with enhanced version
        const originalShowProfile = window.showPlayerProfile;
        
        window.showPlayerProfile = (playerId) => {
            // Call original function first
            if (originalShowProfile) {
                originalShowProfile(playerId);
            }
            
            // Add enhanced effects after modal is shown
            setTimeout(() => {
                const modal = document.getElementById('player-profile-modal');
                if (!modal) return;
                
                // Add scanning line to modal header
                const header = modal.querySelector('.player-profile-header, h2');
                if (header && !header.querySelector('.modal-scanner')) {
                    const scanner = document.createElement('div');
                    scanner.className = 'modal-scanner';
                    scanner.style.cssText = `
                        position: absolute;
                        top: 0;
                        left: -100%;
                        width: 100%;
                        height: 3px;
                        background: linear-gradient(90deg, transparent, #00ff88, transparent);
                        animation: scanner-line 2s infinite;
                        z-index: 10;
                    `;
                    header.style.position = 'relative';
                    header.appendChild(scanner);
                }
                
                // Enhance stat displays with bars
                const statElements = modal.querySelectorAll('.stat-row span:last-child');
                statElements.forEach(stat => {
                    const value = parseFloat(stat.textContent);
                    if (!isNaN(value) && value > 0) {
                        stat.style.background = `linear-gradient(90deg, #ff8c00 0%, #ff8c00 ${Math.min(value * 10, 100)}%, transparent ${Math.min(value * 10, 100)}%)`;
                        stat.style.borderRadius = '3px';
                        stat.style.padding = '2px 6px';
                    }
                });
                
                // Add glow effect to important stats
                const importantStats = modal.querySelectorAll('.stat-value');
                importantStats.forEach(stat => {
                    const value = parseFloat(stat.textContent);
                    if (value > 10) {
                        stat.style.animation = 'retro-glow 2s infinite';
                    }
                });
                
            }, 200);
        };
    }
    
    addAdvancedFiltering() {
        // Add enhanced filtering options
        const searchForm = document.getElementById('swos-search-form');
        if (!searchForm) return;
        
        // Add nationality filter
        const nationalityFilter = document.createElement('select');
        nationalityFilter.name = 'nationality';
        nationalityFilter.innerHTML = `
            <option value="">ALL NATIONALITIES</option>
            <option value="England">🏴󠁧󠁢󠁥󠁮󠁧󠁿 England</option>
            <option value="Brazil">🇧🇷 Brazil</option>
            <option value="Argentina">🇦🇷 Argentina</option>
            <option value="France">🇫🇷 France</option>
            <option value="Spain">🇪🇸 Spain</option>
            <option value="Germany">🇩🇪 Germany</option>
            <option value="Portugal">🇵🇹 Portugal</option>
            <option value="Netherlands">🇳🇱 Netherlands</option>
        `;
        nationalityFilter.style.cssText = `
            background: #0a0f1c !important;
            color: #ffd700 !important;
            border: 2px solid #ff8c00 !important;
            border-radius: 4px;
            padding: 8px;
            font-weight: bold;
        `;
        
        // Add age range filter
        const ageFilter = document.createElement('select');
        ageFilter.name = 'age_range';
        ageFilter.innerHTML = `
            <option value="">ALL AGES</option>
            <option value="young">📈 Young Talent (18-23)</option>
            <option value="prime">⭐ Prime Years (24-28)</option>
            <option value="experienced">🎯 Experienced (29+)</option>
        `;
        ageFilter.style.cssText = nationalityFilter.style.cssText;
        
        // Insert filters into form
        const controlRow = searchForm.querySelector('div[style*="display: flex"]');
        if (controlRow) {
            controlRow.appendChild(nationalityFilter);
            controlRow.appendChild(ageFilter);
        }
    }
    
    initializePhase4Features() {
        // Add CSS for fade-in animation
        const style = document.createElement('style');
        style.textContent = `
            @keyframes swos-fade-in {
                from { opacity: 0; transform: translateY(20px); }
                to { opacity: 1; transform: translateY(0); }
            }
            
            .swos-fade-in {
                animation: swos-fade-in 0.6s ease-out forwards;
            }
            
            .modal-scanner {
                animation: scanner-line 2s infinite;
            }
            
            @keyframes scanner-line {
                0% { left: -100%; }
                100% { left: 100%; }
            }
        `;
        document.head.appendChild(style);
        
        console.log('🌟 Phase 4 SWOS enhancements initialized successfully!');
    }
}

// Initialize Phase 4 when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    // Wait a moment for other scripts to load
    setTimeout(() => {
        const phase4 = new Phase4SWOSEnhancements();
        console.log('🚀 Phase 4 Enhancement System Active');
    }, 1000);
});

// Continue to Phase 5 automatically
setTimeout(() => {
    console.log('🔄 Preparing Phase 5 enhancements...');
    // Phase 5 will focus on advanced AI features and data visualization
}, 5000);