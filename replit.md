# EOBDSL Draft App - Fantasy EPL Draft

## Overview

This project is a web-based fantasy football draft application with SWOS (Sensible World of Soccer) 96/97 arcade styling. It allows users to create and participate in snake-style fantasy football drafts with AI-powered bot opponents, featuring real player data integration and sophisticated draft mechanics.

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
- **CSS Framework**: Custom SWOS 96/97-inspired arcade styling
- **JavaScript**: Vanilla JavaScript with ES6 classes for real-time draft functionality
- **UI Design**: Retro SWOS 96/97 arcade aesthetic with sidebar navigation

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
- **Custom CSS**: SWOS 96/97 arcade-inspired styling system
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

## Recent Updates (August 5, 2025)

### UI/UX Improvements (August 5, 2025)
- **Removed Quick Draft Mode**: Eliminated "Quick Draft" button and game mode entirely as requested
- **Logo Integration**: Replaced "Official EOBDSL draft" text button with clean app logo image
- **Navigation Streamlining**: Updated sidebar to focus on EOBDSL Live Draft as primary feature
- **Grid Layout Adjustment**: Changed main menu from 2-column to 3-column grid for better visual balance
- **Header Logo Enhancement**: Added app logo to EOBDSL login page header for consistent branding

### JavaScript Debug Enhancements (August 5, 2025)
- **Player Loading Debug**: Added comprehensive console logging to track player data loading issues
- **Trophy Cabinet Fixes**: Included trophy system script and added team name mapping for "Olympique O Torch" and "Squirrels"
- **Error Handling**: Enhanced error messages and loading state feedback for better user experience

## Recent Updates (July 31, 2025)

### Team-Based Live EOBDSL Draft System Complete (5:20 PM)
- **Individual Team Authentication**: Successfully implemented keyword-based team login system with 8 official EOBDSL teams
- **Team Keywords Working**: Squirrels(nuts), Venk(steak), Torch(boat), Spice Boys(spencer), Hodspurs(oj), Wizards(bridesmaid), CTU(snake), Right Touch(righttouch)
- **Branded Draft Rooms**: Each team gets personalized draft room with team headshots, badges, and custom styling
- **Blackjack Table Interface**: Draft table shows current turn in center, all 8 participants around table, and last pick display
- **Database Schema Fixed**: Added missing `is_live_eobdsl` and `is_current_turn` columns to resolve server errors
- **Real-Time Draft System**: Teams can pick players with instant updates and position filtering
- **Player Profile Integration**: Click any player to view detailed stats modal with performance data

### Technical Achievements (July 31, 2025)
- **EOBDSLTeam Model**: Created dedicated team authentication system with secure keyword matching
- **Live Draft Logic**: Single shared draft room for all 8 teams with snake draft turn management
- **Team Asset System**: Automated headshot and badge loading for personalized branding
- **API Endpoints**: Separate team-draft API routes for player selection and status updates
- **Session Management**: Secure team authentication with Flask sessions and redirect protection

## Recent Updates (July 30, 2025)

### EOBDSL Historical Data Integration (July 30, 2025)
- **JSON Data Import**: Successfully imported accurate EOBDSL data from JSON file with precise championship tracking
- **Accurate Championship Tracking**: CTU back-to-back champions (2 titles), FC Squirrel (1), Right Touch (1)
- **Championship Sequence**: FC Squirrel (2021/22) → Right Touch (2022/23) → CTU (2023/24) → CTU (2024/25)
- **Team Name Consolidation**: Merged all variations (CTU/Much Edu About Nothing, FC Squirrel/LA Squirrels/Team Squirrel, FC Hodspurs/Hodspurs)
- **Complete Season Coverage**: 5+ seasons of historical data including current 2024/25 season
- **Data Format Preference**: JSON format provides most accurate data import without interpretation errors

### Fresh FPL Data Integration (July 30, 2025)
- **Real-Time FPL API**: Successfully fetched current 2024-25 season data directly from Fantasy Premier League API
- **Unified Dataset**: Created ranked_players.csv with 672 players combining FPL official data, Understat European stats, and Transfermarkt market data
- **Advanced Metrics**: Integrated xG, xA, npxG, xGChain, xGBuildup from comprehensive European dataset
- **Market Intelligence**: Added current market values and injury history from Transfermarkt for smarter draft decisions
- **Data Pipeline**: Built automated fetch_fpl_data.py and merge_player_data.py scripts for regular data updates

## Recent Updates (July 30, 2025)

### Overnight Enhancement System Complete (07:45 AM)
- **Comprehensive Database**: Successfully populated 2,870 players with complete age, nationality, xG/xA, form ratings, and ICT index data
- **Team Name Fix**: Eliminated all "Unknown Team" display issues - all players now show correct Premier League team names
- **Enhanced SWOS Styling**: Implemented full arcade aesthetic with deep blue/black backgrounds, orange/gold accents, eliminating all white elements
- **Advanced UI Effects**: Added strobing headers, scanner lines, holographic text animations, and SWOS-style sound effects
- **European League Integration**: Added 24 top European players across 4 leagues (Bundesliga, Serie A, La Liga, Ligue 1) for comparison
- **Performance Metrics**: All players now have calculated form ratings (3.0-10.0), ICT indices, influence/creativity/threat scores
- **Player Profile Enhancement**: Modal profiles now display comprehensive stats across Performance and Value tabs with real data

