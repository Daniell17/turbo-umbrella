"""
Player management routes
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from backend.database.database import get_db
from backend.database.models import Player, Team
from backend.api.auth_routes import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/players", tags=["Players"])

# Pydantic models
class PlayerCreate(BaseModel):
    team_id: str
    name: str
    position: Optional[str] = None
    jersey_number: Optional[int] = None
    age: Optional[int] = None
    height: Optional[int] = None
    weight: Optional[int] = None
    nationality: Optional[str] = None
    photo_url: Optional[str] = None

class PlayerUpdate(BaseModel):
    name: Optional[str] = None
    position: Optional[str] = None
    jersey_number: Optional[int] = None
    age: Optional[int] = None
    height: Optional[int] = None
    weight: Optional[int] = None
    nationality: Optional[str] = None
    photo_url: Optional[str] = None

class PlayerResponse(BaseModel):
    id: str
    team_id: str
    team_name: Optional[str] = None
    name: str
    position: Optional[str]
    jersey_number: Optional[int]
    age: Optional[int]
    height: Optional[int]
    weight: Optional[int]
    nationality: Optional[str]
    photo_url: Optional[str]
    is_active: bool
    created_at: str
    updated_at: str

@router.get("/", response_model=List[PlayerResponse])
async def list_players(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None),
    team_id: Optional[str] = Query(None),
    position: Optional[str] = Query(None),
    nationality: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """List players with filtering and pagination"""
    try:
        query = db.query(Player).join(Team).filter(
            Player.is_active == True,
            Team.is_active == True
        )
        
        # Apply filters
        if search:
            query = query.filter(Player.name.ilike(f"%{search}%"))
        if team_id:
            query = query.filter(Player.team_id == team_id)
        if position:
            query = query.filter(Player.position == position)
        if nationality:
            query = query.filter(Player.nationality == nationality)
        
        # Apply pagination
        players = query.offset(skip).limit(limit).all()
        
        # Convert to response format
        return [
            PlayerResponse(
                id=str(player.id),
                team_id=str(player.team_id),
                team_name=player.team.name,
                name=player.name,
                position=player.position,
                jersey_number=player.jersey_number,
                age=player.age,
                height=player.height,
                weight=player.weight,
                nationality=player.nationality,
                photo_url=player.photo_url,
                is_active=player.is_active,
                created_at=player.created_at.isoformat(),
                updated_at=player.updated_at.isoformat()
            )
            for player in players
        ]
        
    except Exception as e:
        logger.error(f"Failed to list players: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list players"
        )

@router.post("/", response_model=PlayerResponse)
async def create_player(
    player_data: PlayerCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Create a new player"""
    try:
        # Check if team exists
        team = db.query(Team).filter(
            Team.id == player_data.team_id,
            Team.is_active == True
        ).first()
        
        if not team:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Team not found"
            )
        
        # Check permissions (only team creator or admin can add players)
        if team.created_by != current_user.id and current_user.role != 'admin':
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to add players to this team"
            )
        
        # Check if jersey number is unique within team
        if player_data.jersey_number:
            existing_player = db.query(Player).filter(
                Player.team_id == player_data.team_id,
                Player.jersey_number == player_data.jersey_number,
                Player.is_active == True
            ).first()
            
            if existing_player:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Jersey number already exists in this team"
                )
        
        # Create player
        player = Player(
            team_id=player_data.team_id,
            name=player_data.name,
            position=player_data.position,
            jersey_number=player_data.jersey_number,
            age=player_data.age,
            height=player_data.height,
            weight=player_data.weight,
            nationality=player_data.nationality,
            photo_url=player_data.photo_url
        )
        
        db.add(player)
        db.commit()
        db.refresh(player)
        
        return PlayerResponse(
            id=str(player.id),
            team_id=str(player.team_id),
            team_name=team.name,
            name=player.name,
            position=player.position,
            jersey_number=player.jersey_number,
            age=player.age,
            height=player.height,
            weight=player.weight,
            nationality=player.nationality,
            photo_url=player.photo_url,
            is_active=player.is_active,
            created_at=player.created_at.isoformat(),
            updated_at=player.updated_at.isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create player: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create player"
        )

