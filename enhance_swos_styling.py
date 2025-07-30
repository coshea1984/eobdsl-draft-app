#!/usr/bin/env python3
"""
Overnight enhancement project - Transform to full SWOS 96/97 arcade experience
- Remove all white/Excel elements
- Add strobing effects, animations, SFX
- Create authentic retro Football Manager data views
- Download player photos
"""

import requests
import os
import logging
from urllib.parse import quote
import json

logging.basicConfig(level=logging.INFO)

# Enhanced SWOS color palette
SWOS_COLORS = {
    'primary_bg': '#0a0f1c',  # Deep space blue
    'secondary_bg': '#1a1f2e', # Lighter space blue
    'accent_orange': '#ff8c00', # SWOS signature orange
    'accent_yellow': '#ffd700', # Golden yellow
    'accent_red': '#ff4444',   # Alert red
    'text_light': '#e8e8e8',   # Light text
    'text_dim': '#888888',     # Dimmed text
    'border_active': '#00ff88', # Active green
    'shadow_color': 'rgba(0,0,0,0.8)', # Deep shadows
}

def create_swos_arcade_css():
    """Generate enhanced SWOS arcade CSS with animations and effects"""
    
    css_content = f"""
/* SWOS 96/97 ARCADE EXPERIENCE - ENHANCED */

/* Strobing title animation */
@keyframes swos-strobe {{
    0%, 100% {{ text-shadow: 0 0 5px {SWOS_COLORS['accent_orange']}, 0 0 10px {SWOS_COLORS['accent_orange']}, 0 0 15px {SWOS_COLORS['accent_orange']}; }}
    50% {{ text-shadow: 0 0 20px {SWOS_COLORS['accent_yellow']}, 0 0 30px {SWOS_COLORS['accent_yellow']}, 0 0 40px {SWOS_COLORS['accent_yellow']}; }}
}}

/* Pulsing glow for active elements */
@keyframes swos-pulse {{
    0%, 100% {{ box-shadow: 0 0 5px {SWOS_COLORS['accent_orange']}; }}
    50% {{ box-shadow: 0 0 15px {SWOS_COLORS['accent_yellow']}, 0 0 25px {SWOS_COLORS['accent_yellow']}; }}
}}

/* Scanner line effect */
@keyframes scanner-line {{
    0% {{ transform: translateY(-100%); opacity: 0; }}
    50% {{ opacity: 1; }}
    100% {{ transform: translateY(400%); opacity: 0; }}
}}

/* Holographic text effect */
@keyframes hologram {{
    0%, 100% {{ color: {SWOS_COLORS['text_light']}; text-shadow: 0 0 3px {SWOS_COLORS['accent_orange']}; }}
    25% {{ color: {SWOS_COLORS['accent_yellow']}; text-shadow: 0 0 8px {SWOS_COLORS['accent_yellow']}; }}
    50% {{ color: {SWOS_COLORS['accent_orange']}; text-shadow: 0 0 12px {SWOS_COLORS['accent_orange']}; }}
    75% {{ color: {SWOS_COLORS['border_active']}; text-shadow: 0 0 6px {SWOS_COLORS['border_active']}; }}
}}

/* Global body - eliminate ALL white */
body {{
    background: linear-gradient(135deg, {SWOS_COLORS['primary_bg']} 0%, {SWOS_COLORS['secondary_bg']} 50%, #000814 100%);
    color: {SWOS_COLORS['text_light']};
    font-family: 'Courier New', 'Monaco', monospace;
    min-height: 100vh;
    margin: 0;
    padding: 0;
    overflow-x: hidden;
}}

/* Main header with strobing effect */
.main-header {{
    background: linear-gradient(90deg, {SWOS_COLORS['primary_bg']} 0%, {SWOS_COLORS['secondary_bg']} 50%, {SWOS_COLORS['primary_bg']} 100%);
    border-bottom: 3px solid {SWOS_COLORS['accent_orange']};
    padding: 15px 0;
    position: relative;
    overflow: hidden;
}}

.main-header::before {{
    content: '';
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 100%;
    background: linear-gradient(90deg, transparent, {SWOS_COLORS['accent_orange']}33, transparent);
    animation: scanner-line 3s infinite;
}}

.main-header h1 {{
    color: {SWOS_COLORS['accent_orange']};
    font-size: 2.5em;
    font-weight: bold;
    text-align: center;
    margin: 0;
    animation: swos-strobe 2s infinite;
    text-transform: uppercase;
    letter-spacing: 3px;
}}

/* Enhanced player cards with holographic effects */
.player-card {{
    background: linear-gradient(145deg, {SWOS_COLORS['secondary_bg']} 0%, {SWOS_COLORS['primary_bg']} 100%);
    border: 2px solid {SWOS_COLORS['accent_orange']};
    border-radius: 8px;
    padding: 15px;
    margin: 10px 0;
    position: relative;
    overflow: hidden;
    transition: all 0.3s ease;
}}

.player-card::before {{
    content: '';
    position: absolute;
    top: -2px;
    left: -100%;
    width: 100%;
    height: 2px;
    background: {SWOS_COLORS['border_active']};
    animation: scanner-line 4s infinite;
}}

.player-card:hover {{
    animation: swos-pulse 1s infinite;
    transform: translateY(-2px);
    border-color: {SWOS_COLORS['border_active']};
}}

.player-name {{
    color: {SWOS_COLORS['accent_yellow']};
    font-weight: bold;
    font-size: 1.2em;
    animation: hologram 3s infinite;
}}

.player-stats {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: 10px;
    margin-top: 10px;
}}

.stat-item {{
    background: linear-gradient(45deg, {SWOS_COLORS['primary_bg']}cc, {SWOS_COLORS['secondary_bg']}cc);
    border: 1px solid {SWOS_COLORS['accent_orange']}66;
    border-radius: 4px;
    padding: 8px;
    text-align: center;
}}

.stat-label {{
    color: {SWOS_COLORS['text_dim']};
    font-size: 0.8em;
    text-transform: uppercase;
}}

.stat-value {{
    color: {SWOS_COLORS['accent_yellow']};
    font-weight: bold;
    font-size: 1.1em;
}}

/* Football Manager style data tables */
.fm-data-table {{
    width: 100%;
    border-collapse: collapse;
    background: {SWOS_COLORS['secondary_bg']};
    border: 2px solid {SWOS_COLORS['accent_orange']};
    margin: 20px 0;
}}

.fm-data-table th {{
    background: linear-gradient(180deg, {SWOS_COLORS['accent_orange']} 0%, #cc6600 100%);
    color: white;
    padding: 12px 8px;
    text-align: left;
    font-weight: bold;
    text-transform: uppercase;
    font-size: 0.9em;
    border-bottom: 2px solid {SWOS_COLORS['primary_bg']};
}}

.fm-data-table td {{
    padding: 10px 8px;
    border-bottom: 1px solid {SWOS_COLORS['primary_bg']};
    color: {SWOS_COLORS['text_light']};
}}

.fm-data-table tr:nth-child(even) {{
    background: {SWOS_COLORS['primary_bg']}33;
}}

.fm-data-table tr:hover {{
    background: {SWOS_COLORS['accent_orange']}22;
    color: white;
}}

/* Enhanced buttons with arcade feel */
.swos-button {{
    background: linear-gradient(145deg, {SWOS_COLORS['accent_orange']} 0%, #cc6600 100%);
    border: 2px solid {SWOS_COLORS['accent_yellow']};
    color: white;
    padding: 12px 24px;
    font-family: 'Courier New', monospace;
    font-weight: bold;
    text-transform: uppercase;
    cursor: pointer;
    transition: all 0.2s ease;
    position: relative;
    overflow: hidden;
}}

.swos-button::before {{
    content: '';
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 100%;
    background: linear-gradient(90deg, transparent, white33, transparent);
    transition: left 0.5s;
}}

.swos-button:hover::before {{
    left: 100%;
}}

.swos-button:hover {{
    animation: swos-pulse 0.5s;
    transform: scale(1.05);
    box-shadow: 0 0 15px {SWOS_COLORS['accent_orange']};
}}

.swos-button:active {{
    transform: scale(0.95);
    box-shadow: inset 0 0 10px rgba(0,0,0,0.5);
}}

/* Player profile modal - enhanced */
.player-profile-modal {{
    background: radial-gradient(circle at center, {SWOS_COLORS['secondary_bg']} 0%, {SWOS_COLORS['primary_bg']} 100%);
    border: 3px solid {SWOS_COLORS['accent_orange']};
    border-radius: 12px;
    box-shadow: 0 0 50px {SWOS_COLORS['shadow_color']}, 0 0 100px {SWOS_COLORS['accent_orange']}33;
    position: relative;
    overflow: hidden;
}}

.player-profile-modal::before {{
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: linear-gradient(90deg, {SWOS_COLORS['border_active']}, {SWOS_COLORS['accent_yellow']}, {SWOS_COLORS['border_active']});
    animation: scanner-line 2s infinite;
}}

/* Player photo styling */
.player-photo {{
    width: 120px;
    height: 120px;
    border-radius: 50%;
    border: 3px solid {SWOS_COLORS['accent_orange']};
    object-fit: cover;
    filter: sepia(20%) saturate(120%) contrast(110%);
    transition: all 0.3s ease;
}}

.player-photo:hover {{
    filter: sepia(0%) saturate(150%) contrast(120%);
    box-shadow: 0 0 20px {SWOS_COLORS['accent_orange']};
    animation: swos-pulse 1s infinite;
}}

/* Navigation with cyber effects */
.cyber-nav {{
    background: linear-gradient(90deg, {SWOS_COLORS['primary_bg']} 0%, {SWOS_COLORS['secondary_bg']} 50%, {SWOS_COLORS['primary_bg']} 100%);
    border-top: 2px solid {SWOS_COLORS['accent_orange']};
    border-bottom: 2px solid {SWOS_COLORS['accent_orange']};
    padding: 0;
    position: relative;
}}

.cyber-nav-item {{
    display: inline-block;
    padding: 15px 25px;
    color: {SWOS_COLORS['text_light']};
    text-decoration: none;
    text-transform: uppercase;
    font-weight: bold;
    border-right: 1px solid {SWOS_COLORS['accent_orange']}66;
    transition: all 0.3s ease;
    position: relative;
}}

.cyber-nav-item::before {{
    content: '';
    position: absolute;
    bottom: 0;
    left: 0;
    width: 0;
    height: 3px;
    background: {SWOS_COLORS['border_active']};
    transition: width 0.3s ease;
}}

.cyber-nav-item:hover::before {{
    width: 100%;
}}

.cyber-nav-item:hover {{
    background: {SWOS_COLORS['accent_orange']}22;
    color: {SWOS_COLORS['accent_yellow']};
    text-shadow: 0 0 8px {SWOS_COLORS['accent_yellow']};
}}

/* Loading spinner with SWOS style */
.swos-spinner {{
    width: 60px;
    height: 60px;
    border: 4px solid {SWOS_COLORS['secondary_bg']};
    border-top: 4px solid {SWOS_COLORS['accent_orange']};
    border-right: 4px solid {SWOS_COLORS['accent_yellow']};
    border-radius: 50%;
    animation: spin 1s linear infinite, swos-pulse 2s infinite;
}}

@keyframes spin {{
    0% {{ transform: rotate(0deg); }}
    100% {{ transform: rotate(360deg); }}
}}

/* Remove any remaining white backgrounds */
input, select, textarea, button {{
    background: {SWOS_COLORS['secondary_bg']} !important;
    color: {SWOS_COLORS['text_light']} !important;
    border: 1px solid {SWOS_COLORS['accent_orange']} !important;
}}

/* Search and filter controls */
.search-controls {{
    background: linear-gradient(135deg, {SWOS_COLORS['secondary_bg']} 0%, {SWOS_COLORS['primary_bg']} 100%);
    border: 2px solid {SWOS_COLORS['accent_orange']};
    border-radius: 8px;
    padding: 20px;
    margin: 20px 0;
}}

.search-input {{
    background: {SWOS_COLORS['primary_bg']} !important;
    border: 2px solid {SWOS_COLORS['accent_orange']} !important;
    color: {SWOS_COLORS['text_light']} !important;
    padding: 12px;
    border-radius: 6px;
    font-family: 'Courier New', monospace;
    width: 100%;
    transition: all 0.3s ease;
}}

.search-input:focus {{
    border-color: {SWOS_COLORS['border_active']} !important;
    box-shadow: 0 0 10px {SWOS_COLORS['border_active']}66;
    outline: none;
}}

/* Status indicators */
.status-online {{
    color: {SWOS_COLORS['border_active']};
    animation: hologram 2s infinite;
}}

.status-injured {{
    color: {SWOS_COLORS['accent_red']};
    animation: swos-pulse 1s infinite;
}}

.status-available {{
    color: {SWOS_COLORS['accent_yellow']};
}}

/* Ensure no white elements remain */
* {{
    background-color: transparent;
}}

html, body, div, span, p, h1, h2, h3, h4, h5, h6 {{
    background-color: transparent !important;
}}

/* Override any remaining white backgrounds */
.white-bg, .bg-white, .light-bg {{
    background: {SWOS_COLORS['secondary_bg']} !important;
    color: {SWOS_COLORS['text_light']} !important;
}}
"""
    
    return css_content