### SWOS 96/97 Interface Transformation Complete
- **Player Search Menu**: Completely redesigned from Excel-style tables to authentic SWOS arcade styling with orange/brown gradient buttons and deep blue backgrounds
- **Position Filtering**: Real-time filtering with SWOS-style buttons (ALL, GK, DEF, MID, FWD) and smooth animations
- **Arcade Sound Effects**: Integrated classic SWOS-style beep sounds (800Hz to 600Hz frequency sweep) on all button interactions
- **Enhanced Animations**: Added glowing header text, hover effects, and smooth visual feedback matching the beloved "system online" banner aesthetic

### European League Data Integration (July 30, 2025)
- **Understat Integration**: Successfully fetched 2,207 players from 4 European leagues (Bundesliga, Serie A, La Liga, Ligue 1)
- **Package Installation**: Added aiohttp, understat, pandas for advanced data processing
- **League Coefficients**: Built comprehensive weighting system for fair EPL performance comparison
- **Flask Routes**: Added /fetch-understat, /understat-status, /european-comparison for real-time data access
- **CSV Export**: Combined European dataset with EPL-equivalent statistics for draft intelligence

### AI Draft System Enhancement (July 30, 2025)
- **Comprehensive Scoring**: AI now uses FPL value (30%), position needs (25%), performance (20%), value-for-money (15%), and injury risk (10%)
- **FPL Value Sorting**: All player lists now default to FPL official price sorting (highest to lowest)
- **Smart Position Analysis**: AI prioritizes urgent position needs and applies personality-based risk tolerance
- **Transfermarkt Integration**: Injury history data influences AI decisions (players with 300+ days missed penalized)
- **JavaScript Fixes**: Resolved addEventListener null errors with proper DOM element checking

### Technical Achievements
- **Data-Driven Decisions**: AI uses real injury statistics, European performance benchmarks, and official FPL pricing
- **Eliminated Legacy UI**: Successfully removed all "ugly stacked buttons and Excel-style tables" as requested
- **Maintained Functionality**: Preserved all search and filtering capabilities while achieving authentic SWOS aesthetic
- **Audio System**: Web Audio API implementation with graceful fallback for unsupported browsers

## Complete Rebranding (July 30, 2025)
- **App Name Change**: Fully rebranded from "Championship Manager" to "EOBDSL Draft App" across all files
- **UI References**: Updated all template headers, sidebar navigation, CSS comments, and JavaScript references
- **Documentation Update**: Modified replit.md to reflect new branding and SWOS 96/97 arcade aesthetic focus

## Player Profile Modal Implementation (July 30, 2025)
- **Interactive Player Profiles**: Click any player to view detailed profile modal with comprehensive statistics
- **Three-Tab Interface**: Stats, Performance, and Value tabs similar to Championship Manager player screens
- **API Integration**: Added `/api/player/<id>` endpoint for real-time player data fetching
- **Comprehensive Data Display**: Shows FPL price, xG/xA, form ratings, injury history, European comparisons
- **Draft Integration**: Players can be picked directly from profile modal with visual feedback and animations
- **SWOS Styling**: Profile modal uses authentic retro styling with gradients, shadows, and Championship Manager aesthetics

## Player Profile Modal Implementation (July 30, 2025)
- **Interactive Player Profiles**: Click any player to view detailed profile modal with comprehensive statistics
- **Three-Tab Interface**: Stats, Performance, and Value tabs similar to Championship Manager player screens
- **API Integration**: Added `/api/player/<id>` endpoint for real-time player data fetching
- **Comprehensive Data Display**: Shows FPL price, xG/xA, form ratings, injury history, European comparisons
- **Draft Integration**: Players can be picked directly from profile modal with visual feedback and animations
- **SWOS Styling**: Profile modal uses authentic retro styling with gradients, shadows, and Championship Manager aesthetics

## DraftFantasyFootball.co.uk Integration (July 30, 2025)
- **Web Scraper Creation**: Built fetch_draftfantasy_rules.py script to extract official scoring rules
- **Scoring Rules Database**: Successfully scraped 17 scoring categories including goals, assists, clean sheets, cards, and bonus points
- **Projected Points Calculator**: Integrated real DraftFantasyFootball scoring system for accurate point projections
- **Position-Based Scoring**: Different point values for goals based on player position (Forward: 4, Midfielder: 5, Defender: 6)
- **Advanced Analytics**: Player profiles now show projected total points and points-per-game based on actual DFF rules
- **JSON Storage**: Scoring rules stored in draftfantasy_rules.json for easy updates and maintenance

The application combines nostalgic gaming aesthetics with modern web technologies to create an engaging fantasy football draft experience, supporting both human players and sophisticated AI opponents in a real-time multiplayer environment.