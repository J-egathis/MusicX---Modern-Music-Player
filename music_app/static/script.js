// static/script.js - Frontend Application
// Global State
let currentUser = null;
let currentSong = null;
let audioElement = null;
let allSongs = [];
let favorites = [];
let playlists = [];

// Check Auth Status
function checkAuth() {
    const token = localStorage.getItem('session');
    if (token) {
        try {
            const user = JSON.parse(token);
            currentUser = user;
            updateUIForLoggedInUser();
        } catch(e) {
            console.error('Invalid session');
        }
    }
}

// Update UI based on login status
function updateUIForLoggedInUser() {
    const authLinks = document.querySelectorAll('.auth-link-item');
    const dashboardLink = document.querySelector('.dashboard-link');
    
    if (currentUser) {
        authLinks.forEach(link => {
            if (link.textContent === 'Login') link.style.display = 'none';
            if (link.textContent === 'Signup') link.style.display = 'none';
        });
        if (dashboardLink) dashboardLink.style.display = 'block';
        
        // Load user data
        loadFavorites();
        loadPlaylists();
    }
}

// API Calls
async function apiCall(endpoint, method = 'GET', data = null) {
    const options = {
        method,
        headers: {
            'Content-Type': 'application/json',
        },
        credentials: 'same-origin'
    };
    
    if (data) {
        options.body = JSON.stringify(data);
    }
    
    try {
        const response = await fetch(endpoint, options);
        const result = await response.json();
        
        if (!response.ok) {
            throw new Error(result.error || 'Something went wrong');
        }
        
        return result;
    } catch (error) {
        console.error('API Error:', error);
        showNotification(error.message, 'error');
        throw error;
    }
}

// Show Notification
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 80px;
        right: 20px;
        padding: 12px 24px;
        background: ${type === 'error' ? '#ff0066' : '#21d4fd'};
        color: white;
        border-radius: 10px;
        z-index: 2000;
        animation: slideIn 0.3s ease;
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

// Load Songs
async function loadSongs() {
    try {
        const songs = await apiCall('/api/songs');
        allSongs = songs;
        renderSongs(songs);
    } catch (error) {
        console.error('Failed to load songs:', error);
    }
}

// Render Songs Grid
function renderSongs(songs) {
    const container = document.getElementById('songsGrid');
    if (!container) return;
    
    container.innerHTML = songs.map(song => `
        <div class="music-card" data-song-id="${song.id}">
            <div class="card-image-placeholder">
                🎵
            </div>
            <div class="card-title">${escapeHtml(song.title)}</div>
            <div class="card-artist">${escapeHtml(song.artist)}</div>
            <div class="card-actions">
                <button class="play-btn" onclick="playSong(${song.id})">▶ Play</button>
                <button class="like-btn ${favorites.some(f => f.id === song.id) ? 'active' : ''}" 
                        onclick="toggleFavorite(${song.id})">
                    ❤
                </button>
            </div>
        </div>
    `).join('');
}

// Play Song
function playSong(songId) {
    const song = allSongs.find(s => s.id === songId);
    if (!song) return;
    
    currentSong = song;
    
    if (!audioElement) {
        audioElement = new Audio();
        setupAudioListeners();
    }
    
    // For demo, using placeholder audio URL
    audioElement.src = song.file_url || 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3';
    audioElement.play();
    
    updateNowPlaying(song);
    
    // Record recently played
    if (currentUser) {
        apiCall('/api/recent', 'POST', { song_id: songId }).catch(console.error);
    }
}

// Setup Audio Player Listeners
function setupAudioListeners() {
    const progressBar = document.getElementById('progressBar');
    const progressFilled = document.getElementById('progressFilled');
    const currentTimeEl = document.getElementById('currentTime');
    const durationEl = document.getElementById('duration');
    
    audioElement.addEventListener('timeupdate', () => {
        if (progressFilled && audioElement.duration) {
            const percent = (audioElement.currentTime / audioElement.duration) * 100;
            progressFilled.style.width = percent + '%';
        }
        if (currentTimeEl) {
            currentTimeEl.textContent = formatTime(audioElement.currentTime);
        }
    });
    
    audioElement.addEventListener('loadedmetadata', () => {
        if (durationEl) {
            durationEl.textContent = formatTime(audioElement.duration);
        }
    });
    
    if (progressBar) {
        progressBar.addEventListener('click', (e) => {
            const rect = progressBar.getBoundingClientRect();
            const percent = (e.clientX - rect.left) / rect.width;
            audioElement.currentTime = percent * audioElement.duration;
        });
    }
}

// Update Now Playing Display
function updateNowPlaying(song) {
    const nowPlayingTitle = document.getElementById('nowPlayingTitle');
    const nowPlayingArtist = document.getElementById('nowPlayingArtist');
    
    if (nowPlayingTitle) nowPlayingTitle.textContent = song.title;
    if (nowPlayingArtist) nowPlayingArtist.textContent = song.artist;
}