def create_player_photo_downloader():
    """Create script to download player photos from public sources"""
    
    downloader_script = '''
#!/usr/bin/env python3
"""
Download player photos for enhanced profiles
Uses free sources: Wikimedia, official team sites, etc.
"""

import requests
import os
from urllib.parse import quote
import json
import time

def download_player_photo(player_name, team_name):
    """Download player photo from Wikimedia Commons"""
    try:
        # Create photos directory
        os.makedirs('static/player_photos', exist_ok=True)
        
        # Search Wikimedia Commons API
        search_url = f"https://commons.wikimedia.org/w/api.php"
        params = {
            'action': 'query',
            'format': 'json',
            'list': 'search',
            'srsearch': f'"{player_name}" footballer {team_name}',
            'srnamespace': 6,  # File namespace
            'srlimit': 5
        }
        
        response = requests.get(search_url, params=params)
        data = response.json()
        
        if 'query' in data and 'search' in data['query'] and data['query']['search']:
            # Get first result
            file_title = data['query']['search'][0]['title']
            
            # Get file info
            info_params = {
                'action': 'query',
                'format': 'json',
                'titles': file_title,
                'prop': 'imageinfo',
                'iiprop': 'url'
            }
            
            info_response = requests.get(search_url, params=info_params)
            info_data = info_response.json()
            
            pages = info_data['query']['pages']
            for page_id in pages:
                if 'imageinfo' in pages[page_id]:
                    image_url = pages[page_id]['imageinfo'][0]['url']
                    
                    # Download image
                    img_response = requests.get(image_url)
                    if img_response.status_code == 200:
                        filename = f"static/player_photos/{player_name.replace(' ', '_')}.jpg"
                        with open(filename, 'wb') as f:
                            f.write(img_response.content)
                        print(f"Downloaded photo for {player_name}")
                        return filename
                        
        time.sleep(0.5)  # Rate limiting
        return None
        
    except Exception as e:
        print(f"Error downloading photo for {player_name}: {e}")
        return None

# List of top players to download photos for
TOP_PLAYERS = [
    ("Mohamed Salah", "Liverpool"),
    ("Erling Haaland", "Man City"), 
    ("Cole Palmer", "Chelsea"),
    ("Bruno Borges Fernandes", "Man Utd"),
    ("Bukayo Saka", "Arsenal"),
    ("Son Heung-min", "Spurs"),
    ("Kevin De Bruyne", "Man City"),
    ("Virgil van Dijk", "Liverpool"),
    ("Harry Kane", "England"),
    ("Phil Foden", "Man City"),
    ("Alexander Isak", "Newcastle"),
    ("Martin Ødegaard", "Arsenal"),
    ("Darwin Núñez", "Liverpool"),
    ("Marcus Rashford", "Man Utd"),
    ("Ollie Watkins", "Aston Villa"),
    ("Jarrod Bowen", "West Ham"),
    ("Dominic Solanke", "Bournemouth"),
    ("Ivan Toney", "Brentford"),
    ("Luis Díaz", "Liverpool"),
    ("Anthony Gordon", "Newcastle")
]

if __name__ == '__main__':
    print("Starting player photo downloads...")
    for player, team in TOP_PLAYERS:
        download_player_photo(player, team)
        time.sleep(1)  # Rate limiting
    print("Photo download complete!")
'''
    
    return downloader_script

def create_sound_effects_js():
    """Generate JavaScript for SWOS-style sound effects"""
    
    js_content = '''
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
'''
    
    return js_content

if __name__ == '__main__':
    logging.info("Starting comprehensive SWOS arcade enhancement...")
    
    # Generate enhanced CSS
    css_content = create_swos_arcade_css()
    with open('static/css/swos_arcade.css', 'w') as f:
        f.write(css_content)
    logging.info("Created enhanced SWOS arcade CSS")
    
    # Generate sound effects JS
    js_content = create_sound_effects_js()
    with open('static/js/swos_sounds.js', 'w') as f:
        f.write(js_content)
    logging.info("Created SWOS sound effects system")
    
    # Generate photo downloader
    downloader_content = create_player_photo_downloader()
    with open('download_player_photos.py', 'w') as f:
        f.write(downloader_content)
    logging.info("Created player photo downloader")
    
    logging.info("SWOS arcade enhancement files created successfully!")