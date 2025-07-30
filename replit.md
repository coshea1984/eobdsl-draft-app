# Championship Manager 2001/02 - Fantasy EPL Draft

## Overview

This project is a web-based fantasy football draft application inspired by the classic Championship Manager 2001/02 interface. It allows users to create and participate in snake-style fantasy football drafts with AI-powered bot opponents, featuring real player data integration and sophisticated draft mechanics.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Architecture
- **Framework**: Flask (Python web framework)
- **Database**: SQLAlchemy ORM with configurable database backend (defaults to SQLite, supports PostgreSQL via environment variable)
- **Session Management**: Flask built-in sessions with configurable secret key
- **Middleware**: ProxyFix for handling reverse proxy headers

### Frontend Architecture
- **Template Engine**: Jinja2 (Flask's default)
- **CSS Framework**: Custom Championship Manager-inspired styling
- **JavaScript**: Vanilla JavaScript with ES6 classes for real-time draft functionality
- **UI Design**: Retro Championship Manager 2001/02 aesthetic with sidebar navigation

### Data Layer
- **SQLAlchemy Models**: Object-relational mapping for database entities
- **Database Configuration**: Environment-based configuration with connection pooling
- **Migration Strategy**: Manual table creation via `db.create_all()`

## Key Components

### Core Models
- **DraftRoom**: Central entity managing draft sessions with snake draft logic
- **DraftParticipant**: Individual managers (human and AI) in draft rooms
- **Player**: Football player entities with stats and market values
- **DraftPick**: Individual draft selections linking participants to players
- **ManagerReputation**: Manager statistics and historical performance
- **LeagueCoefficient**: UEFA league strength ratings for player valuation

### Service Layer
- **FootballAPIService**: External API integration for real player data (Football Data API, API Football)
- **AIManager**: AI opponent behavior with configurable personalities (aggressive, conservative, balanced, position-focused)
- **DraftEngine**: Core draft mechanics including snake draft order calculation and turn management

### AI System
- **Bot Personalities**: JSON-configured AI behavior patterns with position preferences, risk tolerance, and draft strategies
- **League Coefficients**: UEFA-based league strength modifiers affecting player valuations
- **Dynamic Decision Making**: Context-aware AI picks based on team needs and draft position

## Data Flow

### Draft Workflow
1. **Room Creation**: User creates draft room with configurable parameters
2. **Participant Management**: Players join manually or AI bots are added automatically
3. **Draft Execution**: Snake draft order with alternating direction per round
4. **Real-time Updates**: Polling-based status updates during active drafts
5. **Completion**: Final team analysis and statistics recording

### Player Data Integration
1. **API Integration**: External football APIs provide player statistics and market values
2. **League Coefficients**: JSON-based coefficient system adjusts player valuations
3. **Database Caching**: Player data cached locally for performance
4. **Search and Filtering**: Multi-criteria player search functionality

## External Dependencies

### Required APIs
- **Football Data API**: Primary source for player statistics and team information
- **API Football**: Secondary source for additional player data
- **Environment Variables**: `FOOTBALL_DATA_API_KEY`, `API_FOOTBALL_KEY`

### Database Options
- **SQLite**: Default development database (file-based)
- **PostgreSQL**: Production database via `DATABASE_URL` environment variable
- **Connection Pooling**: Configured for production reliability

### Static Assets
- **External Images**: Pixabay integration for background imagery
- **Custom CSS**: Championship Manager-inspired styling system
- **JavaScript Modules**: Modular frontend functionality (draft management, formations)

## Deployment Strategy

### Environment Configuration
- **Database URL**: Configurable via `DATABASE_URL` environment variable
- **Session Security**: `SESSION_SECRET` environment variable for session encryption
- **API Keys**: External service authentication via environment variables

### Production Considerations
- **Proxy Support**: ProxyFix middleware for reverse proxy deployments
- **Database Pooling**: Connection pool management for concurrent users
- **Logging**: Configurable logging levels for debugging and monitoring

### Development Setup
- **Debug Mode**: Flask debug mode enabled for development
- **Hot Reload**: Automatic server restart on file changes
- **Local Database**: SQLite fallback for easy local development

## Recent Updates (July 30, 2025)

### SWOS 96/97 Interface Transformation Complete
- **Player Search Menu**: Completely redesigned from Excel-style tables to authentic SWOS arcade styling with orange/brown gradient buttons and deep blue backgrounds
- **Position Filtering**: Real-time filtering with SWOS-style buttons (ALL, GK, DEF, MID, FWD) and smooth animations
- **Arcade Sound Effects**: Integrated classic SWOS-style beep sounds (800Hz to 600Hz frequency sweep) on all button interactions
- **Enhanced Animations**: Added glowing header text, hover effects, and smooth visual feedback matching the beloved "system online" banner aesthetic

### FBref Data Integration
- **Web Scraping Functionality**: Implemented scraper targeting https://fbref.com/en/comps/9/Premier-League-Stats with proper browser header spoofing
- **Fallback System**: Demo data with top Premier League performers when live scraping is blocked
- **CSV Export**: Saves comprehensive player statistics to fbref_data.csv in project root
- **Route Integration**: Added /scrape_fbref route accessible from main menu

### Technical Achievements
- **JavaScript Error Fixes**: Resolved null reference errors in arcade sound system with proper null checking
- **Eliminated Legacy UI**: Successfully removed all "ugly stacked buttons and Excel-style tables" as requested
- **Maintained Functionality**: Preserved all search and filtering capabilities while achieving authentic SWOS aesthetic
- **Audio System**: Web Audio API implementation with graceful fallback for unsupported browsers

The application combines nostalgic gaming aesthetics with modern web technologies to create an engaging fantasy football draft experience, supporting both human players and sophisticated AI opponents in a real-time multiplayer environment.