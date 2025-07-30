// Formation management and tactical visualization
if (typeof TacticalManager === 'undefined') {
    window.TacticalManager = class TacticalManager {
    constructor() {
        this.formations = {
            '4-4-2': {
                name: '4-4-2',
                positions: [
                    { id: 1, pos: 'GK', x: 50, y: 90, name: 'Goalkeeper' },
                    { id: 2, pos: 'DEF', x: 20, y: 72, name: 'Left Back' },
                    { id: 3, pos: 'DEF', x: 37, y: 68, name: 'Centre Back' },
                    { id: 4, pos: 'DEF', x: 63, y: 68, name: 'Centre Back' },
                    { id: 5, pos: 'DEF', x: 80, y: 72, name: 'Right Back' },
                    { id: 6, pos: 'MID', x: 20, y: 45, name: 'Left Midfielder' },
                    { id: 7, pos: 'MID', x: 37, y: 40, name: 'Centre Midfielder' },
                    { id: 8, pos: 'MID', x: 63, y: 40, name: 'Centre Midfielder' },
                    { id: 9, pos: 'MID', x: 80, y: 45, name: 'Right Midfielder' },
                    { id: 10, pos: 'FWD', x: 37, y: 18, name: 'Striker' },
                    { id: 11, pos: 'FWD', x: 63, y: 18, name: 'Striker' }
                ]
            },
            '4-3-3': {
                name: '4-3-3',
                positions: [
                    { id: 1, pos: 'GK', x: 50, y: 90, name: 'Goalkeeper' },
                    { id: 2, pos: 'DEF', x: 20, y: 72, name: 'Left Back' },
                    { id: 3, pos: 'DEF', x: 37, y: 68, name: 'Centre Back' },
                    { id: 4, pos: 'DEF', x: 63, y: 68, name: 'Centre Back' },
                    { id: 5, pos: 'DEF', x: 80, y: 72, name: 'Right Back' },
                    { id: 6, pos: 'MID', x: 30, y: 45, name: 'Centre Midfielder' },
                    { id: 7, pos: 'MID', x: 50, y: 40, name: 'Centre Midfielder' },
                    { id: 8, pos: 'MID', x: 70, y: 45, name: 'Centre Midfielder' },
                    { id: 9, pos: 'FWD', x: 20, y: 20, name: 'Left Winger' },
                    { id: 10, pos: 'FWD', x: 50, y: 15, name: 'Striker' },
                    { id: 11, pos: 'FWD', x: 80, y: 20, name: 'Right Winger' }
                ]
            },
            '3-5-2': {
                name: '3-5-2',
                positions: [
                    { id: 1, pos: 'GK', x: 50, y: 90, name: 'Goalkeeper' },
                    { id: 2, pos: 'DEF', x: 30, y: 68, name: 'Centre Back' },
                    { id: 3, pos: 'DEF', x: 50, y: 70, name: 'Centre Back' },
                    { id: 4, pos: 'DEF', x: 70, y: 68, name: 'Centre Back' },
                    { id: 5, pos: 'MID', x: 15, y: 50, name: 'Left Wing Back' },
                    { id: 6, pos: 'MID', x: 35, y: 40, name: 'Centre Midfielder' },
                    { id: 7, pos: 'MID', x: 50, y: 35, name: 'Centre Midfielder' },
                    { id: 8, pos: 'MID', x: 65, y: 40, name: 'Centre Midfielder' },
                    { id: 9, pos: 'MID', x: 85, y: 50, name: 'Right Wing Back' },
                    { id: 10, pos: 'FWD', x: 40, y: 18, name: 'Striker' },
                    { id: 11, pos: 'FWD', x: 60, y: 18, name: 'Striker' }
                ]
            },
            '5-3-2': {
                name: '5-3-2',
                positions: [
                    { id: 1, pos: 'GK', x: 50, y: 90, name: 'Goalkeeper' },
                    { id: 2, pos: 'DEF', x: 15, y: 75, name: 'Left Back' },
                    { id: 3, pos: 'DEF', x: 32, y: 68, name: 'Centre Back' },
                    { id: 4, pos: 'DEF', x: 50, y: 70, name: 'Centre Back' },
                    { id: 5, pos: 'DEF', x: 68, y: 68, name: 'Centre Back' },
                    { id: 6, pos: 'DEF', x: 85, y: 75, name: 'Right Back' },
                    { id: 7, pos: 'MID', x: 30, y: 40, name: 'Centre Midfielder' },
                    { id: 8, pos: 'MID', x: 50, y: 35, name: 'Centre Midfielder' },
                    { id: 9, pos: 'MID', x: 70, y: 40, name: 'Centre Midfielder' },
                    { id: 10, pos: 'FWD', x: 40, y: 18, name: 'Striker' },
                    { id: 11, pos: 'FWD', x: 60, y: 18, name: 'Striker' }
                ]
            }
        };
        
        this.currentFormation = '4-4-2';
        this.assignedPlayers = {};
    }
    
    renderFormation(pitchElement, formation = null) {
        if (formation) {
            this.currentFormation = formation;
        }
        
        const formationData = this.formations[this.currentFormation];
        if (!formationData || !pitchElement) return;
        
        // Clear existing positions
        pitchElement.innerHTML = '';
        
        // Add center circle and penalty areas
        this.addPitchMarkings(pitchElement);
        
        // Add player positions
        formationData.positions.forEach(position => {
            const playerElement = this.createPlayerPosition(position);
            pitchElement.appendChild(playerElement);
        });
    }
    
    addPitchMarkings(pitch) {
        // Center circle
        const centerCircle = document.createElement('div');
        centerCircle.className = 'center-circle';
        centerCircle.style.cssText = `
            position: absolute;
            left: 35%;
            top: 42%;
            width: 30%;
            height: 15%;
            border: 2px solid rgba(255,255,255,0.6);
            border-radius: 50%;
            pointer-events: none;
        `;
        pitch.appendChild(centerCircle);
        
        // Goal areas
        const topGoal = document.createElement('div');
        topGoal.className = 'goal-area';
        topGoal.style.cssText = `
            position: absolute;
            left: 40%;
            top: 0;
            width: 20%;
            height: 8%;
            border: 2px solid rgba(255,255,255,0.6);
            border-top: none;
            pointer-events: none;
        `;
        pitch.appendChild(topGoal);
        
        const bottomGoal = document.createElement('div');
        bottomGoal.className = 'goal-area';
        bottomGoal.style.cssText = `
            position: absolute;
            left: 40%;
            bottom: 0;
            width: 20%;
            height: 8%;
            border: 2px solid rgba(255,255,255,0.6);
            border-bottom: none;
            pointer-events: none;
        `;
        pitch.appendChild(bottomGoal);
    }
    
    createPlayerPosition(position) {
        const element = document.createElement('div');
        element.className = `player-position pos-${position.pos.toLowerCase()}`;
        element.dataset.positionId = position.id;
        element.dataset.positionType = position.pos;
        
        element.style.left = `${position.x}%`;
        element.style.top = `${position.y}%`;
        
        // Player number
        const number = document.createElement('span');
        number.className = 'player-number';
        number.textContent = position.id;
        element.appendChild(number);
        
        // Player name (if assigned)
        const assignedPlayer = this.assignedPlayers[position.id];
        if (assignedPlayer) {
            const nameElement = document.createElement('div');
            nameElement.className = 'player-name';
            nameElement.textContent = assignedPlayer.name;
            element.appendChild(nameElement);
            element.classList.add('assigned');
        }
        
        // Tooltip
        element.title = `${position.name} (${position.pos})`;
        
        // Click handler for assignment
        element.addEventListener('click', () => {
            this.handlePositionClick(position);
        });
        
        return element;
    }
    
    handlePositionClick(position) {
        // Emit event for position selection
        const event = new CustomEvent('positionClicked', {
            detail: { position, currentPlayer: this.assignedPlayers[position.id] }
        });
        document.dispatchEvent(event);
    }
    
    assignPlayer(positionId, player) {
        this.assignedPlayers[positionId] = player;
        
        // Update the visual representation
        const positionElement = document.querySelector(`[data-position-id="${positionId}"]`);
        if (positionElement) {
            let nameElement = positionElement.querySelector('.player-name');
            if (!nameElement) {
                nameElement = document.createElement('div');
                nameElement.className = 'player-name';
                positionElement.appendChild(nameElement);
            }
            
            nameElement.textContent = player.name;
            positionElement.classList.add('assigned');
        }
    }
    
    removePlayer(positionId) {
        delete this.assignedPlayers[positionId];
        
        // Update visual
        const positionElement = document.querySelector(`[data-position-id="${positionId}"]`);
        if (positionElement) {
            const nameElement = positionElement.querySelector('.player-name');
            if (nameElement) {
                nameElement.remove();
            }
            positionElement.classList.remove('assigned');
        }
    }
    
    getFormationAnalysis() {
        const positionCounts = { GK: 0, DEF: 0, MID: 0, FWD: 0 };
        const assignedCount = Object.keys(this.assignedPlayers).length;
        
        // Count assigned positions
        Object.values(this.assignedPlayers).forEach(player => {
            if (player.position) {
                positionCounts[player.position] = (positionCounts[player.position] || 0) + 1;
            }
        });
        
        // Formation analysis
        const formationData = this.formations[this.currentFormation];
        const requiredPositions = { GK: 0, DEF: 0, MID: 0, FWD: 0 };
        
        formationData.positions.forEach(pos => {
            requiredPositions[pos.pos]++;
        });
        
        const completeness = (assignedCount / 11) * 100;
        
        return {
            formation: this.currentFormation,
            assignedPlayers: assignedCount,
            totalPositions: 11,
            completeness: completeness,
            positionCounts,
            requiredPositions,
            missingPositions: this.getMissingPositions(requiredPositions, positionCounts)
        };
    }
    
    getMissingPositions(required, current) {
        const missing = [];
        
        Object.keys(required).forEach(pos => {
            const needed = required[pos] - (current[pos] || 0);
            if (needed > 0) {
                missing.push({ position: pos, count: needed });
            }
        });
        
        return missing;
    }
    
    exportFormation() {
        return {
            formation: this.currentFormation,
            players: this.assignedPlayers,
            timestamp: new Date().toISOString()
        };
    }
    
    importFormation(data) {
        if (data.formation && this.formations[data.formation]) {
            this.currentFormation = data.formation;
        }
        
        if (data.players) {
            this.assignedPlayers = { ...data.players };
        }
        
        // Re-render if needed
        const pitch = document.querySelector('.formation-pitch');
        if (pitch) {
            this.renderFormation(pitch);
        }
    }
}

// Team analysis utilities
class TeamAnalyzer {
    static analyzeBalance(players) {
        const positions = { GK: 0, DEF: 0, MID: 0, FWD: 0 };
        const ages = [];
        const values = [];
        const leagues = {};
        
        players.forEach(player => {
            if (player.position) positions[player.position]++;
            if (player.age) ages.push(player.age);
            if (player.market_value) values.push(player.market_value);
            if (player.league) {
                leagues[player.league] = (leagues[player.league] || 0) + 1;
            }
        });
        
        const avgAge = ages.length ? ages.reduce((a, b) => a + b, 0) / ages.length : 0;
        const totalValue = values.reduce((a, b) => a + b, 0);
        
        return {
            positionBalance: positions,
            averageAge: avgAge,
            totalValue: totalValue,
            leagueDistribution: leagues,
            squadSize: players.length
        };
    }
    
    static getRecommendations(analysis, formation) {
        const recommendations = [];
        const formationReqs = this.getFormationRequirements(formation);
        
        // Position recommendations
        Object.keys(formationReqs).forEach(pos => {
            const current = analysis.positionBalance[pos] || 0;
            const required = formationReqs[pos];
            
            if (current < required) {
                recommendations.push({
                    type: 'position',
                    priority: 'high',
                    message: `Need ${required - current} more ${pos} player(s)`
                });
            } else if (current > required + 1) {
                recommendations.push({
                    type: 'position',
                    priority: 'low',
                    message: `Consider trading excess ${pos} players`
                });
            }
        });
        
        // Age recommendations
        if (analysis.averageAge > 30) {
            recommendations.push({
                type: 'age',
                priority: 'medium',
                message: 'Squad is aging - consider younger players'
            });
        } else if (analysis.averageAge < 23) {
            recommendations.push({
                type: 'age',
                priority: 'medium',
                message: 'Young squad - add experience'
            });
        }
        
        // Value recommendations
        if (analysis.totalValue < 200) {
            recommendations.push({
                type: 'value',
                priority: 'medium',
                message: 'Consider higher-value players for key positions'
            });
        }
        
        return recommendations;
    }
    
    static getFormationRequirements(formation) {
        const requirements = {
            '4-4-2': { GK: 1, DEF: 4, MID: 4, FWD: 2 },
            '4-3-3': { GK: 1, DEF: 4, MID: 3, FWD: 3 },
            '3-5-2': { GK: 1, DEF: 3, MID: 5, FWD: 2 },
            '5-3-2': { GK: 1, DEF: 5, MID: 3, FWD: 2 }
        };
        
        return requirements[formation] || requirements['4-4-2'];
    }
    }
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { TacticalManager, TeamAnalyzer };
}
