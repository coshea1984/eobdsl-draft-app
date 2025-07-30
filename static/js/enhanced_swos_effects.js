// Enhanced SWOS 96/97 Effects - Overnight Enhancement
// Adds strobing, animations, and retro arcade feel

class SWOSEnhancedEffects {
    constructor() {
        this.isActive = true;
        this.scannerLines = [];
        this.hologramElements = [];
        this.init();
    }
    
    init() {
        this.addGlobalEffects();
        this.enhancePlayerCards();
        this.addScannerOverlays();
        this.createHolographicText();
        this.addPulsingEffects();
        this.initializeArcadeUI();
    }
    
    addGlobalEffects() {
        // Add main scanner overlay to body
        const scannerOverlay = document.createElement('div');
        scannerOverlay.id = 'global-scanner';
        scannerOverlay.style.cssText = `
            position: fixed;
            top: 0;
            left: -100%;
            width: 100%;
            height: 3px;
            background: linear-gradient(90deg, transparent, #00ff88, #ffd700, #00ff88, transparent);
            z-index: 9999;
            animation: scanner-sweep 8s infinite;
            pointer-events: none;
        `;
        document.body.appendChild(scannerOverlay);
        
        // Add CSS for scanner animation
        const style = document.createElement('style');
        style.textContent = `
            @keyframes scanner-sweep {
                0% { left: -100%; }
                100% { left: 100%; }
            }
            
            @keyframes data-stream {
                0% { opacity: 0.3; transform: translateY(0); }
                50% { opacity: 1; }
                100% { opacity: 0.3; transform: translateY(-5px); }
            }
            
            @keyframes retro-glow {
                0%, 100% { 
                    text-shadow: 0 0 5px #ff8c00, 0 0 10px #ff8c00, 0 0 15px #ff8c00;
                    box-shadow: 0 0 5px #ff8c0066;
                }
                50% { 
                    text-shadow: 0 0 10px #ffd700, 0 0 20px #ffd700, 0 0 30px #ffd700;
                    box-shadow: 0 0 15px #ffd70066;
                }
            }
            
            .swos-data-stream {
                animation: data-stream 2s infinite;
            }
            
            .retro-glow {
                animation: retro-glow 3s infinite;
            }
        `;
        document.head.appendChild(style);
    }
    
    enhancePlayerCards() {
        const playerCards = document.querySelectorAll('.player-result, .player-card');
        
        playerCards.forEach((card, index) => {
            // Stagger the animations
            card.style.animationDelay = `${index * 0.1}s`;
            
            // Add hover effects
            card.addEventListener('mouseenter', () => {
                card.style.transform = 'translateY(-3px) scale(1.02)';
                card.style.boxShadow = '0 8px 25px rgba(255, 140, 0, 0.4)';
                card.style.borderColor = '#00ff88';
                
                // Add scanning line
                this.addScanningLine(card);
            });
            
            card.addEventListener('mouseleave', () => {
                card.style.transform = 'translateY(0) scale(1)';
                card.style.boxShadow = '0 2px 8px rgba(0,0,0,0.3)';
                card.style.borderColor = '#ff8c00';
                
                // Remove scanning line
                const scanLine = card.querySelector('.hover-scan-line');
                if (scanLine) scanLine.remove();
            });
            
            // Add data stream effect to stats
            const statElements = card.querySelectorAll('.stat-value, .player-price, .player-points');
            statElements.forEach(stat => {
                stat.classList.add('swos-data-stream');
            });
        });
    }
    
    addScanningLine(element) {
        const scanLine = document.createElement('div');
        scanLine.className = 'hover-scan-line';
        scanLine.style.cssText = `
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 2px;
            background: linear-gradient(90deg, transparent, #00ff88, transparent);
            animation: scanner-line 1s infinite;
            z-index: 10;
        `;
        element.style.position = 'relative';
        element.appendChild(scanLine);
    }
    
    addScannerOverlays() {
        // Add scanner overlays to tables and data views
        const tables = document.querySelectorAll('table, .data-grid, .player-grid');
        
        tables.forEach(table => {
            if (!table.querySelector('.scanner-overlay')) {
                const scanner = document.createElement('div');
                scanner.className = 'scanner-overlay';
                scanner.style.cssText = `
                    position: absolute;
                    top: 0;
                    left: 0;
                    right: 0;
                    height: 2px;
                    background: linear-gradient(90deg, transparent, #00ff88, #ffd700, transparent);
                    animation: scanner-line 6s infinite;
                    pointer-events: none;
                    z-index: 5;
                `;
                table.style.position = 'relative';
                table.appendChild(scanner);
            }
        });
    }
    