// Toggle Favorite
async function toggleFavorite(songId) {
    if (!currentUser) {
        showNotification('Please login to add favorites', 'error');
        return;
    }
    
    const isFavorited = favorites.some(f => f.id === songId);
    
    try {
        if (isFavorited) {
            await apiCall(`/api/favorite/${songId}`, 'DELETE');
            favorites = favorites.filter(f => f.id !== songId);
            showNotification('Removed from favorites');
        } else {
            await apiCall('/api/favorite', 'POST', { song_id: songId });
            const song = allSongs.find(s => s.id === songId);
            if (song) favorites.push(song);
            showNotification('Added to favorites');
        }
        renderSongs(allSongs);
        updateFavoritesUI();
    } catch (error) {
        console.error('Failed to toggle favorite:', error);
    }
}

// Load Favorites
async function loadFavorites() {
    if (!currentUser) return;
    try {
        favorites = await apiCall('/api/favorite');
        updateFavoritesUI();
    } catch (error) {
        console.error('Failed to load favorites:', error);
    }
}

// Update Favorites UI
function updateFavoritesUI() {
    const favoritesContainer = document.getElementById('favoritesList');
    if (!favoritesContainer) return;
    
    favoritesContainer.innerHTML = favorites.map(song => `
        <div class="playlist-item">
            <span>${escapeHtml(song.title)} - ${escapeHtml(song.artist)}</span>
            <button onclick="playSong(${song.id})" class="play-btn-small">▶</button>
        </div>
    `).join('');
    
    if (favorites.length === 0) {
        favoritesContainer.innerHTML = '<p>No favorites yet. ❤️ some songs!</p>';
    }
}

// Create Playlist
async function createPlaylist() {
    const name = prompt('Enter playlist name:');
    if (!name) return;
    
    try {
        await apiCall('/api/playlist', 'POST', { name });
        showNotification('Playlist created!');
        loadPlaylists();
    } catch (error) {
        console.error('Failed to create playlist:', error);
    }
}

// Load Playlists
async function loadPlaylists() {
    if (!currentUser) return;
    try {
        playlists = await apiCall('/api/playlist');
        updatePlaylistsUI();
    } catch (error) {
        console.error('Failed to load playlists:', error);
    }
}

// Update Playlists UI
function updatePlaylistsUI() {
    const playlistsContainer = document.getElementById('playlistsList');
    if (!playlistsContainer) return;
    
    playlistsContainer.innerHTML = playlists.map(playlist => `
        <div class="playlist-item">
            <strong>📁 ${escapeHtml(playlist.name)}</strong>
            <span>${playlist.songs.length} songs</span>
        </div>
    `).join('');
    
    if (playlists.length === 0) {
        playlistsContainer.innerHTML = '<p>No playlists yet. Create one!</p>';
    }
}

// Load Recently Played
async function loadRecentlyPlayed() {
    if (!currentUser) return;
    try {
        const recent = await apiCall('/api/recent');
        const recentContainer = document.getElementById('recentlyPlayed');
        if (recentContainer) {
            recentContainer.innerHTML = recent.slice(0, 5).map(song => `
                <div class="playlist-item">
                    <span>${escapeHtml(song.title)}</span>
                    <button onclick="playSong(${song.id})" class="play-btn-small">▶</button>
                </div>
            `).join('');
        }
    } catch (error) {
        console.error('Failed to load recent:', error);
    }
}

// Search Songs
function searchSongs() {
    const searchInput = document.getElementById('searchInput');
    if (!searchInput) return;
    
    const query = searchInput.value.toLowerCase();
    const filtered = allSongs.filter(song => 
        song.title.toLowerCase().includes(query) || 
        song.artist.toLowerCase().includes(query)
    );
    renderSongs(filtered);
}

// Format Time
function formatTime(seconds) {
    if (isNaN(seconds)) return '0:00';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Toggle Play/Pause
function togglePlayPause() {
    if (!audioElement) return;
    
    if (audioElement.paused) {
        audioElement.play();
    } else {
        audioElement.pause();
    }
}

// Set Volume
function setVolume(value) {
    if (audioElement) {
        audioElement.volume = value;
    }
}

// Mobile Menu Toggle
function toggleMobileMenu() {
    const navLinks = document.querySelector('.nav-links');
    if (navLinks) {
        navLinks.classList.toggle('active');
    }
}

// Logout
async function logout() {
    try {
        await apiCall('/api/logout', 'POST');
        localStorage.removeItem('session');
        currentUser = null;
        window.location.href = '/';
    } catch (error) {
        console.error('Logout failed:', error);
    }
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkAuth();
    loadSongs();
    
    // Audio player controls
    const playPauseBtn = document.getElementById('playPauseBtn');
    const volumeSlider = document.getElementById('volumeSlider');
    
    if (playPauseBtn) {
        playPauseBtn.addEventListener('click', togglePlayPause);
    }
    
    if (volumeSlider) {
        volumeSlider.addEventListener('input', (e) => setVolume(e.target.value));
    }
    
    // Search
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('input', searchSongs);
    }
    
    // Scroll effect for navbar
    window.addEventListener('scroll', () => {
        const navbar = document.querySelector('.navbar');
        if (navbar && window.scrollY > 50) {
            navbar.classList.add('scrolled');
        } else if (navbar) {
            navbar.classList.remove('scrolled');
        }
    });
});

// Export for global access
window.playSong = playSong;
window.toggleFavorite = toggleFavorite;
window.createPlaylist = createPlaylist;
window.toggleMobileMenu = toggleMobileMenu;
window.logout = logout;