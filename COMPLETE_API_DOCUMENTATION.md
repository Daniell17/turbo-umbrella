# 🏈 Football Tactical Analysis Platform - Complete API Documentation

## 📋 Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Authentication & User Management (NestJS)](#authentication--user-management-nestjs)
3. [Team & Player Management (NestJS)](#team--player-management-nestjs)
4. [Machine Learning Analysis (Python)](#machine-learning-analysis-python)
5. [Real-time Features (NestJS)](#real-time-features-nestjs)
6. [Collaboration & Sharing (NestJS)](#collaboration--sharing-nestjs)
7. [Data Export & Import](#data-export--import)
8. [Search & Filtering](#search--filtering)
9. [Notifications](#notifications)
10. [WebSocket Events](#websocket-events)
11. [Error Handling](#error-handling)
12. [Rate Limiting & Security](#rate-limiting--security)

---

## 🏗️ Architecture Overview

The platform uses a **hybrid architecture**:

- **NestJS (TypeScript)**: Authentication, user management, real-time features, API gateway
- **Python (FastAPI)**: Machine learning, video analysis, tactical insights, data processing

### Base URLs
- **NestJS API**: `http://localhost:3000/api`
- **Python ML API**: `http://localhost:8000/api`

---

## 🔐 Authentication & User Management (NestJS)

### Base URL: `http://localhost:3000/api/auth`

#### 1. User Registration
```http
POST /api/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "username": "johndoe",
  "password": "password123",
  "firstName": "John",
  "lastName": "Doe",
  "teamAffiliation": "Manchester United"
}
```

**Response:**
```json
{
  "message": "User registered successfully",
  "data": {
    "user": {
      "id": "uuid",
      "email": "user@example.com",
      "username": "johndoe",
      "firstName": "John",
      "lastName": "Doe",
      "teamAffiliation": "Manchester United",
      "role": "user",
      "createdAt": "2024-01-15T10:30:00Z"
    },
    "accessToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refreshToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "tokenType": "bearer"
  }
}
```

#### 2. User Login
```http
POST /api/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}
```

**Response:**
```json
{
  "message": "Login successful",
  "data": {
    "user": {
      "id": "uuid",
      "email": "user@example.com",
      "username": "johndoe",
      "firstName": "John",
      "lastName": "Doe",
      "role": "user",
      "avatarUrl": null
    },
    "accessToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refreshToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "tokenType": "bearer"
  }
}
```

#### 3. Refresh Token
```http
POST /api/auth/refresh
Content-Type: application/json

{
  "refreshToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

#### 4. Get User Profile
```http
GET /api/auth/profile
Authorization: Bearer <access_token>
```

#### 5. Update User Profile
```http
PUT /api/auth/profile
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "firstName": "John",
  "lastName": "Smith",
  "teamAffiliation": "Chelsea FC",
  "avatarUrl": "https://example.com/avatar.jpg"
}
```

#### 6. Change Password
```http
POST /api/auth/change-password
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "oldPassword": "oldpassword123",
  "newPassword": "newpassword123"
}
```

#### 7. Get User Preferences
```http
GET /api/auth/preferences
Authorization: Bearer <access_token>
```

#### 8. Update User Preferences
```http
PUT /api/auth/preferences
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "theme": "dark",
  "language": "en",
  "notifications": {
    "email": true,
    "push": true,
    "analysisComplete": true,
    "collaborationInvite": true,
    "systemUpdates": false
  },
  "accessibilitySettings": {
    "highContrast": false,
    "largeText": false,
    "screenReader": false
  }
}
```

#### 9. Get User Settings
```http
GET /api/auth/settings
Authorization: Bearer <access_token>
```

#### 10. Update User Settings
```http
PUT /api/auth/settings
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "privacySettings": {
    "profileVisibility": "private",
    "analysisVisibility": "private",
    "showEmail": false
  },
  "dataSharingSettings": {
    "shareAnalytics": false,
    "shareImprovements": true
  },
  "apiSettings": {
    "rateLimit": 1000,
    "apiKeyEnabled": false
  }
}
```

#### 11. Verify Token
```http
GET /api/auth/verify-token
Authorization: Bearer <access_token>
```

#### 12. Logout
```http
POST /api/auth/logout
Authorization: Bearer <access_token>
```

---

## 👥 Team & Player Management (NestJS)

### Base URL: `http://localhost:3000/api`

#### 1. List Teams
```http
GET /api/teams?skip=0&limit=100&search=Manchester&league=Premier League&country=England
Authorization: Bearer <access_token>
```

#### 2. Create Team
```http
POST /api/teams
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Manchester United",
  "logoUrl": "https://example.com/logo.png",
  "foundedYear": 1878,
  "league": "Premier League",
  "country": "England",
  "coachName": "Erik ten Hag",
  "formationPreference": "4-2-3-1",
  "tacticalStyle": "Possession-based attacking"
}
```

#### 3. Get Team Details
```http
GET /api/teams/{team_id}
Authorization: Bearer <access_token>
```

#### 4. Update Team
```http
PUT /api/teams/{team_id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "coachName": "New Coach Name",
  "formationPreference": "4-3-3"
}
```

#### 5. Delete Team
```http
DELETE /api/teams/{team_id}
Authorization: Bearer <access_token>
```

#### 6. Get Team Players
```http
GET /api/teams/{team_id}/players?skip=0&limit=100&position=Forward
Authorization: Bearer <access_token>
```

#### 7. List Players
```http
GET /api/players?skip=0&limit=100&search=Ronaldo&team_id=uuid&position=Forward&nationality=Portugal
Authorization: Bearer <access_token>
```

#### 8. Create Player
```http
POST /api/players
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "teamId": "team_uuid",
  "name": "Cristiano Ronaldo",
  "position": "Forward",
  "jerseyNumber": 7,
  "age": 39,
  "height": 187,
  "weight": 83,
  "nationality": "Portugal",
  "photoUrl": "https://example.com/ronaldo.jpg"
}
```

#### 9. Get Player Details
```http
GET /api/players/{player_id}
Authorization: Bearer <access_token>
```

#### 10. Update Player
```http
PUT /api/players/{player_id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "position": "Striker",
  "jerseyNumber": 9
}
```

#### 11. Delete Player
```http
DELETE /api/players/{player_id}
Authorization: Bearer <access_token>
```

#### 12. Get Player Statistics
```http
GET /api/players/{player_id}/stats
Authorization: Bearer <access_token>
```

#### 13. Get Player Analysis History
```http
GET /api/players/{player_id}/analysis?skip=0&limit=100
Authorization: Bearer <access_token>
```

---

## 🤖 Machine Learning Analysis (Python)

### Base URL: `http://localhost:8000/api/ml`

#### 1. Start Video Analysis
```http
POST /api/ml/analyze/video
Content-Type: application/json

{
  "video_path": "/path/to/video.mp4",
  "analysis_config": {
    "confidence_threshold": 0.5,
    "tracking_method": "kalman",
    "formation_window": 30,
    "analysis_type": "full",
    "team_id": "team_uuid"
  },
  "user_id": "user_uuid",
  "team_id": "team_uuid"
}
```

**Response:**
```json
{
  "message": "Analysis started",
  "analysis_id": "analysis_uuid",
  "status": "processing",
  "estimated_time": "5-15 minutes"
}
```

#### 2. Get Analysis Status
```http
GET /api/ml/analyze/{analysis_id}/status
```

**Response:**
```json
{
  "analysis_id": "analysis_uuid",
  "status": "processing",
  "progress": 65,
  "current_step": "tactical_analysis",
  "estimated_time_remaining": 180
}
```

#### 3. Get Analysis Results
```http
GET /api/ml/analyze/{analysis_id}/results
```

**Response:**
```json
{
  "analysis_id": "analysis_uuid",
  "status": "completed",
  "results": {
    "insights": [
      {
        "type": "formation",
        "title": "Primary Formation",
        "description": "Team primarily uses 4-3-3 formation",
        "confidence": 0.85,
        "data": {
          "formation": "4-3-3",
          "usage_percentage": 68,
          "effectiveness": 0.72
        }
      },
      {
        "type": "tactical_style",
        "title": "Tactical Style",
        "description": "Team demonstrates possession-based attacking style",
        "confidence": 0.78,
        "data": {
          "possession_percentage": 65,
          "pass_accuracy": 87,
          "pressing_intensity": 0.6
        }
      }
    ],
    "events": [
      {
        "type": "goal",
        "timestamp": "00:15:30",
        "description": "Goal scored from counter-attack",
        "importance": 0.9,
        "coordinates": {"x": 85, "y": 45}
      }
    ],
    "summary": {
      "total_insights": 2,
      "total_events": 1,
      "key_findings": ["Primary Formation", "Tactical Style"],
      "formation_summary": "Team primarily uses 4-3-3 formation",
      "tactical_summary": "Team demonstrates possession-based attacking style"
    }
  }
}
```

#### 4. Compare Analyses
```http
POST /api/ml/compare/analyses
Content-Type: application/json

{
  "analysis_ids": ["analysis_uuid_1", "analysis_uuid_2", "analysis_uuid_3"],
  "comparison_type": "full"
}
```

**Response:**
```json
{
  "message": "Analysis comparison completed",
  "results": {
    "comparison_id": "comp_timestamp",
    "analyses_compared": ["analysis_uuid_1", "analysis_uuid_2"],
    "similarities": {
      "formation_similarity": 0.75,
      "tactical_style_similarity": 0.68,
      "performance_similarity": 0.82
    },
    "differences": {
      "key_differences": [
        "Different formation preferences",
        "Varied pressing intensity",
        "Different transition speeds"
      ]
    },
    "recommendations": [
      "Consider hybrid formation approach",
      "Optimize pressing triggers",
      "Improve transition timing"
    ]
  }
}
```

#### 5. Predict Performance
```http
POST /api/ml/predict/performance
Content-Type: application/json

{
  "team_data": {
    "formation": "4-3-3",
    "tactical_style": "possession",
    "recent_form": [1, 1, 0, 1, 1],
    "home_advantage": true
  },
  "opponent_data": {
    "formation": "4-4-2",
    "tactical_style": "counter_attack",
    "recent_form": [0, 1, 1, 0, 1],
    "away_record": 0.4
  },
  "match_context": {
    "competition": "Premier League",
    "stadium": "Old Trafford",
    "weather": "clear",
    "referee": "Mike Dean"
  }
}
```

**Response:**
```json
{
  "message": "Performance prediction completed",
  "results": {
    "prediction_id": "pred_timestamp",
    "match_context": {...},
    "predictions": {
      "win_probability": 0.65,
      "score_prediction": "2-1",
      "key_factors": [
        "Home advantage",
        "Formation match-up",
        "Recent form"
      ]
    },
    "confidence": 0.72,
    "recommendations": [
      "Focus on set pieces",
      "Exploit opponent's weak side",
      "Maintain possession in midfield"
    ]
  }
}
```

#### 6. Get Tactical Insights
```http
GET /api/ml/insights/tactical?team_id=team_uuid&analysis_id=analysis_uuid&limit=10
```

**Response:**
```json
{
  "insights": [
    {
      "id": "insight_uuid",
      "type": "formation_effectiveness",
      "title": "Formation Effectiveness Analysis",
      "description": "4-3-3 formation shows 15% higher goal conversion rate",
      "confidence": 0.82,
      "data": {
        "formation": "4-3-3",
        "improvement": 0.15,
        "sample_size": 45
      },
      "created_at": "2024-01-15T10:30:00Z"
    }
  ],
  "total": 25
}
```

#### 7. Get Performance Benchmarks
```http
GET /api/ml/benchmarks
```

**Response:**
```json
{
  "benchmarks": [
    {
      "metric": "pass_accuracy",
      "category": "team",
      "value": 87.5,
      "unit": "percentage",
      "percentile": 85,
      "description": "Average pass accuracy across all teams"
    },
    {
      "metric": "possession",
      "category": "team",
      "value": 52.3,
      "unit": "percentage",
      "percentile": 60,
      "description": "Average possession percentage"
    }
  ],
  "last_updated": "2024-01-15T10:30:00Z"
}
```

#### 8. Get ML Model Status
```http
GET /api/ml/models/status
```

**Response:**
```json
{
  "models": {
    "object_detection": {
      "status": "active",
      "version": "v2.1.0",
      "accuracy": 0.94,
      "last_trained": "2024-01-15T10:30:00Z"
    },
    "player_tracking": {
      "status": "active",
      "version": "v1.8.2",
      "accuracy": 0.91,
      "last_trained": "2024-01-10T14:20:00Z"
    },
    "formation_analysis": {
      "status": "active",
      "version": "v1.5.1",
      "accuracy": 0.88,
      "last_trained": "2024-01-05T09:15:00Z"
    },
    "tactical_insights": {
      "status": "active",
      "version": "v2.0.3",
      "accuracy": 0.82,
      "last_trained": "2024-01-12T16:45:00Z"
    }
  },
  "system_status": "healthy",
  "gpu_utilization": 45.2,
  "memory_usage": 68.7
}
```

---

## 🔄 Real-time Features (NestJS)

### WebSocket Connection
```javascript
const ws = new WebSocket('ws://localhost:3000/ws');

// Connection established
ws.onopen = function(event) {
  console.log('Connected to WebSocket');
  
  // Join collaboration room
  ws.send(JSON.stringify({
    type: 'join_collaboration',
    analysis_id: 'analysis_uuid'
  }));
  
  // Join live analysis room
  ws.send(JSON.stringify({
    type: 'join_live_analysis',
    match_id: 'match_uuid'
  }));
};
```

#### 1. Live Analysis WebSocket
**Endpoint:** `ws://localhost:3000/ws/live-analysis/{match_id}`

**Events:**
- `analysis_update`: Real-time analysis data
- `player_position`: Live player positions
- `tactical_event`: Tactical events detected
- `formation_change`: Formation changes

**Example Event:**
```json
{
  "type": "analysis_update",
  "timestamp": "2024-01-15T10:30:00Z",
  "data": {
    "current_formation": "4-3-3",
    "possession": 0.65,
    "key_events": [
      {
        "type": "shot",
        "player": "Ronaldo",
        "coordinates": {"x": 85, "y": 45},
        "timestamp": "00:15:30"
      }
    ]
  }
}
```

#### 2. Collaboration WebSocket
**Endpoint:** `ws://localhost:3000/ws/collaboration/{analysis_id}`

**Events:**
- `cursor_update`: Real-time cursor positions
- `annotation_add`: New annotations
- `annotation_update`: Updated annotations
- `user_join`: User joined collaboration
- `user_leave`: User left collaboration

**Example Event:**
```json
{
  "type": "cursor_update",
  "user_id": "user_uuid",
  "cursor_position": {"x": 100, "y": 200},
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 3. Start Live Analysis
```http
POST /api/live-analysis/start
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "match_id": "match_uuid",
  "stream_url": "rtmp://stream.example.com/live",
  "analysis_config": {
    "real_time_detection": true,
    "event_detection": true,
    "formation_tracking": true
  }
}
```

#### 4. Stop Live Analysis
```http
POST /api/live-analysis/stop
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "match_id": "match_uuid"
}
```

#### 5. Get Live Analysis Status
```http
GET /api/live-analysis/{match_id}/status
Authorization: Bearer <access_token>
```

#### 6. Get Live Analysis Data
```http
GET /api/live-analysis/{match_id}/data
Authorization: Bearer <access_token>
```

---

## 🤝 Collaboration & Sharing (NestJS)

### Base URL: `http://localhost:3000/api`

#### 1. Share Analysis
```http
POST /api/analyses/{analysis_id}/share
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "user_ids": ["user_uuid_1", "user_uuid_2"],
  "role": "viewer", // viewer, editor, admin
  "message": "Please review this analysis"
}
```

#### 2. Get Analysis Collaborators
```http
GET /api/analyses/{analysis_id}/collaborators
Authorization: Bearer <access_token>
```

#### 3. Add Analysis Comment
```http
POST /api/analyses/{analysis_id}/comments
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "content": "Great tactical insight!",
  "parent_comment_id": null // For replies
}
```

#### 4. Get Analysis Comments
```http
GET /api/analyses/{analysis_id}/comments?skip=0&limit=50
Authorization: Bearer <access_token>
```

#### 5. Update Comment
```http
PUT /api/analyses/{analysis_id}/comments/{comment_id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "content": "Updated comment content"
}
```

#### 6. Delete Comment
```http
DELETE /api/analyses/{analysis_id}/comments/{comment_id}
Authorization: Bearer <access_token>
```

#### 7. Update Cursor Position (WebSocket)
```javascript
ws.send(JSON.stringify({
  type: 'cursor_update',
  analysis_id: 'analysis_uuid',
  cursor_position: { x: 100, y: 200 },
  timestamp: new Date().toISOString()
}));
```

#### 8. Add Real-time Annotation
```javascript
ws.send(JSON.stringify({
  type: 'annotation_add',
  analysis_id: 'analysis_uuid',
  annotation: {
    type: 'highlight',
    coordinates: { x: 100, y: 200, width: 50, height: 30 },
    content: 'Key tactical moment',
    timestamp: '00:15:30'
  }
}));
```

---

## 📊 Data Export & Import

### Base URL: `http://localhost:3000/api/export`

#### 1. Export Analysis Data
```http
POST /api/export/analysis
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "analysis_ids": ["analysis_uuid_1", "analysis_uuid_2"],
  "format": "json", // json, csv, excel, pdf
  "include_video_metadata": true,
  "include_raw_data": false
}
```

#### 2. Export Team Data
```http
POST /api/export/team-data
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "team_id": "team_uuid",
  "format": "excel",
  "data_types": ["players", "analyses", "statistics"],
  "date_range": {
    "start": "2024-01-01",
    "end": "2024-01-31"
  }
}
```

#### 3. Import Analysis Data
```http
POST /api/import/analysis
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

{
  "file": <file>,
  "format": "json",
  "team_id": "team_uuid"
}
```

#### 4. Get Export Formats
```http
GET /api/export/formats
Authorization: Bearer <access_token>
```

#### 5. Schedule Recurring Exports
```http
POST /api/export/schedule
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Weekly Team Report",
  "schedule": "weekly",
  "day_of_week": "monday",
  "time": "09:00",
  "export_config": {
    "team_id": "team_uuid",
    "format": "pdf",
    "email_recipients": ["coach@team.com"]
  }
}
```

---

## 🔍 Search & Filtering

### Base URL: `http://localhost:3000/api/search`

#### 1. Search Analyses
```http
GET /api/search/analyses?q=tactical&team_id=team_uuid&date_from=2024-01-01&date_to=2024-01-31&limit=20
Authorization: Bearer <access_token>
```

#### 2. Search Teams
```http
GET /api/search/teams?q=Manchester&league=Premier League&country=England&limit=10
Authorization: Bearer <access_token>
```

#### 3. Search Players
```http
GET /api/search/players?q=Ronaldo&position=Forward&age_min=25&age_max=35&limit=20
Authorization: Bearer <access_token>
```

#### 4. Search Insights
```http
GET /api/search/insights?q=formation&type=tactical&confidence_min=0.8&limit=15
Authorization: Bearer <access_token>
```

#### 5. Get Search Suggestions
```http
GET /api/search/suggestions?q=Man&type=team&limit=5
Authorization: Bearer <access_token>
```

#### 6. Save Filter Preset
```http
POST /api/filters/save
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Premier League Forwards",
  "filter_type": "player",
  "filters": {
    "league": "Premier League",
    "position": "Forward",
    "age_min": 20,
    "age_max": 30
  },
  "is_public": false
}
```

#### 7. Get Saved Filters
```http
GET /api/filters/presets?filter_type=player&limit=20
Authorization: Bearer <access_token>
```

#### 8. Update Filter Preset
```http
PUT /api/filters/presets/{preset_id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Updated Filter Name",
  "filters": {
    "league": "Premier League",
    "position": "Midfielder"
  }
}
```

#### 9. Delete Filter Preset
```http
DELETE /api/filters/presets/{preset_id}
Authorization: Bearer <access_token>
```

---

## 🔔 Notifications

### Base URL: `http://localhost:3000/api/notifications`

#### 1. Get User Notifications
```http
GET /api/notifications?unread_only=true&limit=20&skip=0
Authorization: Bearer <access_token>
```

#### 2. Mark Notification as Read
```http
PUT /api/notifications/{notification_id}/read
Authorization: Bearer <access_token>
```

#### 3. Mark All Notifications as Read
```http
PUT /api/notifications/mark-all-read
Authorization: Bearer <access_token>
```

#### 4. Delete Notification
```http
DELETE /api/notifications/{notification_id}
Authorization: Bearer <access_token>
```

#### 5. Update Notification Settings
```http
POST /api/notifications/settings
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "email_notifications": true,
  "push_notifications": true,
  "analysis_complete": true,
  "collaboration_invite": true,
  "system_updates": false,
  "quiet_hours": {
    "enabled": true,
    "start": "22:00",
    "end": "08:00"
  }
}
```

---

## 📡 WebSocket Events

### Connection
```javascript
const ws = new WebSocket('ws://localhost:3000/ws');

// Authentication
ws.onopen = function() {
  ws.send(JSON.stringify({
    type: 'authenticate',
    token: 'your_jwt_token'
  }));
};
```

### Event Types

#### 1. Authentication Events
```json
{
  "type": "auth_success",
  "user": {
    "id": "user_uuid",
    "username": "johndoe"
  }
}
```

#### 2. Live Analysis Events
```json
{
  "type": "analysis_update",
  "match_id": "match_uuid",
  "data": {
    "current_formation": "4-3-3",
    "possession": 0.65,
    "events": [...]
  }
}
```

#### 3. Collaboration Events
```json
{
  "type": "user_join",
  "analysis_id": "analysis_uuid",
  "user": {
    "id": "user_uuid",
    "username": "johndoe",
    "avatar_url": "https://example.com/avatar.jpg"
  }
}
```

#### 4. Notification Events
```json
{
  "type": "notification",
  "notification": {
    "id": "notification_uuid",
    "type": "analysis_complete",
    "title": "Analysis Complete",
    "message": "Your video analysis is ready",
    "data": {
      "analysis_id": "analysis_uuid"
    }
  }
}
```

---

## ❌ Error Handling

### Error Response Format
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input data",
    "details": [
      {
        "field": "email",
        "message": "Invalid email format"
      }
    ],
    "timestamp": "2024-01-15T10:30:00Z",
    "request_id": "req_uuid"
  }
}
```

### Common Error Codes
- `UNAUTHORIZED`: Invalid or missing authentication
- `FORBIDDEN`: Insufficient permissions
- `NOT_FOUND`: Resource not found
- `VALIDATION_ERROR`: Invalid input data
- `CONFLICT`: Resource already exists
- `RATE_LIMIT_EXCEEDED`: Too many requests
- `INTERNAL_ERROR`: Server error

---

## 🛡️ Rate Limiting & Security

### Rate Limits
- **Authentication**: 5 requests per minute
- **General API**: 1000 requests per hour
- **File Upload**: 10 requests per hour
- **ML Analysis**: 5 requests per hour

### Security Headers
```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1642248600
X-Request-ID: req_uuid
```

### CORS Configuration
- **Allowed Origins**: `http://localhost:3000`, `https://yourdomain.com`
- **Allowed Methods**: `GET`, `POST`, `PUT`, `DELETE`, `OPTIONS`
- **Allowed Headers**: `Authorization`, `Content-Type`, `X-Requested-With`

---

## 🚀 Getting Started

### 1. Authentication Flow
```javascript
// 1. Register user
const registerResponse = await fetch('/api/auth/register', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'user@example.com',
    username: 'johndoe',
    password: 'password123'
  })
});

// 2. Login
const loginResponse = await fetch('/api/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'user@example.com',
    password: 'password123'
  })
});

const { accessToken } = await loginResponse.json();

// 3. Use token for authenticated requests
const profileResponse = await fetch('/api/auth/profile', {
  headers: { 'Authorization': `Bearer ${accessToken}` }
});
```

### 2. Video Analysis Flow
```javascript
// 1. Start analysis
const analysisResponse = await fetch('/api/ml/analyze/video', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    video_path: '/path/to/video.mp4',
    analysis_config: {
      confidence_threshold: 0.5,
      analysis_type: 'full'
    },
    user_id: 'user_uuid'
  })
});

const { analysis_id } = await analysisResponse.json();

// 2. Poll for status
const checkStatus = async () => {
  const statusResponse = await fetch(`/api/ml/analyze/${analysis_id}/status`);
  const status = await statusResponse.json();
  
  if (status.status === 'completed') {
    // 3. Get results
    const resultsResponse = await fetch(`/api/ml/analyze/${analysis_id}/results`);
    const results = await resultsResponse.json();
    console.log('Analysis complete:', results);
  } else {
    setTimeout(checkStatus, 5000); // Check again in 5 seconds
  }
};

checkStatus();
```

### 3. Real-time Collaboration
```javascript
const ws = new WebSocket('ws://localhost:3000/ws');

ws.onopen = () => {
  // Authenticate
  ws.send(JSON.stringify({
    type: 'authenticate',
    token: accessToken
  }));
  
  // Join collaboration
  ws.send(JSON.stringify({
    type: 'join_collaboration',
    analysis_id: 'analysis_uuid'
  }));
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  switch (data.type) {
    case 'cursor_update':
      // Update cursor position on UI
      updateCursor(data.user_id, data.cursor_position);
      break;
    case 'annotation_add':
      // Add annotation to UI
      addAnnotation(data.annotation);
      break;
    case 'user_join':
      // Show user joined notification
      showUserJoined(data.user);
      break;
  }
};
```

---

## 📝 Notes

1. **Authentication**: All endpoints (except registration/login) require a valid JWT token
2. **Pagination**: Use `skip` and `limit` parameters for paginated endpoints
3. **WebSocket**: Real-time features require WebSocket connection with authentication
4. **File Upload**: Large files should be uploaded in chunks for better reliability
5. **Rate Limiting**: Respect rate limits to avoid temporary bans
6. **Error Handling**: Always handle errors gracefully and show user-friendly messages
7. **Caching**: Some endpoints support caching headers for better performance

This documentation covers all the major features and endpoints of the Football Tactical Analysis Platform. For additional support or questions, please refer to the individual service documentation or contact the development team.
