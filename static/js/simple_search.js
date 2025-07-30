// Simple search functionality for child-friendly interface
document.addEventListener('DOMContentLoaded', function() {
    
    // Simple position filtering
    const filterButtons = document.querySelectorAll('.swos-filter-btn');
    const positionFilter = document.getElementById('position-filter');
    const players = document.querySelectorAll('.swos-search-player');
    
    filterButtons.forEach(button => {
        button.addEventListener('click', function() {
            // Remove active class from all buttons
            filterButtons.forEach(btn => {
                btn.classList.remove('swos-filter-active');
                btn.style.background = '#ff8c00';
                btn.style.borderColor = '#ffd700';
            });
            
            // Add active class to clicked button
            this.classList.add('swos-filter-active');
            this.style.background = '#00cc66';
            this.style.borderColor = '#00ff88';
            
            // Get position to filter
            const position = this.getAttribute('data-position');
            
            // Show/hide players based on position
            players.forEach(player => {
                const playerPosition = player.getAttribute('data-position');
                if (position === '' || playerPosition === position) {
                    player.style.display = 'flex';
                } else {
                    player.style.display = 'none';
                }
            });
            
            // Play sound effect
            if (window.swosSound) {
                swosSound.playConfirm();
            }
        });
        
        // Add hover effects
        button.addEventListener('mouseenter', function() {
            if (!this.classList.contains('swos-filter-active')) {
                this.style.background = '#ffaa20';
            }
            
            if (window.swosSound) {
                swosSound.playNav();
            }
        });
        
        button.addEventListener('mouseleave', function() {
            if (!this.classList.contains('swos-filter-active')) {
                this.style.background = '#ff8c00';
            }
        });
    });
    
    // Simple search functionality
    const searchInput = document.querySelector('input[name="q"]');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            const searchTerm = this.value.toLowerCase();
            
            players.forEach(player => {
                const playerName = player.querySelector('div[style*="font-weight: bold"]').textContent.toLowerCase();
                const teamName = player.querySelector('div[style*="opacity: 0.9"]').textContent.toLowerCase();
                
                if (playerName.includes(searchTerm) || teamName.includes(searchTerm)) {
                    player.style.display = 'flex';
                } else {
                    player.style.display = 'none';
                }
            });
        });
        
        // Clear search on escape key
        searchInput.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                this.value = '';
                players.forEach(player => {
                    player.style.display = 'flex';
                });
            }
        });
    }
    
    // Simple player card hover effects
    players.forEach(player => {
        player.addEventListener('mouseenter', function() {
            this.style.transform = 'scale(1.02)';
            this.style.borderColor = '#00ff88';
            this.style.boxShadow = '0 4px 12px rgba(0, 255, 136, 0.3)';
            
            if (window.swosSound) {
                swosSound.playSweep(400, 600, 100);
            }
        });
        
        player.addEventListener('mouseleave', function() {
            this.style.transform = 'scale(1)';
            this.style.borderColor = '#fff';
            this.style.boxShadow = 'none';
        });
    });
    
    console.log('Simple search interface loaded - child-friendly navigation active');
});

// Global functions for player profile - must be outside DOMContentLoaded
function showPlayerProfile(playerId) {
    console.log('Showing player profile for ID:', playerId);
    fetch(`/api/player/${playerId}`)
        .then(response => response.json())
        .then(data => {
            console.log('Player data received:', data);
            // Update simple profile modal
            document.getElementById('profile-player-name').textContent = data.name || 'Unknown Player';
            document.getElementById('profile-player-team').textContent = data.team?.name || 'Unknown Team';
            document.getElementById('profile-position').textContent = data.position || '-';
            document.getElementById('profile-price').textContent = data.price ? `£${data.price}M` : '-';
            document.getElementById('profile-goals').textContent = data.goals_scored || '0';
            document.getElementById('profile-assists').textContent = data.assists || '0';
            
            // Show modal
            document.getElementById('player-profile-modal').style.display = 'block';
            
            // Play sound effect
            if (window.swosSound) {
                swosSound.playConfirm();
            }
        })
        .catch(error => {
            console.error('Error loading player profile:', error);
            alert('Could not load player profile');
        });
}

function closePlayerProfile() {
    document.getElementById('player-profile-modal').style.display = 'none';
    
    if (window.swosSound) {
        swosSound.playBeep(600, 100, 0.3);
    }
}

// Make functions globally available
window.showPlayerProfile = showPlayerProfile;
window.closePlayerProfile = closePlayerProfile;