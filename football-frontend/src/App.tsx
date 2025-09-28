import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';

// Types for the API responses
interface Team {
  id: number;
  name: string;
  logo: string;
}

interface League {
  id: number;
  name: string;
  country: string;
  logo: string;
}

interface Match {
  fixture: {
    id: number;
    date: string;
    status: {
      long: string;
      short: string;
      elapsed: number;
    };
    venue: {
      name: string;
      city: string;
    };
  };
  league: League;
  teams: {
    home: Team;
    away: Team;
  };
  goals: {
    home: number;
    away: number;
  };
}

interface ApiResponse<T> {
  get: string;
  parameters: Record<string, any>;
  errors: any[];
  results: number;
  response: T[];
}

const API_BASE_URL = 'http://localhost:3001/api/v1/football';

function App() {
  const [liveMatches, setLiveMatches] = useState<Match[]>([]);
  const [leagues, setLeagues] = useState<League[]>([]);
  const [teams, setTeams] = useState<Team[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'live' | 'leagues' | 'teams'>('live');

  const fetchLiveMatches = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await axios.get<ApiResponse<Match>>(`${API_BASE_URL}/live`);
      setLiveMatches(response.data.response);
    } catch (err) {
      setError('Failed to fetch live matches');
      console.error('Error fetching live matches:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchLeagues = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await axios.get<ApiResponse<League>>(`${API_BASE_URL}/leagues`);
      setLeagues(response.data.response.slice(0, 20)); // Limit to first 20 for display
    } catch (err) {
      setError('Failed to fetch leagues');
      console.error('Error fetching leagues:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchTeams = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await axios.get<ApiResponse<{ team: Team; venue: any }>>(`${API_BASE_URL}/teams?league=39&season=2023`);
      setTeams(response.data.response.map(item => item.team));
    } catch (err) {
      setError('Failed to fetch teams');
      console.error('Error fetching teams:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'live') {
      fetchLiveMatches();
    } else if (activeTab === 'leagues') {
      fetchLeagues();
    } else if (activeTab === 'teams') {
      fetchTeams();
    }
  }, [activeTab]);

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
  };

  const renderLiveMatches = () => (
    <div className="matches-container">
      <h2>Live Football Matches</h2>
      {liveMatches.length === 0 && !loading ? (
        <p>No live matches at the moment</p>
      ) : (
        liveMatches.map((match) => (
          <div key={match.fixture.id} className="match-card">
            <div className="match-header">
              <span className="league-name">{match.league.name}</span>
              <span className="match-status">{match.fixture.status.long}</span>
            </div>
            <div className="teams">
              <div className="team">
                <img src={match.teams.home.logo} alt={match.teams.home.name} className="team-logo" />
                <span className="team-name">{match.teams.home.name}</span>
              </div>
              <div className="score">
                <span className="score-text">{match.goals.home} - {match.goals.away}</span>
                <span className="elapsed">{match.fixture.status.elapsed}'</span>
              </div>
              <div className="team">
                <img src={match.teams.away.logo} alt={match.teams.away.name} className="team-logo" />
                <span className="team-name">{match.teams.away.name}</span>
              </div>
            </div>
            <div className="match-info">
              <span className="venue">📍 {match.fixture.venue.name}, {match.fixture.venue.city}</span>
            </div>
          </div>
        ))
      )}
    </div>
  );

  const renderLeagues = () => (
    <div className="leagues-container">
      <h2>Available Leagues</h2>
      <div className="leagues-grid">
        {leagues.map((league) => (
          <div key={league.id} className="league-card">
            <img src={league.logo} alt={league.name} className="league-logo" />
            <h3>{league.name}</h3>
            <p>{league.country}</p>
          </div>
        ))}
      </div>
    </div>
  );

  const renderTeams = () => (
    <div className="teams-container">
      <h2>Premier League Teams (2023)</h2>
      <div className="teams-grid">
        {teams.map((team) => (
          <div key={team.id} className="team-card">
            <img src={team.logo} alt={team.name} className="team-logo-large" />
            <h3>{team.name}</h3>
          </div>
        ))}
      </div>
    </div>
  );

  return (
    <div className="App">
      <header className="App-header">
        <h1>⚽ Football API Test Frontend</h1>
        <p>Testing the NestJS Football API Integration</p>
      </header>

      <nav className="tab-nav">
        <button 
          className={activeTab === 'live' ? 'active' : ''} 
          onClick={() => setActiveTab('live')}
        >
          Live Matches
        </button>
        <button 
          className={activeTab === 'leagues' ? 'active' : ''} 
          onClick={() => setActiveTab('leagues')}
        >
          Leagues
        </button>
        <button 
          className={activeTab === 'teams' ? 'active' : ''} 
          onClick={() => setActiveTab('teams')}
        >
          Teams
        </button>
      </nav>

      <main className="main-content">
        {loading && <div className="loading">Loading...</div>}
        {error && <div className="error">Error: {error}</div>}
        
        {activeTab === 'live' && renderLiveMatches()}
        {activeTab === 'leagues' && renderLeagues()}
        {activeTab === 'teams' && renderTeams()}
      </main>

      <footer className="App-footer">
        <p>API Base URL: {API_BASE_URL}</p>
        <p>Backend running on: http://localhost:3001</p>
      </footer>
    </div>
  );
}

export default App;
