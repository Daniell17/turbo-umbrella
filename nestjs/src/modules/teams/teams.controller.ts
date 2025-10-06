import { 
  Controller, 
  Get, 
  Post, 
  Put, 
  Delete, 
  Body, 
  Param, 
  Query, 
  UseGuards,
  Request,
  ParseUUIDPipe,
  HttpCode,
  HttpStatus 
} from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth, ApiQuery } from '@nestjs/swagger';
import { TeamsService } from './teams.service';
import { CreateTeamDto, UpdateTeamDto } from './dto/team.dto';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('Teams')
@Controller('teams')
export class TeamsController {
  constructor(private readonly teamsService: TeamsService) {}

  @Get()
  @ApiOperation({ summary: 'List teams with filtering and pagination (Public)' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'search', required: false, type: String })
  @ApiQuery({ name: 'league', required: false, type: String })
  @ApiQuery({ name: 'country', required: false, type: String })
  @ApiResponse({ status: 200, description: 'Teams retrieved successfully' })
  async findAll(
    @Query('skip') skip: number = 0,
    @Query('limit') limit: number = 100,
    @Query('search') search?: string,
    @Query('league') league?: string,
    @Query('country') country?: string,
  ) {
    return await this.teamsService.findAll(skip, limit, search, league, country);
  }

  @Post()
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Create a new team (Auth Required)' })
  @ApiResponse({ status: 201, description: 'Team created successfully' })
  @ApiResponse({ status: 400, description: 'Bad request' })
  @ApiResponse({ status: 401, description: 'Unauthorized' })
  @ApiResponse({ status: 409, description: 'Team name already exists' })
  async create(@Body() createTeamDto: CreateTeamDto, @Request() req) {
    return await this.teamsService.create(createTeamDto, req.user.id);
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get team details (Public)' })
  @ApiResponse({ status: 200, description: 'Team retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  async findOne(@Param('id', ParseUUIDPipe) id: string) {
    return await this.teamsService.findOne(id);
  }

  @Put(':id')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Update team (Auth Required)' })
  @ApiResponse({ status: 200, description: 'Team updated successfully' })
  @ApiResponse({ status: 401, description: 'Unauthorized' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  @ApiResponse({ status: 403, description: 'Not authorized to update this team' })
  async update(
    @Param('id', ParseUUIDPipe) id: string,
    @Body() updateTeamDto: UpdateTeamDto,
    @Request() req,
  ) {
    return await this.teamsService.update(id, updateTeamDto, req.user.id, req.user.role);
  }

  @Delete(':id')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @HttpCode(HttpStatus.NO_CONTENT)
  @ApiOperation({ summary: 'Delete team - soft delete (Auth Required)' })
  @ApiResponse({ status: 204, description: 'Team deleted successfully' })
  @ApiResponse({ status: 401, description: 'Unauthorized' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  @ApiResponse({ status: 403, description: 'Not authorized to delete this team' })
  async remove(@Param('id', ParseUUIDPipe) id: string, @Request() req) {
    return await this.teamsService.remove(id, req.user.id, req.user.role);
  }

  @Get(':id/players')
  @ApiOperation({ summary: 'Get team players (Public)' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'position', required: false, type: String })
  @ApiResponse({ status: 200, description: 'Team players retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  async getTeamPlayers(
    @Param('id', ParseUUIDPipe) id: string,
    @Query('skip') skip: number = 0,
    @Query('limit') limit: number = 100,
    @Query('position') position?: string,
  ) {
    return await this.teamsService.getTeamPlayers(id, skip, limit, position);
  }
}
