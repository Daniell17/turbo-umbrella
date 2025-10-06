import { 
  Controller, 
  Get, 
  Query, 
  Param, 
  UseGuards,
  ParseUUIDPipe,
} from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth, ApiQuery } from '@nestjs/swagger';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { PlayersService } from './players.service';

@ApiTags('Players')
@Controller('players')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class PlayersController {
  constructor(private readonly playersService: PlayersService) {}

  @Get()
  @ApiOperation({ summary: 'List players with filtering and pagination' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'search', required: false, type: String })
  @ApiQuery({ name: 'position', required: false, type: String })
  @ApiQuery({ name: 'teamId', required: false, type: String })
  @ApiResponse({ status: 200, description: 'Players retrieved successfully' })
  async findAll(
    @Query('skip') skip: number = 0,
    @Query('limit') limit: number = 50,
    @Query('search') search?: string,
    @Query('position') position?: string,
    @Query('teamId') teamId?: string,
  ) {
    return await this.playersService.findAll(skip, limit, search, position, teamId);
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get player details' })
  @ApiResponse({ status: 200, description: 'Player retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Player not found' })
  async findOne(@Param('id', ParseUUIDPipe) id: string) {
    return await this.playersService.findOne(id);
  }
}

