# EOBDSL Draft App - Fantasy EPL Draft

## Overview
This project is a web-based fantasy football draft application designed with a SWOS (Sensible World of Soccer) 96/97 arcade aesthetic. It enables users to create and participate in snake-style fantasy football drafts against AI-powered bot opponents. The application integrates real player data, offers sophisticated draft mechanics, and supports real-time multiplayer environments. The vision is to provide an engaging, nostalgic, yet modern fantasy football experience.

## User Preferences
Preferred communication style: Simple, everyday language.

## System Architecture

### UI/UX Decisions
The application features a retro SWOS 96/97 arcade aesthetic, characterized by deep blue/black backgrounds, orange/gold accents, strobing headers, scanner lines, and holographic text animations. UI elements like player search menus and position filtering are redesigned to match this arcade style, including SWOS-style button visuals and classic beep sound effects. Player profiles are presented in a three-tab interface (Stats, Performance, Value) similar to Championship Manager screens, also adhering to the retro styling with gradients and shadows.

### Technical Implementations
- **Backend**: Flask (Python web framework) with SQLAlchemy ORM for database interactions. Session management is handled by Flask's built-in sessions.
- **Frontend**: Jinja2 templating, custom SWOS 96/97-inspired CSS, and Vanilla JavaScript with ES6 classes for dynamic functionality.
- **Data Layer**: SQLAlchemy models define database entities (DraftRoom, DraftParticipant, Player, DraftPick, ManagerReputation, LeagueCoefficient). Database configuration is environment-based, supporting SQLite (default) and PostgreSQL.
- **AI System**: Features JSON-configured bot personalities with adjustable preferences for position, risk tolerance, and draft strategies. AI decisions are dynamic, considering team needs, draft position, FPL value, performance, value-for-money, and injury risk, utilizing league coefficients for player valuation.
- **Real-time Functionality**: Polling-based updates for active drafts.
- **Player Data Management**: Integration with external football APIs for statistics and market values, with local database caching for performance. Player search and filtering are supported.
- **Scoring System**: Integration of official DraftFantasyFootball scoring rules to calculate projected points.

### Feature Specifications
- **Draft Management**: Creation of draft rooms with configurable parameters, participant management (human and AI), snake draft order calculation, and real-time turn management.
- **Player Profiles**: Interactive modals displaying comprehensive player statistics, performance metrics (xG, xA, form ratings, ICT index), injury history, and European comparisons.
- **Team-based Live Draft System**: Support for individual team authentication, branded draft rooms with custom assets, and a shared live draft room with real-time player selection.
- **Historical Data**: Integration and display of EOBDSL historical championship data.

## External Dependencies

### Required APIs
- **Football Data API**: Primary source for player statistics and team information.
- **API Football**: Secondary source for additional player data.
- **Fantasy Premier League API**: Real-time FPL data for the current season.
- **Understat**: For fetching European league player data (xG, xA, etc.).

### Database Options
- **SQLite**: Default for development.
- **PostgreSQL**: Recommended for production, configured via `DATABASE_URL` environment variable.

### Third-Party Libraries/Services
- **Pixabay**: For background imagery.
- **aiohttp, understat, pandas**: For advanced data processing related to European player data.

### Environment Variables
- `FOOTBALL_DATA_API_KEY`: For Football Data API authentication.
- `API_FOOTBALL_KEY`: For API Football authentication.
- `DATABASE_URL`: For database configuration.
- `SESSION_SECRET`: For session encryption.

## Recent Updates (August 5, 2025)

### UI/UX Improvements (August 5, 2025)
- **Removed Quick Draft Mode**: Eliminated "Quick Draft" button and game mode entirely as requested
- **Logo Integration**: Replaced "Official EOBDSL draft" text button with clean app logo image
- **Navigation Streamlining**: Updated sidebar to focus on EOBDSL Live Draft as primary feature
- **Grid Layout Adjustment**: Changed main menu from 2-column to 3-column grid for better visual balance
- **Header Logo Enhancement**: Added app logo to EOBDSL login page header for consistent branding

### Centralized Draft System Implementation (August 5, 2025)
- **Single Draft Room**: Implemented centralized EOBDSL draft where all 8 teams participate in the same draft instance
- **Personalized Team Views**: Each team accesses their personalized branded room but views/participates in the same centralized draft
- **Commissioner Controls**: Only Wizards (commissioner) can start the draft for all teams
- **Real-time Synchronization**: All teams see the same draft state, current turn, and pick progress in real-time
- **Snake Draft Order**: Proper 8-team snake draft with fixed positions: Squirrels(1), Venk(2), Olympic Torch(3), Spice Boys(4), Hodspurs(5), Wizards(6), CTU(7), Right Touch(8)
- **Turn Management**: Centralized turn tracking ensures only the current team can make picks
- **Draft Progress Tracking**: Shows centralized pick count and round progression across all team rooms

### JavaScript Debug Enhancements (August 5, 2025)
- **Player Loading Debug**: Added comprehensive console logging to track player data loading issues
- **Trophy Cabinet Fixes**: Included trophy system script and added team name mapping for "Olympique O Torch" and "Squirrels"
- **Error Handling**: Enhanced error messages and loading state feedback for better user experience