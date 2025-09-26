"""
Team management routes
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from backend.database.database import get_db
from backend.database.models import Team, Player, User
from backend.api.auth_routes import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/teams", tags=["Teams"])

# Pydantic models
class TeamCreate(BaseModel):
    name: str
    logo_url: Optional[str] = None
    founded_year: Optional[int] = None
    league: Optional[str] = None
    country: Optional[str] = None
    coach_name: Optional[str] = None
    formation_preference: Optional[str] = None
    tactical_style: Optional[str] = None

class TeamUpdate(BaseModel):
    name: Optional[str] = None
    logo_url: Optional[str] = None
    founded_year: Optional[int] = None
    league: Optional[str] = None
    country: Optional[str] = None
    coach_name: Optional[str] = None
    formation_preference: Optional[str] = None
    tactical_style: Optional[str] = None

class TeamResponse(BaseModel):
    id: str
    name: str
    logo_url: Optional[str]
    founded_year: Optional[int]
    league: Optional[str]
    country: Optional[str]
    coach_name: Optional[str]
    formation_preference: Optional[str]
    tactical_style: Optional[str]
    created_by: str
    is_active: bool
    created_at: str
    updated_at: str
    player_count: Optional[int] = 0

@router.get("/", response_model=List[TeamResponse])
async def list_teams(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None),
    league: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """List teams with filtering and pagination"""
    try:
        query = db.query(Team).filter(Team.is_active == True)
        
        # Apply filters
        if search:
            query = query.filter(Team.name.ilike(f"%{search}%"))
        if league:
            query = query.filter(Team.league == league)
        if country:
            query = query.filter(Team.country == country)
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        teams = query.offset(skip).limit(limit).all()
        
        # Convert to response format
        team_responses = []
        for team in teams:
            player_count = db.query(Player).filter(
                Player.team_id == team.id,
                Player.is_active == True
            ).count()
            
            team_responses.append(TeamResponse(
                id=str(team.id),
                name=team.name,
                logo_url=team.logo_url,
                founded_year=team.founded_year,
                league=team.league,
                country=team.country,
                coach_name=team.coach_name,
                formation_preference=team.formation_preference,
                tactical_style=team.tactical_style,
                created_by=str(team.created_by),
                is_active=team.is_active,
                created_at=team.created_at.isoformat(),
                updated_at=team.updated_at.isoformat(),
                player_count=player_count
            ))
        
        return team_responses
        
    except Exception as e:
        logger.error(f"Failed to list teams: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list teams"
        )

@router.post("/", response_model=TeamResponse)
async def create_team(
    team_data: TeamCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Create a new team"""
    try:
        # Check if team name already exists
        existing_team = db.query(Team).filter(
            Team.name == team_data.name,
            Team.is_active == True
        ).first()
        
        if existing_team:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Team name already exists"
            )
        
        # Create team
        team = Team(
            name=team_data.name,
            logo_url=team_data.logo_url,
            founded_year=team_data.founded_year,
            league=team_data.league,
            country=team_data.country,
            coach_name=team_data.coach_name,
            formation_preference=team_data.formation_preference,
            tactical_style=team_data.tactical_style,
            created_by=current_user.id
        )
        
        db.add(team)
        db.commit()
        db.refresh(team)
        
        return TeamResponse(
            id=str(team.id),
            name=team.name,
            logo_url=team.logo_url,
            founded_year=team.founded_year,
            league=team.league,
            country=team.country,
            coach_name=team.coach_name,
            formation_preference=team.formation_preference,
            tactical_style=team.tactical_style,
            created_by=str(team.created_by),
            is_active=team.is_active,
            created_at=team.created_at.isoformat(),
            updated_at=team.updated_at.isoformat(),
            player_count=0
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create team: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create team"
        )

@router.get("/{team_id}", response_model=TeamResponse)
async def get_team(
    team_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get team details"""
    try:
        team = db.query(Team).filter(
            Team.id == team_id,
            Team.is_active == True
        ).first()
        
        if not team:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Team not found"
            )
        
        player_count = db.query(Player).filter(
            Player.team_id == team.id,
            Player.is_active == True
        ).count()
        
        return TeamResponse(
            id=str(team.id),
            name=team.name,
            logo_url=team.logo_url,
            founded_year=team.founded_year,
            league=team.league,
            country=team.country,
            coach_name=team.coach_name,
            formation_preference=team.formation_preference,
            tactical_style=team.tactical_style,
            created_by=str(team.created_by),
            is_active=team.is_active,
            created_at=team.created_at.isoformat(),
            updated_at=team.updated_at.isoformat(),
            player_count=player_count
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get team: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get team"
        )

@router.put("/{team_id}", response_model=TeamResponse)
async def update_team(
    team_id: str,
    team_data: TeamUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Update team"""
    try:
        team = db.query(Team).filter(
            Team.id == team_id,
            Team.is_active == True
        ).first()
        
        if not team:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Team not found"
            )
        
        # Check permissions (only team creator or admin can update)
        if team.created_by != current_user.id and current_user.role != 'admin':
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this team"
            )
        
        # Update fields
        update_data = team_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(team, field, value)
        
        db.commit()
        db.refresh(team)
        
        player_count = db.query(Player).filter(
            Player.team_id == team.id,
            Player.is_active == True
        ).count()
        
        return TeamResponse(
            id=str(team.id),
            name=team.name,
            logo_url=team.logo_url,
            founded_year=team.founded_year,
            league=team.league,
            country=team.country,
            coach_name=team.coach_name,
            formation_preference=team.formation_preference,
            tactical_style=team.tactical_style,
            created_by=str(team.created_by),
            is_active=team.is_active,
            created_at=team.created_at.isoformat(),
            updated_at=team.updated_at.isoformat(),
            player_count=player_count
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to update team: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update team"
        )

@router.delete("/{team_id}")
async def delete_team(
    team_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Delete team (soft delete)"""
    try:
        team = db.query(Team).filter(
            Team.id == team_id,
            Team.is_active == True
        ).first()
        
        if not team:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Team not found"
            )
        
        # Check permissions
        if team.created_by != current_user.id and current_user.role != 'admin':
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to delete this team"
            )
        
        # Soft delete
        team.is_active = False
        db.commit()
        
        return {"message": "Team deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete team: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete team"
        )

@router.get("/{team_id}/players", response_model=List[dict])
async def get_team_players(
    team_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    position: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get team players"""
    try:
        # Check if team exists
        team = db.query(Team).filter(
            Team.id == team_id,
            Team.is_active == True
        ).first()
        
        if not team:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Team not found"
            )
        
        # Query players
        query = db.query(Player).filter(
            Player.team_id == team_id,
            Player.is_active == True
        )
        
        if position:
            query = query.filter(Player.position == position)
        
        players = query.offset(skip).limit(limit).all()
        
        return [
            {
                "id": str(player.id),
                "name": player.name,
                "position": player.position,
                "jersey_number": player.jersey_number,
                "age": player.age,
                "height": player.height,
                "weight": player.weight,
                "nationality": player.nationality,
                "photo_url": player.photo_url,
                "created_at": player.created_at.isoformat(),
                "updated_at": player.updated_at.isoformat()
            }
            for player in players
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get team players: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get team players"
        )
