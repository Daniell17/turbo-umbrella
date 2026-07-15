import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  HttpStatus,
  Param,
  Patch,
  Post,
  Put,
  Query,
  Request,
  UseGuards,
  BadRequestException,
} from '@nestjs/common';
import {
  ApiBearerAuth,
  ApiOperation,
  ApiResponse,
  ApiTags,
} from '@nestjs/swagger';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { AuthService } from '../auth/auth.service';
import { UsersService } from './users.service';
import { ActivityQueryDto, FavoritePlayerDto, PatchUserProfileDto } from './dto/users.dto';

@ApiTags('Users')
@Controller('users/me')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class UsersController {
  constructor(
    private readonly usersService: UsersService,
    private readonly authService: AuthService,
  ) {}

  @Patch()
  @ApiOperation({ summary: 'Update current user profile (avatar)' })
  @ApiResponse({ status: 200, description: 'Profile updated successfully' })
  async updateProfile(@Request() req, @Body() body: PatchUserProfileDto) {
    const user = await this.authService.updateProfile(req.user.id, body);
    return {
      message: 'Profile updated successfully',
      user: {
        id: user.id,
        email: user.email,
        username: user.username,
        firstName: user.firstName,
        lastName: user.lastName,
        teamAffiliation: user.teamAffiliation,
        avatarUrl: user.avatarUrl,
        updatedAt: user.updatedAt,
      },
    };
  }

  @Get('favorites/players')
  @ApiOperation({ summary: 'List favorite warehouse players' })
  @ApiResponse({ status: 200, description: 'Favorite players retrieved' })
  async getFavoritePlayers(@Request() req) {
    return {
      data: await this.usersService.getFavoritePlayers(req.user.id),
    };
  }

  @Post('favorites/players')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Add warehouse player to favorites' })
  @ApiResponse({ status: 201, description: 'Player added to favorites' })
  async addFavoritePlayer(@Request() req, @Body() body: FavoritePlayerDto) {
    const id = body.player_stats_id || body.playerId;
    if (!id) {
      throw new BadRequestException('player_stats_id (or playerId) is required');
    }
    return await this.usersService.addFavoritePlayer(req.user.id, id);
  }

  @Delete('favorites/players/:playerId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Remove warehouse player from favorites' })
  @ApiResponse({ status: 200, description: 'Player removed from favorites' })
  async removeFavoritePlayer(@Param('playerId') playerId: string, @Request() req) {
    return await this.usersService.removeFavoritePlayer(req.user.id, playerId);
  }

  @Get('favorites/teams')
  @ApiOperation({ summary: 'List favorite teams (synced fan follows)' })
  async getFavoriteTeams(@Request() req) {
    return { data: await this.usersService.getFavoriteTeams(req.user.id) };
  }

  @Put('favorites/teams')
  @ApiOperation({ summary: 'Replace favorite teams list (full sync)' })
  async putFavoriteTeams(
    @Request() req,
    @Body()
    body: {
      teams?: Array<{
        id: string;
        name: string;
        crest?: string;
        logoUrl?: string;
        league?: string;
        country?: string;
        addedAt: number;
      }>;
      alert_team_ids?: string[];
    },
  ) {
    return { data: await this.usersService.putFavoriteTeams(req.user.id, body) };
  }

  @Post('favorites/teams')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Add a team to favorites' })
  async addFavoriteTeam(
    @Request() req,
    @Body()
    body: {
      id: string;
      name: string;
      crest?: string;
      logoUrl?: string;
      league?: string;
      country?: string;
    },
  ) {
    return { data: await this.usersService.addFavoriteTeam(req.user.id, body) };
  }

  @Delete('favorites/teams/:teamId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Remove a team from favorites' })
  async removeFavoriteTeam(@Param('teamId') teamId: string, @Request() req) {
    return { data: await this.usersService.removeFavoriteTeam(req.user.id, teamId) };
  }

  @Get('activity')
  @ApiOperation({ summary: 'Recent user activity (analysis, export, share)' })
  @ApiResponse({ status: 200, description: 'Activity feed retrieved' })
  async getActivity(@Request() req, @Query() query: ActivityQueryDto) {
    return {
      data: await this.usersService.getActivity(req.user.id, query.limit),
    };
  }
}