    createHolographicText() {
        // Apply holographic effect to headers and important text
        const headers = document.querySelectorAll('h1, h2, h3, .player-name, .section-title');
        
        headers.forEach(header => {
            header.classList.add('retro-glow');
            header.style.fontFamily = '"Courier New", monospace';
            header.style.fontWeight = 'bold';
            header.style.textTransform = 'uppercase';
            header.style.letterSpacing = '1px';
        });
    }
    
    addPulsingEffects() {
        // Add pulsing to important stats and buttons
        const importantElements = document.querySelectorAll('.btn-primary, .search-btn, .draft-btn, .important-stat');
        
        importantElements.forEach(element => {
            element.addEventListener('mouseenter', () => {
                element.style.animation = 'retro-glow 0.5s infinite';
            });
            
            element.addEventListener('mouseleave', () => {
                element.style.animation = '';
            });
        });
    }
    
    initializeArcadeUI() {
        // Transform any remaining white/light elements
        const lightElements = document.querySelectorAll('.bg-white, .light-bg, .table-light');
        
        lightElements.forEach(element => {
            element.style.background = 'linear-gradient(135deg, #1a1f2e 0%, #0a0f1c 100%)';
            element.style.color = '#e8e8e8';
            element.style.border = '1px solid #ff8c0066';
        });
        
        // Enhance form inputs
        const inputs = document.querySelectorAll('input, select, textarea');
        inputs.forEach(input => {
            input.style.background = '#0a0f1c';
            input.style.color = '#e8e8e8';
            input.style.border = '2px solid #ff8c00';
            input.style.borderRadius = '4px';
            input.style.padding = '8px';
            
            input.addEventListener('focus', () => {
                input.style.borderColor = '#00ff88';
                input.style.boxShadow = '0 0 10px #00ff8866';
            });
            
            input.addEventListener('blur', () => {
                input.style.borderColor = '#ff8c00';
                input.style.boxShadow = 'none';
            });
        });
    }
    
    // Add Football Manager style data visualization
    enhanceDataTables() {
        const tables = document.querySelectorAll('table');
        
        tables.forEach(table => {
            table.style.background = '#1a1f2e';
            table.style.border = '2px solid #ff8c00';
            table.style.borderRadius = '6px';
            table.style.overflow = 'hidden';
            
            // Style headers
            const headers = table.querySelectorAll('th');
            headers.forEach(header => {
                header.style.background = 'linear-gradient(180deg, #ff8c00 0%, #cc6600 100%)';
                header.style.color = 'white';
                header.style.padding = '12px 8px';
                header.style.textTransform = 'uppercase';
                header.style.fontSize = '11px';
                header.style.fontWeight = 'bold';
                header.style.letterSpacing = '1px';
            });
            
            // Style cells
            const cells = table.querySelectorAll('td');
            cells.forEach((cell, index) => {
                cell.style.padding = '10px 8px';
                cell.style.borderBottom = '1px solid #ff8c0033';
                cell.style.color = '#e8e8e8';
                
                // Alternate row colors
                const row = cell.parentElement;
                const rowIndex = Array.from(row.parentElement.children).indexOf(row);
                if (rowIndex % 2 === 0) {
                    cell.style.background = '#0a0f1c33';
                }
            });
        });
    }
    
    // Create status indicators
    addStatusIndicators() {
        const statusElements = document.querySelectorAll('.player-status, .injury-status, .availability');
        
        statusElements.forEach(element => {
            const status = element.textContent.toLowerCase();
            
            if (status.includes('available') || status.includes('fit')) {
                element.style.color = '#00ff88';
                element.style.animation = 'data-stream 2s infinite';
            } else if (status.includes('injured') || status.includes('doubt')) {
                element.style.color = '#ff4444';
                element.style.animation = 'retro-glow 1s infinite';
            } else if (status.includes('suspended')) {
                element.style.color = '#ffd700';
                element.style.animation = 'retro-glow 2s infinite';
            }
        });
    }
}

// Initialize enhanced effects when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    const swosEffects = new SWOSEnhancedEffects();
    
    // Continue enhancing elements as they're added
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.addedNodes.length) {
                swosEffects.enhanceDataTables();
                swosEffects.addStatusIndicators();
            }
        });
    });
    
    observer.observe(document.body, { childList: true, subtree: true });
    
    // Apply effects to existing elements
    setTimeout(() => {
        swosEffects.enhanceDataTables();
        swosEffects.addStatusIndicators();
    }, 100);
});

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = SWOSEnhancedEffects;
}