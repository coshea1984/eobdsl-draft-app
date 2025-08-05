# EOBDSL Draft App - Fantasy EPL Draft

## Overview
This project is a web-based fantasy football draft application with SWOS (Sensible World of Soccer) 96/97 arcade styling. It enables users to create and participate in snake-style fantasy football drafts with AI-powered bot opponents. The application integrates real player data, offers sophisticated draft mechanics, and combines nostalgic gaming aesthetics with modern web technologies to deliver an engaging, real-time multiplayer experience.

## User Preferences
Preferred communication style: Simple, everyday language.

## System Architecture

### UI/UX Decisions
The application features a retro SWOS 96/97 arcade aesthetic, including deep blue/black backgrounds, orange/gold accents, strobing headers, scanner lines, holographic text animations, and SWOS-style sound effects. UI elements like player search menus and buttons are redesigned from traditional tables to authentic arcade styling with gradients and smooth animations. Player profiles are presented in a three-tab interface (Stats, Performance, Value) similar to Championship Manager screens, using authentic retro styling.

### Technical Implementation
-   **Backend**: Flask (Python) with SQLAlchemy ORM for database management.
-   **Frontend**: Jinja2 templating, custom SWOS 96/97-inspired CSS, and Vanilla JavaScript with ES6 classes for real-time functionality.
-   **Data Layer**: SQLAlchemy models for `DraftRoom`, `DraftParticipant`, `Player`, `DraftPick`, `ManagerReputation`, and `LeagueCoefficient`.
-   **Core Services**:
    -   `FootballAPIService` for external player data.
    -   `AIManager` for AI opponent behavior with configurable personalities (aggressive, conservative, balanced, position-focused).
    -   `DraftEngine` for managing snake draft order and turn logic.
-   **AI System**: JSON-configured bot personalities integrate league coefficients (UEFA-based strength modifiers) and dynamic decision-making based on team needs, draft position, FPL value, position needs, performance, value-for-money, and injury risk.
-   **Draft Workflow**: Supports room creation, participant management (human and AI), snake draft execution with real-time updates, and completion with team analysis.
-   **Player Data Integration**: Combines data from external APIs, Understat, and Transfermarkt, cached locally, with search and filtering capabilities. Includes calculated form ratings and ICT indices.
-   **Live Draft System**: Supports team-based keyword authentication for personalized draft rooms, displaying participants around a blackjack-style table interface, and allowing real-time player selection with instant updates.
-   **Scoring System**: Integrates official DraftFantasyFootball scoring rules for accurate point projections, including position-based scoring.

## External Dependencies

-   **APIs**:
    -   Football Data API (primary player statistics)
    -   API Football (secondary player data)
    -   Fantasy Premier League API (current season data)
    -   Understat (European league player data)
    -   Transfermarkt (market values and injury history)
-   **Databases**:
    -   SQLite (default development)
    -   PostgreSQL (production, via `DATABASE_URL` environment variable)
-   **Static Assets**:
    -   Pixabay (background imagery)
    -   Custom SWOS 96/97 arcade-inspired CSS
    -   JavaScript modules for modular frontend functionality
-   **Python Libraries**:
    -   aiohttp
    -   understat
    -   pandas