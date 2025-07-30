
// SWOS 96/97 Sound Effects System
class SWOSSoundSystem {
    constructor() {
        this.audioContext = null;
        this.isEnabled = true;
        this.init();
    }
    
    init() {
        try {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        } catch (e) {
            console.log('Audio not supported, sound effects disabled');
            this.isEnabled = false;
        }
    }
    
    // Classic SWOS beep sound
    playBeep(frequency = 800, duration = 100, volume = 0.3) {
        if (!this.isEnabled) return;
        
        const oscillator = this.audioContext.createOscillator();
        const gainNode = this.audioContext.createGain();
        
        oscillator.connect(gainNode);
        gainNode.connect(this.audioContext.destination);
        
        oscillator.frequency.value = frequency;
        oscillator.type = 'square';
        
        gainNode.gain.setValueAtTime(volume, this.audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + duration / 1000);
        
        oscillator.start(this.audioContext.currentTime);
        oscillator.stop(this.audioContext.currentTime + duration / 1000);
    }
    
    // Sweep sound for hover effects
    playSweep(startFreq = 800, endFreq = 600, duration = 200) {
        if (!this.isEnabled) return;
        
        const oscillator = this.audioContext.createOscillator();
        const gainNode = this.audioContext.createGain();
        
        oscillator.connect(gainNode);
        gainNode.connect(this.audioContext.destination);
        
        oscillator.frequency.setValueAtTime(startFreq, this.audioContext.currentTime);
        oscillator.frequency.exponentialRampToValueAtTime(endFreq, this.audioContext.currentTime + duration / 1000);
        oscillator.type = 'sawtooth';
        
        gainNode.gain.setValueAtTime(0.2, this.audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + duration / 1000);
        
        oscillator.start(this.audioContext.currentTime);
        oscillator.stop(this.audioContext.currentTime + duration / 1000);
    }
    
    // Selection confirm sound
    playConfirm() {
        this.playBeep(1200, 80, 0.4);
        setTimeout(() => this.playBeep(1600, 60, 0.3), 90);
    }
    
    // Error/warning sound
    playError() {
        this.playBeep(300, 300, 0.5);
    }
    
    // Menu navigation sound
    playNav() {
        this.playSweep(600, 800, 150);
    }
}

// Initialize sound system
const swosSound = new SWOSSoundSystem();

// Add sound effects to all interactive elements
document.addEventListener('DOMContentLoaded', function() {
    // Button hover effects
    document.querySelectorAll('button, .swos-button, .btn').forEach(button => {
        button.addEventListener('mouseenter', () => swosSound.playNav());
        button.addEventListener('click', () => swosSound.playConfirm());
    });
    
    // Player card interactions
    document.querySelectorAll('.player-card').forEach(card => {
        card.addEventListener('mouseenter', () => swosSound.playSweep(400, 600, 100));
    });
    
    // Tab switching sounds
    document.querySelectorAll('.profile-tab').forEach(tab => {
        tab.addEventListener('click', () => swosSound.playBeep(1000, 120, 0.3));
    });
    
    // Search input focus
    document.querySelectorAll('input[type="text"], input[type="search"]').forEach(input => {
        input.addEventListener('focus', () => swosSound.playBeep(800, 80, 0.2));
    });
    
    // Modal open/close
    const modals = document.querySelectorAll('.modal, .player-profile-modal');
    modals.forEach(modal => {
        const observer = new MutationObserver(mutations => {
            mutations.forEach(mutation => {
                if (mutation.type === 'attributes' && mutation.attributeName === 'style') {
                    const display = modal.style.display;
                    if (display === 'block') {
                        swosSound.playConfirm();
                    }
                }
            });
        });
        observer.observe(modal, { attributes: true });
    });
});

// Add scanning line effect to tables
function addScanningEffect() {
    const tables = document.querySelectorAll('.fm-data-table, table');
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
                background: linear-gradient(90deg, transparent, #00ff88, transparent);
                animation: scanner-line 4s infinite;
                pointer-events: none;
                z-index: 10;
            `;
            table.style.position = 'relative';
            table.appendChild(scanner);
        }
    });
}

// Initialize scanning effects
document.addEventListener('DOMContentLoaded', addScanningEffect);

// Holographic text effect for important elements
function addHolographicEffect() {
    const importantTexts = document.querySelectorAll('h1, h2, .player-name, .important');
    importantTexts.forEach(element => {
        element.style.animation = 'hologram 3s infinite';
    });
}

document.addEventListener('DOMContentLoaded', addHolographicEffect);
