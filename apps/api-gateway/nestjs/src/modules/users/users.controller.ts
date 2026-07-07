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
  Query,
  Request,
  UseGuards,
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
    return await this.usersService.addFavoritePlayer(req.user.id, body.player_stats_id);
  }

  @Delete('favorites/players/:playerId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Remove warehouse player from favorites' })
  @ApiResponse({ status: 200, description: 'Player removed from favorites' })
  async removeFavoritePlayer(@Param('playerId') playerId: string, @Request() req) {
    return await this.usersService.removeFavoritePlayer(req.user.id, playerId);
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
