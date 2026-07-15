import {
  BadRequestException,
  Body,
  Controller,
  HttpCode,
  HttpStatus,
  Post,
  Request,
  UploadedFile,
  UseGuards,
  UseInterceptors,
} from '@nestjs/common';
import { FileInterceptor } from '@nestjs/platform-express';
import {
  ApiBearerAuth,
  ApiBody,
  ApiConsumes,
  ApiOperation,
  ApiResponse,
  ApiTags,
} from '@nestjs/swagger';
import multer from 'multer';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { PrismaService } from '../../common/prisma/prisma.service';

@ApiTags('Import')
@Controller('import')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class ImportController {
  constructor(private readonly prisma: PrismaService) {}

  @Post('analysis')
  @HttpCode(HttpStatus.CREATED)
  @UseInterceptors(
    FileInterceptor('file', {
      storage: multer.memoryStorage(),
      limits: { fileSize: 15 * 1024 * 1024 },
    }),
  )
  @ApiConsumes('multipart/form-data')
  @ApiOperation({ summary: 'Import an analysis from a JSON export file' })
  @ApiBody({
    schema: {
      type: 'object',
      properties: {
        file: { type: 'string', format: 'binary' },
        format: { type: 'string', example: 'json' },
        team_id: { type: 'string', format: 'uuid' },
      },
      required: ['file'],
    },
  })
  @ApiResponse({ status: 201, description: 'Analysis imported successfully' })
  @ApiResponse({ status: 400, description: 'Invalid import payload' })
  async importAnalysis(
    @UploadedFile() file: Express.Multer.File | undefined,
    @Body() body: { format?: string; team_id?: string },
    @Request() req: { user: { id: string } },
  ) {
    if (!file?.buffer?.length) {
      throw new BadRequestException('Import file is required');
    }

    const format = (body.format || 'json').toLowerCase();
    if (format !== 'json') {
      throw new BadRequestException(
        'Only JSON analysis imports are supported. Export as JSON and try again.',
      );
    }

    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(file.buffer.toString('utf8')) as Record<string, unknown>;
    } catch {
      throw new BadRequestException('Import file is not valid JSON');
    }

    const title =
      (typeof parsed.title === 'string' && parsed.title.trim()) ||
      (typeof parsed.name === 'string' && parsed.name.trim()) ||
      `Imported analysis ${new Date().toISOString().slice(0, 10)}`;

    const teamId =
      (typeof body.team_id === 'string' && body.team_id.trim()) ||
      (typeof parsed.teamId === 'string' && parsed.teamId) ||
      (typeof parsed.team_id === 'string' && parsed.team_id) ||
      null;

    if (teamId) {
      const team = await this.prisma.team.findFirst({
        where: { id: teamId, isActive: true },
        select: { id: true },
      });
      if (!team) {
        throw new BadRequestException('team_id does not match an active team');
      }
    }

    const results =
      parsed.results && typeof parsed.results === 'object'
        ? parsed.results
        : parsed.data && typeof parsed.data === 'object'
          ? parsed.data
          : parsed;

    const tags = Array.isArray(parsed.tags) ? parsed.tags : ['imported'];

    const analysis = await this.prisma.analysis.create({
      data: {
        userId: req.user.id,
        teamId,
        title,
        description:
          typeof parsed.description === 'string'
            ? parsed.description
            : 'Imported from export file',
        status: 'completed',
        progress: 100,
        results: results as object,
        analysisMetadata: {
          imported: true,
          format,
          originalFileName: file.originalname,
        },
        tags: tags as object,
        completedAt: new Date(),
      },
    });

    return {
      message: 'Analysis imported successfully',
      data: analysis,
    };
  }
}