@router.get("/{player_id}", response_model=PlayerResponse)
async def get_player(
    player_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get player details"""
    try:
        player = db.query(Player).join(Team).filter(
            Player.id == player_id,
            Player.is_active == True,
            Team.is_active == True
        ).first()
        
        if not player:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Player not found"
            )
        
        return PlayerResponse(
            id=str(player.id),
            team_id=str(player.team_id),
            team_name=player.team.name,
            name=player.name,
            position=player.position,
            jersey_number=player.jersey_number,
            age=player.age,
            height=player.height,
            weight=player.weight,
            nationality=player.nationality,
            photo_url=player.photo_url,
            is_active=player.is_active,
            created_at=player.created_at.isoformat(),
            updated_at=player.updated_at.isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get player: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get player"
        )

@router.put("/{player_id}", response_model=PlayerResponse)
async def update_player(
    player_id: str,
    player_data: PlayerUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Update player"""
    try:
        player = db.query(Player).join(Team).filter(
            Player.id == player_id,
            Player.is_active == True,
            Team.is_active == True
        ).first()
        
        if not player:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Player not found"
            )
        
        # Check permissions
        if player.team.created_by != current_user.id and current_user.role != 'admin':
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this player"
            )
        
        # Check jersey number uniqueness if being updated
        if player_data.jersey_number and player_data.jersey_number != player.jersey_number:
            existing_player = db.query(Player).filter(
                Player.team_id == player.team_id,
                Player.jersey_number == player_data.jersey_number,
                Player.is_active == True,
                Player.id != player_id
            ).first()
            
            if existing_player:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Jersey number already exists in this team"
                )
        
        # Update fields
        update_data = player_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(player, field, value)
        
        db.commit()
        db.refresh(player)
        
        return PlayerResponse(
            id=str(player.id),
            team_id=str(player.team_id),
            team_name=player.team.name,
            name=player.name,
            position=player.position,
            jersey_number=player.jersey_number,
            age=player.age,
            height=player.height,
            weight=player.weight,
            nationality=player.nationality,
            photo_url=player.photo_url,
            is_active=player.is_active,
            created_at=player.created_at.isoformat(),
            updated_at=player.updated_at.isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to update player: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update player"
        )

@router.delete("/{player_id}")
async def delete_player(
    player_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Delete player (soft delete)"""
    try:
        player = db.query(Player).join(Team).filter(
            Player.id == player_id,
            Player.is_active == True,
            Team.is_active == True
        ).first()
        
        if not player:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Player not found"
            )
        
        # Check permissions
        if player.team.created_by != current_user.id and current_user.role != 'admin':
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to delete this player"
            )
        
        # Soft delete
        player.is_active = False
        db.commit()
        
        return {"message": "Player deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete player: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete player"
        )

@router.get("/{player_id}/stats", response_model=dict)
async def get_player_stats(
    player_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get player statistics"""
    try:
        player = db.query(Player).filter(
            Player.id == player_id,
            Player.is_active == True
        ).first()
        
        if not player:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Player not found"
            )
        
        # This would typically query from a separate stats table
        # For now, return mock data
        return {
            "player_id": str(player.id),
            "name": player.name,
            "position": player.position,
            "team": player.team.name if player.team else None,
            "stats": {
                "matches_played": 0,
                "goals": 0,
                "assists": 0,
                "yellow_cards": 0,
                "red_cards": 0,
                "minutes_played": 0,
                "pass_accuracy": 0.0,
                "tackle_success_rate": 0.0
            },
            "analysis_count": 0,
            "last_analysis": None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get player stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get player stats"
        )

@router.get("/{player_id}/analysis", response_model=List[dict])
async def get_player_analysis_history(
    player_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get player analysis history"""
    try:
        player = db.query(Player).filter(
            Player.id == player_id,
            Player.is_active == True
        ).first()
        
        if not player:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Player not found"
            )
        
        # This would typically query analyses that include this player
        # For now, return empty list
        return []
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get player analysis history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get player analysis history"
        )
